"""Sign one or more files, either in place or into a separate output folder.

Uses osslsigncode on Linux. The private key (.pfx) may be provided as an uploaded
file per request, or as a path to a stored certificate.
"""

from __future__ import annotations

import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Sequence

from . import backends
from .backends import SigningError

ProgressCallback = Callable[[str], None]


@dataclass(frozen=True)
class SigningResult:
    """The outcome for a single file."""

    source_path: Path
    signed_path: Path | None
    succeeded: bool
    message: str = ""


@dataclass
class SigningRequest:
    """Everything a signing run needs."""

    files: Sequence[Path | str]
    pfx_path: Path | str | None = None
    password: str = ""
    backend: str = "auto"
    timestamp_url: str | None = None
    hash_algorithm: str = "SHA256"
    output_directory: Path | str | None = None
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))


def _report(progress: ProgressCallback | None, message: str) -> None:
    if progress is not None:
        progress(message)


def _destination(source: Path, output_directory: Path | None) -> Path:
    """Return where a file ends up: itself, or the output folder beside it."""
    return source if output_directory is None else output_directory / source.name


def sign_files(
    request: SigningRequest,
    progress: ProgressCallback | None = None,
) -> list[SigningResult]:
    """Sign every file in the request and return one result per file."""

    sources = [Path(path) for path in request.files]

    if not sources:
        raise SigningError("Select at least one file to sign.")

    pfx_path = Path(request.pfx_path) if request.pfx_path else None

    if pfx_path is None or not pfx_path.exists():
        raise SigningError("Choose a .pfx certificate file before signing.")

    if not request.password:
        raise SigningError("Enter the password for the .pfx certificate.")

    backend = backends.resolve_backend(request.backend)
    _report(progress, "Using %s." % backend.label)

    output_directory = Path(request.output_directory) if request.output_directory else None

    if output_directory is not None:
        output_directory.mkdir(parents=True, exist_ok=True)

    results: list[SigningResult | None] = [None] * len(sources)
    signable: list[int] = []

    for index, source in enumerate(sources):
        if config_is_signable(source):
            signable.append(index)
            continue
        results[index] = SigningResult(source, None, False, "This file type cannot hold a signature.")
        _report(progress, "Skipped %s: this file type cannot hold a signature." % source.name)

    if signable:
        targets = [sources[index] for index in signable]
        signed = _sign_one_at_a_time(backend, request, targets, output_directory, progress)
        for index, result in zip(signable, signed):
            results[index] = result

    return [result for result in results if result is not None]


def _sign_one_at_a_time(
    backend: backends.Backend,
    request: SigningRequest,
    sources: list[Path],
    output_directory: Path | None,
    progress: ProgressCallback | None,
) -> list[SigningResult]:
    """Drive osslsigncode, one file at a time."""

    results: list[SigningResult] = []

    for source in sources:
        destination = _destination(source, output_directory)
        tool_output = destination.with_name(
            ".%s-%s.signing%s" % (destination.stem, request.request_id, destination.suffix)
        )

        try:
            # osslsigncode requires distinct input and output paths. Keep the
            # destination untouched until a complete signed file is available.
            destination.parent.mkdir(parents=True, exist_ok=True)
            command = backends.build_osslsigncode_sign_command(
                backend.executable,
                request.pfx_path,
                request.password,
                source,
                tool_output,
                request.hash_algorithm,
                request.timestamp_url,
            )
            completed = backends.run_command(command)

            if completed.returncode != 0:
                raise SigningError(backends.describe_failure(completed))

            tool_output.replace(destination)

        except (SigningError, OSError) as error:
            try:
                tool_output.unlink(missing_ok=True)
            except OSError:
                pass
            results.append(SigningResult(source, None, False, str(error)))
            _report(progress, "Failed %s: %s" % (source.name, error))
        else:
            results.append(SigningResult(source, destination, True, "Signed"))
            _report(progress, "Signed %s" % destination.name)

    return results


def summarise(results: Sequence[SigningResult]) -> str:
    """Return the one line summary the UI shows once a run finishes."""

    if not results:
        return "Nothing was signed."

    signed = sum(1 for result in results if result.succeeded)
    failed = len(results) - signed

    if failed == 0:
        return "Signed %d file%s." % (signed, "" if signed == 1 else "s")

    return "Signed %d file%s, %d failed." % (signed, "" if signed == 1 else "s", failed)


# Local alias so signing.py doesn't need to import config at module load for tests
def config_is_signable(path: Path | str) -> bool:
    from .. import config
    return config.is_signable(path)