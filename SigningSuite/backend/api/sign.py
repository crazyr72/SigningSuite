"""REST endpoints for signing files."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .. import config
from ..services import signing as signing_service
from ..services.signing import SigningError

router = APIRouter(tags=["signing"])


def _resolve_stored_certificate(certificate_name: str) -> Path:
    """Resolve a stored certificate filename safely inside the certificate directory."""

    cleaned = certificate_name.strip()
    if not cleaned or Path(cleaned).name != cleaned:
        raise HTTPException(status_code=400, detail="Invalid certificate name.")

    cert_dir = config.certificate_directory().resolve()
    candidate = (cert_dir / cleaned).resolve()
    if candidate.parent != cert_dir:
        raise HTTPException(status_code=400, detail="Invalid certificate name.")

    if candidate.suffix.lower() not in (".pfx", ".p12"):
        raise HTTPException(status_code=400, detail="Certificate must be a .pfx or .p12 file.")

    if not candidate.exists() or not candidate.is_file():
        raise HTTPException(status_code=404, detail="Selected certificate was not found.")

    return candidate


@router.post("/sign")
async def sign_files(
    files: list[UploadFile] = File(...),
    pfx_file: UploadFile | None = File(None),
    certificate_name: str = Form(""),
    password: str = Form(...),
    timestamp_url: str = Form(""),
    output_folder: str = Form("in_place"),
) -> dict[str, Any]:
    """Sign uploaded files with an uploaded or stored .pfx certificate.

    An uploaded .pfx is saved temporarily, used for signing, then deleted.
    Signed files are written to the storage directory and can be downloaded
    individually.
    """

    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    has_upload = pfx_file is not None and bool(pfx_file.filename)
    stored_name = certificate_name.strip()

    if not has_upload and not stored_name:
        raise HTTPException(
            status_code=400,
            detail="Choose a .pfx certificate file or select a stored certificate.",
        )

    stored_pfx_path: Path | None = None
    if has_upload:
        assert pfx_file is not None and pfx_file.filename is not None
        pfx_suffix = Path(pfx_file.filename).suffix.lower()
        if pfx_suffix not in (".pfx", ".p12"):
            raise HTTPException(status_code=400, detail="Certificate must be a .pfx or .p12 file.")
    else:
        stored_pfx_path = _resolve_stored_certificate(stored_name)

    # Save uploaded files to a temporary working directory.
    work_dir = Path(tempfile.mkdtemp(prefix="signing-suite-sign-"))

    try:
        # Resolve the PFX path (uploaded into work_dir, or existing stored file).
        if has_upload:
            assert pfx_file is not None and pfx_file.filename is not None
            pfx_path = work_dir / Path(pfx_file.filename).name
            pfx_path.write_bytes(await pfx_file.read())
        else:
            assert stored_pfx_path is not None
            pfx_path = stored_pfx_path

        # Save each file to sign.
        source_paths: list[Path] = []
        for upload in files:
            if not upload.filename:
                continue
            target = work_dir / upload.filename
            target.write_bytes(await upload.read())
            source_paths.append(target)

        if not source_paths:
            raise HTTPException(status_code=400, detail="No valid files to sign.")

        # Web uploads are temporary files. Use a separate temporary output
        # directory for copy mode; the final download copy is stored below.
        if output_folder not in ("in_place", "storage"):
            raise HTTPException(status_code=400, detail="Unknown output mode.")
        output_directory = work_dir / "signed" if output_folder == "storage" else None

        # Build and run the signing request.
        request = signing_service.SigningRequest(
            files=source_paths,
            pfx_path=pfx_path,
            password=password,
            timestamp_url=timestamp_url or None,
            output_directory=output_directory,
        )

        results = signing_service.sign_files(request)

        # Move signed results into the storage directory for download.
        storage_dir = config.STORAGE_DIR
        storage_dir.mkdir(parents=True, exist_ok=True)

        signed_files: list[dict[str, Any]] = []
        for result in results:
            if result.succeeded and result.signed_path and result.signed_path.exists():
                # Store with a unique name to avoid collisions.
                stored_name = "%s_%s" % (result.signed_path.stem, result.signed_path.suffix)
                stored_path = storage_dir / stored_name
                # Handle name collisions.
                counter = 1
                while stored_path.exists():
                    stored_name = "%s_%d%s" % (result.signed_path.stem, counter, result.signed_path.suffix)
                    stored_path = storage_dir / stored_name
                    counter += 1

                import shutil
                shutil.copy2(result.signed_path, stored_path)

                signed_files.append({
                    "source": result.source_path.name,
                    "signed_file": stored_name,
                    "download_url": "/api/sign/download/%s" % stored_name,
                    "succeeded": True,
                })
            else:
                signed_files.append({
                    "source": result.source_path.name,
                    "succeeded": False,
                    "error": result.message,
                })

        return {
            "request_id": request.request_id,
            "summary": signing_service.summarise(results),
            "files": signed_files,
        }

    except SigningError as error:
        raise HTTPException(status_code=400, detail=str(error))
    finally:
        # Copy mode adds a subdirectory, so clean up the whole work tree.
        import shutil
        shutil.rmtree(work_dir, ignore_errors=True)


@router.get("/sign/download/{name}")
async def download_signed_file(name: str) -> FileResponse:
    """Download a signed file from the storage directory."""

    storage_dir = config.STORAGE_DIR
    file_path = storage_dir / name

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Signed file not found.")

    return FileResponse(str(file_path), filename=name)