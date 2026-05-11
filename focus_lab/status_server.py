"""
Tiny HTTP server so the React dashboard can poll focus-mode status.
Run with: python status_server.py
Listens on port 8765, serves CORS-friendly JSON at /focus_status.
"""

import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler

FLAG_FILE = "/tmp/focus_mode_active"
PORT = 8765


class StatusHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/focus_status":
            active = os.path.exists(FLAG_FILE)
            payload = json.dumps({"is_focus_active": active})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(payload.encode())
        else:
            self.send_response(404)
            self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()

    def log_message(self, format, *args):
        pass  # silence request logs


if __name__ == "__main__":
    print(f"[Focus Lab] Status server listening on http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), StatusHandler).serve_forever()
