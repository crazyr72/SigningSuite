"""Read the Authenticode status of a file using osslsigncode on Linux.

``osslsigncode -verify`` reports whether a signature block is present and well-formed.
It cannot check Windows trust (that needs a Windows machine), so the result tells you
whether the file is signed, not whether Windows would report it as trusted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Sequence

from . import backends
from .backends import SigningError

ProgressCallback = Callable[[str], None]

# osslsigncode prints names as "/CN=Name/O=Org/C=CA". A new attribute starts at a
# slash that is followed by "KEY=", so slashes inside a value are left alone.
_NAME_SEPARATOR = re.compile(r"/(?=[A-Za-z][A-Za-z0-9.]*=)")


def format_name(name: str) -> str:
    """Return a certificate name as ``CN=Name, O=Org, C=CA``.

    Anything that is not in the ``/KEY=value/KEY=value`` form is returned unchanged.
    """

    text = (name or "").strip()

    if not text.startswith("/"):
        return text

    parts = [part.strip() for part in _NAME_SEPARATOR.split(text[1:]) if part.strip()]

    return ", ".join(parts)


def format_date(value: str) -> str:
    """Return an osslsigncode date such as ``Dec  8 21:22:40 2026 GMT`` as ``2026-12-08 21:22 UTC``.

    The value is returned unchanged when it cannot be understood.
    """

    text = " ".join((value or "").split())

    if not text:
        return ""

    cleaned = text[:-4] if text.upper().endswith(" GMT") else text

    try:
        parsed = datetime.strptime(cleaned, "%b %d %H:%M:%S %Y")
    except ValueError:
        return text

    return parsed.strftime("%Y-%m-%d %H:%M UTC")


@dataclass(frozen=True)
class SignatureStatus:
    """What osslsigncode reports about one file's signature."""

    file_path: Path
    signed: bool
    status: str = ""
    subject: str = ""
    issuer: str = ""
    not_before: str = ""
    not_after: str = ""

    @property
    def is_signed(self) -> bool:
        """Return whether a signature is present at all."""
        return self.signed

    @property
    def friendly_status(self) -> str:
        """Return a plain language version of the status."""
        if self.signed:
            return self.status or "Signed"
        return "Not signed"


def verify_files(
    files: Sequence[Path | str],
    progress: ProgressCallback | None = None,
) -> list[SignatureStatus]:
    """Check every file and return one status per file, in the order given."""

    paths = [Path(path) for path in files]

    if not paths:
        raise SigningError("Select at least one file to check.")

    backend = backends.resolve_backend(backends.OSSLSIGNCODE)

    results: list[SignatureStatus] = []

    for path in paths:

        if progress is not None:
            progress("Checking %s..." % path.name)

        command = backends.build_osslsigncode_verify_command(backend.executable, path)
        completed = backends.run_command(command)

        parsed = backends.parse_verify_output(backends.decode_output(completed.stdout))

        results.append(
            SignatureStatus(
                file_path=path,
                signed=parsed["signed"],
                status=parsed["status"],
                subject=format_name(parsed["subject"]),
                issuer=format_name(parsed["issuer"] or parsed["subject"]),
                not_before=format_date(parsed["not_before"]),
                not_after=format_date(parsed["not_after"]),
            )
        )

    return results