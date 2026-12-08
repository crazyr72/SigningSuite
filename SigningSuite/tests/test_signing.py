"""Tests for the signing service."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.services import signing, backends


class SigningRequestTests(unittest.TestCase):
    def test_signing_request_defaults(self):
        request = signing.SigningRequest(
            files=[Path("a.exe")],
            pfx_path=Path("cert.pfx"),
            password="secret",
        )

        self.assertEqual(request.backend, "auto")
        self.assertEqual(request.hash_algorithm, "SHA256")
        self.assertIsNone(request.timestamp_url)
        self.assertIsNone(request.output_directory)
        self.assertIsInstance(request.request_id, str)


class SummariseTests(unittest.TestCase):
    def test_nothing_signed(self):
        self.assertEqual(
            signing.summarise([]), "Nothing was signed."
        )

    def test_all_signed_uses_the_plural(self):
        results = [
            signing.SigningResult(Path("a.exe"), Path("a.exe"), True, ""),
            signing.SigningResult(Path("b.exe"), Path("b.exe"), True, ""),
        ]

        self.assertEqual(signing.summarise(results), "Signed 2 files.")

    def test_a_failure_is_counted(self):
        results = [
            signing.SigningResult(Path("a.exe"), Path("a.exe"), True, ""),
            signing.SigningResult(Path("b.exe"), None, False, "denied"),
        ]

        self.assertEqual(signing.summarise(results), "Signed 1 file, 1 failed.")


class SignableFormatTests(unittest.TestCase):
    """Which file types Authenticode can and cannot write into."""

    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self._temporary.name)

    def tearDown(self):
        self._temporary.cleanup()

    def make_program(self, name):
        """Create a file that looks like a portable executable."""

        from backend import config

        target = self.directory / name
        target.write_bytes(config.PORTABLE_EXECUTABLE_MARKER + b"\x00" * 64)
        return target

    def make_text(self, name, text="Write-Output 'hello'\n"):
        target = self.directory / name
        target.write_text(text, encoding="utf-8")
        return target

    def test_a_program_is_signable_whatever_it_is_named(self):
        from backend import config

        for name in ("app.exe", "library.dll", "extension.pyd", "driver.sys", "odd.thing"):
            self.assertTrue(config.is_signable(self.make_program(name)), name)

    def test_script_and_package_formats_are_matched_by_extension(self):
        from backend import config

        for name in ("deploy.ps1", "module.psm1", "setup.msi", "installer.cab", "tool.js"):
            self.assertTrue(config.is_signable(self.make_text(name)), name)

    def test_python_and_plain_data_are_not_signable(self):
        from backend import config

        for name in ("hello.py", "notes.txt", "data.json", "archive.zip", "noextension"):
            self.assertFalse(config.is_signable(self.make_text(name)), name)


if __name__ == "__main__":
    unittest.main()