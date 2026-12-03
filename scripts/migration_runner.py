#!/usr/bin/env python3
"""Run the one-time migration, then expose a minimal health endpoint."""
from __future__ import annotations

import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from migrate_ai_hub_data import main


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        body = b'{"status":"migration_complete"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Avoid logging request data or environment values.
        print("health-check request")


if __name__ == "__main__":
    main()
    port = int(os.environ.get("PORT", "10000"))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()
