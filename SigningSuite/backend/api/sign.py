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


@router.post("/sign")
async def sign_files(
    files: list[UploadFile] = File(...),
    pfx_file: UploadFile = File(...),
    password: str = Form(...),
    timestamp_url: str = Form(""),
    output_folder: str = Form("in_place"),
) -> dict[str, Any]:
    """Sign uploaded files with an uploaded .pfx certificate.

    The .pfx is saved temporarily, used for signing, then deleted. Signed files
    are written to the storage directory and can be downloaded individually.
    """

    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    if not pfx_file.filename:
        raise HTTPException(status_code=400, detail="No certificate file provided.")

    pfx_suffix = Path(pfx_file.filename).suffix.lower()
    if pfx_suffix not in (".pfx", ".p12"):
        raise HTTPException(status_code=400, detail="Certificate must be a .pfx or .p12 file.")

    # Save uploaded files to a temporary working directory.
    work_dir = Path(tempfile.mkdtemp(prefix="signing-suite-sign-"))

    try:
        # Save the PFX.
        pfx_path = work_dir / pfx_file.filename
        pfx_path.write_bytes(await pfx_file.read())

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