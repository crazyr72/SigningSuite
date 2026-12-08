# Signing Suite — QNAP Deployment Runbook

Move `sign.fergusons.club` to a Docker container on the QNAP NAS (`192.168.1.245`).

## Prerequisites

- QNAP with Container Station running and the `caddy` container already active
- SSH access to the QNAP (`ssh crazyr72@192.168.1.245` with your `id_ed25519` key)
- WAN port 443 already forwards to the QNAP
- DNS: `sign.fergusons.club` points to your QNAP's public IP
- Outbound internet from the QNAP (for `pip install` and `npm ci`)

## Step 1: Copy project files to the QNAP

From your Windows machine (`c:\Git\SigningSuite`):

```powershell
# Create the target directory on the QNAP
ssh crazyr72@sparenas "mkdir -p /share/CACHEDEV1_DATA/signingsuite"

# Copy the project (excluding .venv, node_modules, dist, storage, .env)
scp -r C:\Git\SigningSuite\* crazyr72@sparenas:/share/CACHEDEV1_DATA/signingsuite/
```

> **Note:** The `.dockerignore` excludes `.venv/`, `node_modules/`, `dist/`, `storage/`, and `.env` so they won't bloat the copy.

## Step 2: Set up storage directory on the QNAP

```bash
# On the QNAP (via SSH)
mkdir -p /share/CACHEDEV1_DATA/signingsuite/storage
chmod 755 /share/CACHEDEV1_DATA/signingsuite/storage
```

## Step 3: Create the .env file on the QNAP

```bash
# On the QNAP
cd /share/CACHEDEV1_DATA/signingsuite
cp .env.qnap.example .env
vi .env
```

Set:
- `SIGNINGSUITE_JWT_SECRET` — generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- `SIGNINGSUITE_ADMIN_USERNAME=carey`
- `SIGNINGSUITE_ADMIN_PASSWORD=<strong password>`

## Step 4: Build and start the container

```bash
# On the QNAP
cd /share/CACHEDEV1_DATA/signingsuite

# Check Docker is available
D=/share/CACHEDEV1_DATA/.qpkg/container-station/bin/docker
$D version

# Build and start
$D compose up -d --build

# Verify it's running
$D ps --filter name=signingsuite
$D logs signingsuite --tail 30
```

> If `docker compose` is not available, use `$D run` with the equivalent flags.

## Step 5: Verify the container is healthy

```bash
# From the QNAP or any LAN machine
curl -s http://127.0.0.1:8030/health
# → {"status":"healthy","application":"Signing Suite",...}

# From a LAN machine (through Caddy, after Step 6)
curl -s https://sign.fergusons.club/health
```

## Step 6: Update the QNAP Caddy reverse proxy

The QNAP Caddy container needs a site block for `sign.fergusons.club`.

Edit `/share/Container/caddy-config/Caddyfile` on the QNAP and add the contents of
`deploy/Caddy.sign.qnap` to the file.

Then reload Caddy:

```bash
D=/share/CACHEDEV1_DATA/.qpkg/container-station/bin/docker
$D exec caddy caddy reload --config /etc/caddy/Caddyfile
```

> If the reload reports "config unchanged" (inode trap), restart the container instead:
> `$D restart caddy`

## Step 7: Verify end-to-end

From a LAN device:

```bash
curl -s https://sign.fergusons.club/health
# → {"status":"healthy",...}
```

Open `https://sign.fergusons.club` in a browser and confirm the Signing Suite loads.

## Files added to the project

| File | Purpose |
|------|---------|
| `Dockerfile` | Multi-stage Docker build (Node frontend build + Python runtime + osslsigncode) |
| `docker-compose.yml` | QNAP deployment with bind-mounted storage |
| `.env.qnap.example` | Environment template for QNAP |
| `.dockerignore` | Excludes .venv, node_modules, dist, storage, .env |
| `deploy/Caddy.sign.qnap` | Caddy site block for `sign.fergusons.club` |
| `deploy/QNAP-DEPLOYMENT.md` | This runbook |

## Notes and limits

- **Signing on Linux uses `osslsigncode`.** It writes a valid Authenticode signature that Windows recognizes, but the Linux container cannot query Windows' trust stores. To see whether Windows reports a signature as *Valid* (trusted) vs *Unknown Publisher*, check the file on a Windows machine.
- **Certificate creation works anywhere** — it only needs the `cryptography` library.
- **Private keys are stored in `storage/certificates/`** inside the container, exactly like the desktop Program Signer app. The `.pfx` and `.key` files are git-ignored because a private key never belongs in a repository.
- **A self-signed signature is only trusted where the certificate is trusted.** Download the `.crt` and use **Trust certificate on this PC** on a Windows machine to make Windows report the signature as valid.
- **Only Windows** can fully verify trust. The container's verification tells you whether a signature block exists and is well-formed.