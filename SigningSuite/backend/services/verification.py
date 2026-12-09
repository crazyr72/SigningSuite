"""Read the Authenticode status of a file using osslsigncode on Linux.

``osslsigncode -verify`` reports whether a signature block is present and well-formed.
It cannot check Windows trust (that needs a Windows machine), so the result tells you
whether the file is signed, not whether Windows would report it as trusted.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from . import backends
from .backends import SigningError

ProgressCallback = Callable[[str], None]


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
                subject=parsed["subject"],
                issuer=parsed["issuer"] or parsed["subject"],
                not_before=parsed["not_before"],
                not_after=parsed["not_after"],
            )
        )

    return results