"""Paths, constants and small helpers shared by the whole application.

The signing half is deliberately identical in behaviour to the desktop signing tool,
because the services modules read their defaults from here.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APPLICATION_NAME = "Signing Suite"
APPLICATION_VERSION = "0.1.0"

# storage/ sits beside the package so the GUI runs from a plain checkout. A frozen
# build is a different story: a container unpacks into a filesystem where user data
# must live on a mounted volume, so we honour the env override.
if os.environ.get("SIGNINGSUITE_DATA_DIR"):
    PROJECT_ROOT = Path(os.environ["SIGNINGSUITE_DATA_DIR"]).resolve()
elif getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[1]

STORAGE_DIR = PROJECT_ROOT / "storage"
CERTIFICATE_DIR = STORAGE_DIR / "certificates"

DEFAULT_PFX_NAME = "signing-suite.pfx"
DEFAULT_CERTIFICATE_NAME = "signing-suite.crt"

DEFAULT_COMMON_NAME = "Signing Suite"
DEFAULT_VALID_DAYS = 1095
DEFAULT_KEY_SIZE = 3072
KEY_SIZES = (2048, 3072, 4096)

SIGNING_HASH_ALGORITHM = "SHA256"

# Only used when the user asks for a timestamp.
DEFAULT_TIMESTAMP_URL = "http://timestamp.digicert.com"

# Formats that keep their signature somewhere other than a PE certificate table, so
# they are recognised by their extension. Anything that is a portable executable is
# handled by is_signable() instead, whatever it happens to be named.
EXTENSION_SIGNED_SUFFIXES = (
    # PowerShell scripts and related files
    "ps1", "psm1", "psd1", "ps1xml", "psc1", "cdxml", "mof",
    # Windows Script Host
    "js", "vbs", "wsf",
    # Installer and catalogue formats that carry their own signature
    "msi", "msp", "cab", "cat",
)

# Every Windows portable executable begins with these two bytes.
PORTABLE_EXECUTABLE_MARKER = b"MZ"

# Security headers applied to every response.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


def is_windows() -> bool:
    """Return whether signing can run on this machine."""
    return os.name == "nt"


def suffix_of(path: Path | str) -> str:
    """Return a file's extension without its dot, in lower case."""
    return Path(path).suffix.lower().lstrip(".")


def is_portable_executable(path: Path | str) -> bool:
    """Return whether a file starts with the marker every Windows program has."""
    try:
        with open(path, "rb") as handle:
            return handle.read(2) == PORTABLE_EXECUTABLE_MARKER
    except OSError:
        return False


def is_signable(path: Path | str) -> bool:
    """Return whether Authenticode can write a signature into this file."""
    if is_portable_executable(path):
        return True
    return suffix_of(path) in EXTENSION_SIGNED_SUFFIXES


def certificate_directory() -> Path:
    """Return the default certificate folder, creating it when missing."""
    CERTIFICATE_DIR.mkdir(parents=True, exist_ok=True)
    return CERTIFICATE_DIR