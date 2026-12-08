# Signing Suite

A **web application for code signing Windows executables**, accessible from anywhere at
`https://sign.fergusons.club`. Runs in a Docker container on your QNAP NAS.

Built with **FastAPI** for the backend, **React 19 + Vite + Bootstrap** for the frontend,
and **cryptography** + **osslsigncode** for the actual Authenticode signing work.

## What it does

- **Certificates** — Create a self-signed code-signing certificate, or import a `.pfx` you already own. Download the public `.crt` to share, or the `.pfx` to reuse.
- **Sign** — Upload `.exe`, `.dll`, `.msi`, `.ps1`, and other signable files, choose a certificate, and sign them. Download the signed files when done.
- **Verify** — Upload a file and check what Windows would report about its Authenticode signature (via `osslsigncode -verify` on Linux; full Windows-trust verification requires a Windows machine).

## Requirements

- QNAP with Container Station running
- SSH access to the QNAP (`ssh crazyr72@192.168.1.245`)
- WAN port 443 forwarded to the QNAP (for public HTTPS via Caddy)
- DNS: `sign.fergusons.club` points to your QNAP's public IP

## Setup on the QNAP

See `deploy/QNAP-DEPLOYMENT.md` for the full step-by-step runbook.

## How it is put together

```
signing_suite/
  config.py         paths, constants, signable formats
  services/
    certificates.py create and load certificates             (no Qt)
    backends.py     find osslsigncode, build its commands    (no Qt)
    signing.py      run the signing, report per file         (no Qt)
    verification.py check Authenticode status via osslsigncode (no Qt)
  api/
    certs.py        REST endpoints for certificate management
    sign.py         REST endpoints for signing files
    verify.py       REST endpoints for verifying signatures
  main.py           FastAPI app, CORS, /health
frontend/           React 19 + Vite + Bootstrap SPA
tests/              unit tests
```

## Notes and limits

- **Signing on Linux uses `osslsigncode`.** It writes a valid Authenticode signature that Windows recognizes, but the Linux container cannot query Windows' trust stores. To see whether Windows reports a signature as *Valid* (trusted) vs *Unknown Publisher*, check the file on a Windows machine.
- **Certificate creation works anywhere** — it only needs the `cryptography` library.
- **Private keys are stored in `storage/certificates/`** inside the container, exactly like the desktop Program Signer app. The `.pfx` and `.key` files are git-ignored because a private key never belongs in a repository.
- **A self-signed signature is only trusted where the certificate is trusted.** Use **Trust certificate on this PC** on a Windows machine to make Windows report the signature as valid.
- **Only Windows** can fully verify trust. The container's verification tells you whether a signature block exists and is well-formed.