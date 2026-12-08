"""Tests for the API routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from backend.main import app


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["application"], "Signing Suite")


class CertsListTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @mock.patch("backend.api.certs.config")
    def test_list_certificates_returns_empty(self, mock_config):
        temp_dir = Path(tempfile.mkdtemp())
        mock_config.certificate_directory.return_value = temp_dir

        response = self.client.get("/api/certs/list")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"certificates": []})


if __name__ == "__main__":
    unittest.main()