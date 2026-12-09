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


if __name__ == "__main__":
    unittest.main()