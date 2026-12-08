"""Signing Suite FastAPI application.

Routes are mounted at the root (for example /health and /api/auth/login). Caddy on
the QNAP terminates TLS and reverse-proxies to this app on 0.0.0.0:8030.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# Ensure the backend package is importable when run as `python -m uvicorn backend.main:app`.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from . import config
from .api import certs, sign, verify


app = FastAPI(
    title=config.APPLICATION_NAME,
    version=config.APPLICATION_VERSION,
)

# CORS: the React SPA is served from the same host, but allow local dev too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(certs.router, prefix="/api")
app.include_router(sign.router, prefix="/api")
app.include_router(verify.router, prefix="/api")


@app.get("/health")
async def health():
    """Health check endpoint used by Docker and Caddy."""
    return {"status": "healthy", "application": config.APPLICATION_NAME}


# Serve the built React frontend (single-page app). All non-API routes fall back to
# index.html so client-side routing works.
frontend_dir = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if frontend_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dir / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        # Don't intercept API or health routes.
        if full_path.startswith(("api/", "health")):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        return FileResponse(str(frontend_dir / "index.html"))
else:
    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        return JSONResponse(
            {"detail": "Frontend not built. Run `npm run build` in frontend/."},
            status_code=503,
        )


def main() -> int:
    """Start the uvicorn server (used by the gui-scripts entry point)."""
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8030,
        reload=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())