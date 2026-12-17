"""Tests for the API routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from backend.main import app


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["application"], "Signing Suite")


class CertsListTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @mock.patch("backend.api.certs.config")
    def test_list_certificates_returns_empty(self, mock_config):
        temp_dir = Path(tempfile.mkdtemp())
        mock_config.certificate_directory.return_value = temp_dir

        response = self.client.get("/api/certs/list")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"certificates": []})

    def test_create_and_list_include_certificate_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with (
                mock.patch(
                    "backend.api.certs.config.certificate_directory",
                    return_value=directory,
                ),
                mock.patch(
                    "backend.services.certificates.config.certificate_directory",
                    return_value=directory,
                ),
            ):
                created = self.client.post("/api/certs/create", data={
                    "common_name": "Test Publisher",
                    "password": "Correct-Horse-1",
                    "country": "CA",
                    "days": "30",
                    "key_size": "2048",
                })
                self.assertEqual(created.status_code, 200, created.text)

                response = self.client.get("/api/certs/list")

        self.assertEqual(response.status_code, 200)
        item = response.json()["certificates"][0]
        self.assertEqual(item["common_name"], "Test Publisher")
        self.assertIn("CN=Test Publisher", item["subject"])
        self.assertEqual(item["thumbprint"], created.json()["thumbprint"])
        self.assertEqual(item["valid_until"], created.json()["valid_until"])
        self.assertGreaterEqual(item["expires_in_days"], 29)
        self.assertLessEqual(item["expires_in_days"], 30)

    def test_create_certificate_supports_location_email_and_non_overwriting_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with (
                mock.patch(
                    "backend.api.certs.config.certificate_directory",
                    return_value=directory,
                ),
                mock.patch(
                    "backend.services.certificates.config.certificate_directory",
                    return_value=directory,
                ),
            ):
                first = self.client.post("/api/certs/create", data={
                    "common_name": "Crazy Rabbit IT Services",
                    "password": "Correct-Horse-1",
                    "locality": "Williams Lake",
                    "state": "British Columbia",
                    "country": "CA",
                    "email": "admin@example.com",
                })
                self.assertEqual(first.status_code, 200, first.text)
                self.assertIn("L=Williams Lake", first.json()["subject"])
                self.assertIn("ST=British Columbia", first.json()["subject"])
                self.assertIn("admin@example.com", first.json()["subject"])
                self.assertEqual(first.json()["name"], "signing-suite.pfx")

                # Creating a second cert with blank filename auto-names instead of overwriting
                second = self.client.post("/api/certs/create", data={
                    "common_name": "Crazy Rabbit IT Services",
                    "password": "Correct-Horse-1",
                })
                self.assertEqual(second.status_code, 200, second.text)
                self.assertEqual(second.json()["name"], "crazy-rabbit-it-services.pfx")

                # Explicit custom filename
                third = self.client.post("/api/certs/create", data={
                    "common_name": "Custom Publisher",
                    "password": "Correct-Horse-1",
                    "certificate_name": "custom-cert.pfx",
                })
                self.assertEqual(third.status_code, 200, third.text)
                self.assertEqual(third.json()["name"], "custom-cert.pfx")

                invalid = self.client.post("/api/certs/create", data={
                    "common_name": "Bad Name",
                    "password": "Correct-Horse-1",
                    "certificate_name": "../bad",
                })
                self.assertEqual(invalid.status_code, 400)

                listed = self.client.get("/api/certs/list").json()["certificates"]
                self.assertEqual(len(listed), 3)


class SignApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_storage_mode_uses_a_temporary_output_and_stores_a_download(self):
        from backend.services.signing import SigningResult

        captured = {}

        def fake_sign(request):
            captured["request"] = request
            source = Path(request.files[0])
            destination = Path(request.output_directory) / source.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
            return [SigningResult(source, destination, True, "Signed")]

        with tempfile.TemporaryDirectory() as temporary:
            storage = Path(temporary) / "storage"
            with (
                mock.patch("backend.api.sign.config.STORAGE_DIR", storage),
                mock.patch("backend.api.sign.signing_service.sign_files", side_effect=fake_sign),
            ):
                response = self.client.post(
                    "/api/sign",
                    data={"password": "secret", "output_folder": "storage"},
                    files=[
                        ("files", ("program.exe", b"MZ program", "application/octet-stream")),
                        ("pfx_file", ("test.pfx", b"certificate", "application/octet-stream")),
                    ],
                )
                self.assertEqual(response.status_code, 200, response.text)
                item = response.json()["files"][0]
                download = self.client.get(item["download_url"])

        request = captured["request"]
        work_directory = Path(request.files[0]).parent
        self.assertEqual(Path(request.output_directory), work_directory / "signed")
        self.assertFalse(work_directory.exists())
        self.assertTrue(item["succeeded"])
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.content, b"MZ program")

    def test_signing_with_stored_certificate_name(self):
        from backend.services.signing import SigningResult

        captured = {}

        def fake_sign(request):
            captured["request"] = request
            source = Path(request.files[0])
            return [SigningResult(source, source, True, "Signed")]

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cert_dir = root / "certs"
            cert_dir.mkdir()
            stored_pfx = cert_dir / "signing-suite.pfx"
            stored_pfx.write_bytes(b"pfx-bytes")
            storage = root / "storage"

            with (
                mock.patch("backend.api.sign.config.certificate_directory", return_value=cert_dir),
                mock.patch("backend.api.sign.config.STORAGE_DIR", storage),
                mock.patch("backend.api.sign.signing_service.sign_files", side_effect=fake_sign),
            ):
                response = self.client.post(
                    "/api/sign",
                    data={
                        "certificate_name": "signing-suite.pfx",
                        "password": "secret",
                        "output_folder": "in_place",
                    },
                    files=[
                        ("files", ("program.exe", b"MZ program", "application/octet-stream")),
                    ],
                )
                self.assertEqual(response.status_code, 200, response.text)
                self.assertTrue(stored_pfx.exists())

        self.assertEqual(Path(captured["request"].pfx_path), stored_pfx.resolve())
        self.assertTrue(response.json()["files"][0]["succeeded"])

    def test_signing_rejects_missing_or_traversal_certificate_name(self):
        with tempfile.TemporaryDirectory() as temporary:
            cert_dir = Path(temporary)
            with mock.patch("backend.api.sign.config.certificate_directory", return_value=cert_dir):
                missing_both = self.client.post(
                    "/api/sign",
                    data={"password": "secret"},
                    files=[("files", ("program.exe", b"MZ program", "application/octet-stream"))],
                )
                self.assertEqual(missing_both.status_code, 400)

                traversal = self.client.post(
                    "/api/sign",
                    data={"certificate_name": "../outside.pfx", "password": "secret"},
                    files=[("files", ("program.exe", b"MZ program", "application/octet-stream"))],
                )
                self.assertEqual(traversal.status_code, 400)

                not_found = self.client.post(
                    "/api/sign",
                    data={"certificate_name": "missing.pfx", "password": "secret"},
                    files=[("files", ("program.exe", b"MZ program", "application/octet-stream"))],
                )
                self.assertEqual(not_found.status_code, 404)


if __name__ == "__main__":
    unittest.main()