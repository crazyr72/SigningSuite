"""Tests for the backend tool wrappers and output parsers."""

from __future__ import annotations

import unittest

from backend.services import backends


SIGNED_OUTPUT_REAL_FORMAT = """
File: program.exe
Number of signatures: 1
Signer #0:
Subject: CN=My Publisher, O=My Company, C=CA
Issuer : CN=My CA, O=My Company, C=CA
Serial : 1234567890ABCDEF
Certificate expiration date:
notBefore : Dec  1 12:00:00 2026 GMT
notAfter : Dec  1 12:00:00 2027 GMT
Authenticated attributes:
Message digest algorithm: SHA256
"""


SIGNED_OUTPUT_SPACED_VARIANT = """
Signature is present.
Subject: CN=My Publisher
Issuer: CN=My CA
Not Before: Dec  1 12:00:00 2026 GMT
Not After: Dec  1 12:00:00 2027 GMT
"""


UNSIGNED_OUTPUT = """
File: program.exe
program.exe is not signed
No Authenticode signature found.
"""


class ParseVerifyOutputTests(unittest.TestCase):
    def test_real_osslsigncode_format_populates_all_fields(self):
        result = backends.parse_verify_output(SIGNED_OUTPUT_REAL_FORMAT)

        self.assertTrue(result["signed"])
        self.assertEqual(result["status"], "Signature present")
        self.assertEqual(result["subject"], "CN=My Publisher, O=My Company, C=CA")
        self.assertEqual(result["issuer"], "CN=My CA, O=My Company, C=CA")
        self.assertEqual(result["not_before"], "Dec  1 12:00:00 2026 GMT")
        self.assertEqual(result["not_after"], "Dec  1 12:00:00 2027 GMT")

    def test_spaced_variant_populates_all_fields(self):
        result = backends.parse_verify_output(SIGNED_OUTPUT_SPACED_VARIANT)

        self.assertTrue(result["signed"])
        self.assertEqual(result["subject"], "CN=My Publisher")
        self.assertEqual(result["issuer"], "CN=My CA")
        self.assertEqual(result["not_before"], "Dec  1 12:00:00 2026 GMT")
        self.assertEqual(result["not_after"], "Dec  1 12:00:00 2027 GMT")

    def test_unsigned_file_is_not_signed(self):
        result = backends.parse_verify_output(UNSIGNED_OUTPUT)

        self.assertFalse(result["signed"])
        self.assertEqual(result["status"], "Not signed")
        self.assertEqual(result["subject"], "")
        self.assertEqual(result["issuer"], "")
        self.assertEqual(result["not_before"], "")
        self.assertEqual(result["not_after"], "")

    def test_empty_output_is_not_signed(self):
        result = backends.parse_verify_output("")

        self.assertFalse(result["signed"])
        self.assertEqual(result["status"], "Not signed")

    def test_issuer_with_space_before_colon_is_parsed(self):
        output = "Issuer : CN=Intermediate CA\nSubject : CN=Publisher\n"
        result = backends.parse_verify_output(output)

        self.assertTrue(result["signed"])
        self.assertEqual(result["issuer"], "CN=Intermediate CA")
        self.assertEqual(result["subject"], "CN=Publisher")

    def test_not_before_and_not_after_without_spaces_are_parsed(self):
        output = "notBefore: Dec  1 12:00:00 2026 GMT\nnotAfter: Dec  1 12:00:00 2027 GMT\n"
        result = backends.parse_verify_output(output)

        self.assertTrue(result["signed"])
        self.assertEqual(result["not_before"], "Dec  1 12:00:00 2026 GMT")
        self.assertEqual(result["not_after"], "Dec  1 12:00:00 2027 GMT")


if __name__ == "__main__":
    unittest.main()