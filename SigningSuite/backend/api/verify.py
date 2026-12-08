"""REST endpoints for verifying signatures."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..services import verification as verification_service
from ..services.verification import SignatureStatus
from ..services.signing import SigningError

router = APIRouter(tags=["verification"])


@router.post("/verify")
async def verify_files(
    files: list[UploadFile] = File(...),
) -> dict[str, Any]:
    """Verify the Authenticode signature of uploaded files using osslsigncode."""

    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    work_dir = Path(tempfile.mkdtemp(prefix="signing-suite-verify-"))

    try:
        source_paths: list[Path] = []
        for upload in files:
            if not upload.filename:
                continue
            target = work_dir / upload.filename
            target.write_bytes(await upload.read())
            source_paths.append(target)

        if not source_paths:
            raise HTTPException(status_code=400, detail="No valid files to verify.")

        results = verification_service.verify_files(source_paths)

        return {
            "files": [
                {
                    "file": status.file_path.name,
                    "signed": status.is_signed,
                    "status": status.friendly_status,
                    "subject": status.subject,
                    "issuer": status.issuer,
                    "not_before": status.not_before,
                    "not_after": status.not_after,
                }
                for status in results
            ]
        }

    except SigningError as error:
        raise HTTPException(status_code=400, detail=str(error))
    finally:
        for item in work_dir.iterdir():
            item.unlink(missing_ok=True)
        work_dir.rmdir()