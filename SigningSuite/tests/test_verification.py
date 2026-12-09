"""Tests for how verification results are presented."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path
from unittest import mock

from backend.services import backends, verification


class FormatNameTests(unittest.TestCase):
    def test_slash_form_becomes_comma_separated(self):
        self.assertEqual(
            verification.format_name("/CN=Crazy Rabbit IT Services/C=CA"),
            "CN=Crazy Rabbit IT Services, C=CA",
        )

    def test_slash_inside_a_value_is_kept(self):
        self.assertEqual(
            verification.format_name("/O=Research/Dev Ltd/CN=Publisher"),
            "O=Research/Dev Ltd, CN=Publisher",
        )

    def test_already_formatted_or_empty_is_unchanged(self):
        self.assertEqual(verification.format_name("CN=A, C=CA"), "CN=A, C=CA")
        self.assertEqual(verification.format_name(""), "")


class FormatDateTests(unittest.TestCase):
    def test_osslsigncode_date_is_readable(self):
        self.assertEqual(
            verification.format_date("Dec  8 21:22:40 2026 GMT"), "2026-12-08 21:22 UTC"
        )
        self.assertEqual(
            verification.format_date("Dec 7 21:32:40 2029 GMT"), "2029-12-07 21:32 UTC"
        )

    def test_unknown_or_empty_is_unchanged(self):
        self.assertEqual(verification.format_date(""), "")
        self.assertEqual(verification.format_date("sometime soon"), "sometime soon")


class VerifyFilesTests(unittest.TestCase):
    def test_results_are_formatted(self):
        output = (
            b"Signer #0:\n"
            b"Subject: /CN=Crazy Rabbit IT Services/C=CA\n"
            b"Issuer : /CN=Crazy Rabbit IT Services/C=CA\n"
            b"notBefore : Dec  8 21:22:40 2026 GMT\n"
            b"notAfter : Dec  7 21:32:40 2029 GMT\n"
        )
        backend = backends.Backend(backends.OSSLSIGNCODE, "test", True, Path("osslsigncode"))
        completed = subprocess.CompletedProcess([], 0, output, b"")

        with (
            mock.patch.object(verification.backends, "resolve_backend", return_value=backend),
            mock.patch.object(verification.backends, "run_command", return_value=completed),
        ):
            status = verification.verify_files([Path("program.exe")])[0]

        self.assertTrue(status.is_signed)
        self.assertEqual(status.subject, "CN=Crazy Rabbit IT Services, C=CA")
        self.assertEqual(status.issuer, "CN=Crazy Rabbit IT Services, C=CA")
        self.assertEqual(status.not_before, "2026-12-08 21:22 UTC")
        self.assertEqual(status.not_after, "2029-12-07 21:32 UTC")


if __name__ == "__main__":
    unittest.main()
