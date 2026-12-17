"""Tests for the certificate helpers."""

from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from cryptography import x509

from backend.services import certificates

PASSWORD = "Correct-Horse-1"


class CertificateTests(unittest.TestCase):
    """Everything here runs against a temporary folder, never the real one."""

    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self._temporary.name)

    def tearDown(self):
        self._temporary.cleanup()

    def create(self, **overrides):
        arguments = {
            "common_name": "Test Publisher",
            "password": PASSWORD,
            "output_directory": self.directory,
        }
        arguments.update(overrides)
        return certificates.create_code_signing_certificate(**arguments)

    def test_creates_both_files(self):
        bundle = self.create()

        self.assertTrue(bundle.pfx_path.exists())
        self.assertTrue(bundle.certificate_path.exists())

    def test_certificate_can_be_used_for_signing(self):
        bundle = self.create()

        _, certificate, _ = certificates.load_pkcs12(bundle.pfx_path, PASSWORD)

        self.assertTrue(certificates.has_code_signing_usage(certificate))

        constraints = certificate.extensions.get_extension_for_class(x509.BasicConstraints).value
        self.assertFalse(constraints.ca)

        key_usage = certificate.extensions.get_extension_for_class(x509.KeyUsage).value
        self.assertTrue(key_usage.digital_signature)

    def test_thumbprint_survives_a_reload(self):
        bundle = self.create()
        reloaded = certificates.load_bundle(bundle.pfx_path, PASSWORD)

        self.assertEqual(bundle.thumbprint, reloaded.thumbprint)

    def test_public_certificate_can_be_described_without_the_pfx_password(self):
        bundle = self.create()

        public = certificates.load_public_bundle(bundle.certificate_path, bundle.pfx_path)

        self.assertEqual(public.common_name, "Test Publisher")
        self.assertEqual(public.thumbprint, bundle.thumbprint)
        self.assertEqual(public.not_valid_after, bundle.not_valid_after)
        self.assertEqual(public.pfx_path, bundle.pfx_path)

    def test_password_is_required(self):
        with self.assertRaises(certificates.CertificateError):
            self.create(password="")

    def test_wrong_password_is_reported(self):
        bundle = self.create()

        with self.assertRaises(certificates.CertificateError):
            certificates.load_bundle(bundle.pfx_path, "not-the-password")

    def test_subject_carries_the_organization_and_country(self):
        bundle = self.create(organization="Example Ltd", country="ca")

        self.assertIn("CN=Test Publisher", bundle.subject)
        self.assertIn("O=Example Ltd", bundle.subject)
        self.assertIn("C=CA", bundle.subject)

    def test_subject_carries_state_locality_and_email(self):
        bundle = self.create(
            state="British Columbia",
            locality="Williams Lake",
            email="dev@example.com",
        )

        self.assertIn("ST=British Columbia", bundle.subject)
        self.assertIn("L=Williams Lake", bundle.subject)
        self.assertIn("dev@example.com", bundle.subject)

    def test_invalid_email_is_rejected(self):
        with self.assertRaises(certificates.CertificateError):
            self.create(email="not-an-email")

    def test_country_must_be_two_letters(self):
        with self.assertRaises(certificates.CertificateError):
            self.create(country="Canada")

    def test_an_empty_common_name_is_rejected(self):
        with self.assertRaises(certificates.CertificateError):
            self.create(common_name="   ")

    def test_an_unusual_key_size_is_rejected(self):
        with self.assertRaises(certificates.CertificateError):
            self.create(key_size=1024)

    def test_validity_matches_the_request(self):
        bundle = self.create(days=30)
        remaining = (bundle.not_valid_after - datetime.now(timezone.utc)).days

        self.assertGreaterEqual(remaining, 29)
        self.assertLessEqual(remaining, 30)

    def test_that_a_pfx_can_be_exported_when_no_certificate_file_exists(self):
        bundle = self.create()
        bundle.certificate_path.unlink()

        exported = certificates.certificate_file_for(bundle, PASSWORD)

        self.assertTrue(exported.exists())
        self.assertIn(b"BEGIN CERTIFICATE", exported.read_bytes())

    def test_reported_status_lists_the_paths(self):
        bundle = self.create()
        description = certificates.describe_bundle(bundle)

        self.assertIn("Thumbprint:", description)
        self.assertIn(str(bundle.pfx_path), description)


if __name__ == "__main__":
    unittest.main()