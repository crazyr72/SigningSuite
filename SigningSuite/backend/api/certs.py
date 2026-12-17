"""REST endpoints for certificate management."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .. import config
from ..services import certificates
from ..services.certificates import CertificateError

router = APIRouter(tags=["certificates"])


@router.get("/certs/list")
async def list_certificates() -> dict[str, Any]:
    """List stored certificates with metadata from their public certificates."""

    cert_dir = config.certificate_directory()
    items: list[dict[str, Any]] = []

    if cert_dir.exists():
        for pfx in sorted(cert_dir.glob("*.pfx")):
            crt = pfx.with_name(pfx.stem + ".crt")
            key = pfx.with_name(pfx.stem + ".key")
            item = {
                "name": pfx.name,
                "pfx": str(pfx),
                "certificate": str(crt) if crt.exists() else None,
                "private_key": str(key) if key.exists() else None,
            }

            if crt.exists():
                try:
                    bundle = certificates.load_public_bundle(crt, pfx)
                except CertificateError:
                    # Keep the file listed so the user can download or delete it.
                    pass
                else:
                    item.update({
                        "common_name": bundle.common_name,
                        "subject": bundle.subject,
                        "thumbprint": bundle.thumbprint,
                        "fingerprint": bundle.fingerprint,
                        "valid_from": bundle.not_valid_before.isoformat(),
                        "valid_until": bundle.not_valid_after.isoformat(),
                        "serial_number": bundle.serial_number,
                        "expires_in_days": bundle.expires_in_days,
                    })

            items.append(item)

    return {"certificates": items}


def _resolve_certificate_filenames(certificate_name: str, common_name: str) -> tuple[str, str]:
    """Choose safe .pfx and .crt filenames without overwriting existing certs by accident."""

    cleaned = certificate_name.strip()
    if cleaned:
        if Path(cleaned).name != cleaned:
            raise HTTPException(status_code=400, detail="Invalid certificate file name.")

        stem = cleaned
        for ext in (".pfx", ".p12", ".crt"):
            if stem.lower().endswith(ext):
                stem = stem[: -len(ext)]
                break

        if not stem or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", stem):
            raise HTTPException(
                status_code=400,
                detail="Certificate file name may only contain letters, numbers, dots, hyphens, and underscores.",
            )
        return f"{stem}.pfx", f"{stem}.crt"

    cert_dir = config.certificate_directory()
    if not (cert_dir / config.DEFAULT_PFX_NAME).exists():
        return config.DEFAULT_PFX_NAME, config.DEFAULT_CERTIFICATE_NAME

    slug = re.sub(r"[^a-z0-9]+", "-", common_name.strip().lower()).strip("-") or "signing-suite"
    candidate = slug
    counter = 2
    while (cert_dir / f"{candidate}.pfx").exists():
        candidate = f"{slug}-{counter}"
        counter += 1
    return f"{candidate}.pfx", f"{candidate}.crt"


@router.post("/certs/create")
async def create_certificate(
    common_name: str = Form(...),
    password: str = Form(...),
    organization: str = Form(""),
    organizational_unit: str = Form(""),
    locality: str = Form(""),
    state: str = Form(""),
    country: str = Form(""),
    email: str = Form(""),
    certificate_name: str = Form(""),
    days: int = Form(config.DEFAULT_VALID_DAYS),
    key_size: int = Form(config.DEFAULT_KEY_SIZE),
) -> dict[str, Any]:
    """Create a self-signed code-signing certificate and store it."""

    pfx_name, crt_name = _resolve_certificate_filenames(certificate_name, common_name)

    try:
        bundle = certificates.create_code_signing_certificate(
            common_name=common_name,
            password=password,
            organization=organization,
            organizational_unit=organizational_unit,
            country=country,
            state=state,
            locality=locality,
            email=email,
            days=days,
            key_size=key_size,
            pfx_name=pfx_name,
            certificate_name=crt_name,
        )
    except CertificateError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "name": Path(bundle.pfx_path).name if bundle.pfx_path else pfx_name,
        "common_name": bundle.common_name,
        "subject": bundle.subject,
        "thumbprint": bundle.thumbprint,
        "fingerprint": bundle.fingerprint,
        "valid_from": bundle.not_valid_before.isoformat(),
        "valid_until": bundle.not_valid_after.isoformat(),
        "serial_number": bundle.serial_number,
        "pfx_path": str(bundle.pfx_path),
        "certificate_path": str(bundle.certificate_path),
        "expires_in_days": bundle.expires_in_days,
    }


@router.post("/certs/import")
async def import_certificate(
    pfx_file: UploadFile = File(...),
    password: str = Form(...),
) -> dict[str, Any]:
    """Import an existing .pfx certificate from an uploaded file."""

    suffix = Path(pfx_file.filename or "imported.pfx").suffix.lower()
    if suffix not in (".pfx", ".p12"):
        raise HTTPException(status_code=400, detail="File must be a .pfx or .p12 certificate.")

    # Save the uploaded PFX to a temporary file to load it.
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await pfx_file.read())
        tmp_path = Path(tmp.name)

    try:
        bundle = certificates.load_bundle(tmp_path, password)
    except CertificateError as error:
        tmp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error))

    # Persist the PFX in the certificate directory so it can be reused.
    cert_dir = config.certificate_directory()
    dest_pfx = cert_dir / tmp_path.name
    dest_crt = cert_dir / (tmp_path.stem + ".crt")

    try:
        # Copy the PFX
        dest_pfx.write_bytes(tmp_path.read_bytes())
        # Export the public certificate
        certificates.export_public_certificate(tmp_path, password, dest_crt)

        bundle = certificates.load_bundle(dest_pfx, password)

        return {
            "common_name": bundle.common_name,
            "subject": bundle.subject,
            "thumbprint": bundle.thumbprint,
            "fingerprint": bundle.fingerprint,
            "valid_from": bundle.not_valid_before.isoformat(),
            "valid_until": bundle.not_valid_after.isoformat(),
            "serial_number": bundle.serial_number,
            "pfx_path": str(dest_pfx),
            "certificate_path": str(dest_crt),
            "expires_in_days": bundle.expires_in_days,
        }
    finally:
        tmp_path.unlink(missing_ok=True)


@router.get("/certs/download/{name}")
async def download_certificate(name: str) -> FileResponse:
    """Download a stored certificate file (.pfx or .crt)."""

    cert_dir = config.certificate_directory()
    file_path = cert_dir / name

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Certificate file not found.")

    if file_path.suffix.lower() not in (".pfx", ".p12", ".crt", ".key"):
        raise HTTPException(status_code=400, detail="Not a certificate file.")

    return FileResponse(str(file_path), filename=file_path.name)


@router.delete("/certs/{name}")
async def delete_certificate(name: str) -> dict[str, str]:
    """Delete a stored certificate and its related files."""

    cert_dir = config.certificate_directory()
    pfx_path = cert_dir / name

    if not pfx_path.exists():
        raise HTTPException(status_code=404, detail="Certificate not found.")

    # Remove the PFX and any associated .crt/.key files.
    pfx_path.unlink()
    for ext in (".crt", ".key"):
        related = pfx_path.with_name(pfx_path.stem + ext)
        if related.exists():
            related.unlink()

    return {"status": "deleted", "name": name}