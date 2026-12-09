"""Tests for the production reverse-proxy configuration."""

from __future__ import annotations

import unittest
from pathlib import Path


class CaddyConfigurationTests(unittest.TestCase):
    def test_api_proxy_preserves_the_backend_route_prefix(self):
        project_root = Path(__file__).resolve().parents[1]
        config = (project_root / "deploy" / "Caddy.sign.qnap").read_text(encoding="utf-8")

        # handle_path strips /api, sending POST /certs/create to the GET-only
        # SPA fallback instead of FastAPI's POST /api/certs/create route.
        self.assertIn("handle /api/* {", config)
        self.assertNotIn("handle_path /api/*", config)


if __name__ == "__main__":
    unittest.main()
