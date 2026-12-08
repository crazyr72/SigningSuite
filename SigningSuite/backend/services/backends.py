"""Find and drive the tools that can write and verify an Authenticode signature.

On Linux (this container) ``osslsigncode`` is the signing tool. It is installed via
apt in the Docker image and is always available.

Everything in this module is free of Qt so it can be tested on its own.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


class SigningError(RuntimeError):
    """Raised when a file cannot be signed or verified, or a tool cannot be found."""


@dataclass(frozen=True)
class Backend:
    """One signing tool and whether it was found on this machine."""

    key: str
    label: str
    available: bool
    executable: Path | None = None
    detail: str = ""

    def describe(self) -> str:
        """Return a single line suitable for the diagnostics dialog."""



def find_osslsigncode() -> Path | None:
    """Return ``osslsigncode`` from PATH or its installed location, if present."""

    for name in ("osslsigncode", "osslsigncode.exe"):
        found = shutil.which(name)
        if found:
            return Path(found)

    installed = Path(OSSLSIGNCODE_PATH)
    return installed if installed.exists() else None


def available_backends() -> list[Backend]:
    """Return every backend with its availability resolved."""

    osslsigncode = find_osslsigncode()

    return [
        Backend(
            OSSLSIGNCODE,
            "osslsigncode",
            osslsigncode is not None,
            osslsigncode,
            "install osslsigncode to use it",
        ),
    ]


def resolve_backend(preferred: str = "auto") -> Backend:
    """Return the backend to use, honouring an explicit choice when given."""

    backends = {backend.key: backend for backend in available_backends()}
    wanted = (preferred or "auto").lower()

    if wanted != "auto":
        backend = backends.get(wanted)

        if backend is None:
            raise SigningError("Unknown signing tool: %s" % preferred)

        if not backend.available:
            raise SigningError("%s is not available (%s)." % (backend.label, backend.detail))

        return backend

    for backend in available_backends():
        if backend.available:
            return backend

    raise SigningError(
        "No signing tool was found. Install osslsigncode to sign on Linux."
    )


def supports_https_timestamps(preferred: str = "auto") -> bool:
    """Return whether the backend that would be used can reach an HTTPS timestamp server.

    ``osslsigncode`` accepts both ``http://`` and ``https://`` timestamp servers.
    """



def build_osslsigncode_sign_command(
    executable: Path,
    pfx_path: Path | str,
    password: str,
    input_path: Path | str,
    output_path: Path | str,
    hash_algorithm: str = "SHA256",
    timestamp_url: str | None = None,
) -> list[str]:
    """Build an ``osslsigncode sign`` invocation, which needs a separate output."""

    command = [
        str(executable),
        "sign",
        "-pkcs12",
        str(pfx_path),
        "-pass",
        password,
        "-h",
        hash_algorithm.lower(),
        "-in",
        str(input_path),
        "-out",
        str(output_path),
    ]

    if timestamp_url:
        command += ["-t", timestamp_url]

    return command


def build_osslsigncode_verify_command(
    executable: Path,
    file_path: Path | str,
) -> list[str]:
    """Build an ``osslsigncode -verify`` invocation to check a signature."""

    return [
        str(executable),
        "verify",
        "-in",
        str(file_path),
    ]


def run_command(command: Sequence[str], timeout: int = 600) -> subprocess.CompletedProcess:
    """Run a tool and capture its raw output."""

    try:
        return subprocess.run(
            [str(part) for part in command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=False,
            check=False,
            timeout=timeout,
        )
    except OSError as error:
        raise SigningError("Could not run %s: %s" % (Path(str(command[0])).name, error)) from error
    except subprocess.TimeoutExpired as error:
        raise SigningError("The signing tool timed out after %s seconds." % timeout) from error


def decode_output(data: bytes | None) -> str:
    """Decode captured tool output, tolerating any encoding damage."""

    if not data:
        return ""

    return data.decode("utf-8", errors="replace")


def describe_failure(completed: subprocess.CompletedProcess) -> str:
    """Return the most useful single line from a failed tool run."""

    text = (decode_output(completed.stderr) or decode_output(completed.stdout)).strip()

    if not text:
        return "the tool exited with code %s" % completed.returncode

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    return lines[-1] if lines else "the tool exited with code %s" % completed.returncode


def parse_verify_output(output: str) -> dict:
    """Parse ``osslsigncode -verify`` output into a structured result.

    Returns a dict with keys: ``signed`` (bool), ``status`` (str),
    ``subject`` (str), ``issuer`` (str), ``not_before`` (str), ``not_after`` (str).
    """

    result: dict = {
        "signed": False,
        "status": "",
        "subject": "",
        "issuer": "",
        "not_before": "",
        "not_after": "",
    }

    for line in output.splitlines():
        line = line.strip()
        if line.lower().startswith("signature is present"):
            result["signed"] = True
            result["status"] = "Signature present"
        elif "subject:" in line.lower():
            result["subject"] = line.split(":", 1)[1].strip() if ":" in line else ""
        elif "issuer:" in line.lower():
            result["issuer"] = line.split(":", 1)[1].strip() if ":" in line else ""
        elif "not before" in line.lower():
            result["not_before"] = line.split(":", 1)[1].strip() if ":" in line else ""
        elif "not after" in line.lower():
            result["not_after"] = line.split(":", 1)[1].strip() if ":" in line else ""

    if not result["signed"]:
        result["status"] = "Not signed"

    return result
    try:
        return resolve_backend(preferred).key == OSSLSIGNCODE
    except SigningError:
        return True


def quote_literal(value: str) -> str:
    """Return a single quoted shell literal for a command argument."""
    return "'" + str(value).replace("'", "'\\''") + "'"



OSSLSIGNCODE = "osslsigncode"