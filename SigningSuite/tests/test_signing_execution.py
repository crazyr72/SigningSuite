"""Signing execution tests with a simulated osslsigncode backend."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend import config
from backend.services import backends, signing


class SigningExecutionTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self._temporary.name)
        self.source = self.directory / "program.exe"
        self.original = config.PORTABLE_EXECUTABLE_MARKER + b"original-program"
        self.signed = config.PORTABLE_EXECUTABLE_MARKER + b"signed-program"
        self.source.write_bytes(self.original)
        self.pfx = self.directory / "test.pfx"
        self.pfx.write_bytes(b"test certificate")
        self.backend = backends.Backend(
            backends.OSSLSIGNCODE,
            "test backend",
            True,
            Path("osslsigncode"),
        )

    def tearDown(self):
        self._temporary.cleanup()

    def request(self, output_directory=None):
        return signing.SigningRequest(
            files=[self.source],
            pfx_path=self.pfx,
            password="secret",
            output_directory=output_directory,
        )

    def successful_run(self, command):
        output = Path(command[command.index("-out") + 1])
        output.write_bytes(self.signed)
        return subprocess.CompletedProcess(command, 0, b"", b"")

    def test_in_place_uses_distinct_tool_output_and_replaces_source(self):
        with (
            mock.patch.object(signing.backends, "resolve_backend", return_value=self.backend),
            mock.patch.object(signing.backends, "run_command", side_effect=self.successful_run) as run,
        ):
            results = signing.sign_files(self.request())

        self.assertTrue(results[0].succeeded, results[0].message)
        self.assertEqual(self.source.read_bytes(), self.signed)
        command = run.call_args.args[0]
        input_path = Path(command[command.index("-in") + 1])
        output_path = Path(command[command.index("-out") + 1])
        self.assertEqual(input_path, self.source)
        self.assertNotEqual(output_path, input_path)
        self.assertFalse(output_path.exists())

    def test_copy_preserves_source_and_replaces_existing_destination(self):
        output_directory = self.directory / "output"
        output_directory.mkdir()
        destination = output_directory / self.source.name
        destination.write_bytes(b"old destination")

        with (
            mock.patch.object(signing.backends, "resolve_backend", return_value=self.backend),
            mock.patch.object(signing.backends, "run_command", side_effect=self.successful_run),
        ):
            results = signing.sign_files(self.request(output_directory))

        self.assertTrue(results[0].succeeded, results[0].message)
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual(destination.read_bytes(), self.signed)
        self.assertEqual(results[0].signed_path, destination)

    def test_failed_in_place_signing_preserves_source_and_removes_tool_output(self):
        failed = subprocess.CompletedProcess([], 1, b"", b"simulated failure")
        with (
            mock.patch.object(signing.backends, "resolve_backend", return_value=self.backend),
            mock.patch.object(signing.backends, "run_command", return_value=failed) as run,
        ):
            results = signing.sign_files(self.request())

        self.assertFalse(results[0].succeeded)
        self.assertEqual(self.source.read_bytes(), self.original)
        command = run.call_args.args[0]
        output_path = Path(command[command.index("-out") + 1])
        self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()
