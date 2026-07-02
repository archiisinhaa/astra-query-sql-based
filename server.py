from __future__ import annotations

import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from app.ai_engine import ask, execute_sql, sql_doctor
from app.analytics import anomalies, overview, samples, top_products
from app.database import initialize_database, schema_summary

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"


class AstraHandler(BaseHTTPRequestHandler):
    server_version = "AstraQueryLocal/1.0"

    def log_message(self, fmt: str, *args) -> None:
        return

    def _send_json(self, payload, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/overview":
            self._send_json(overview())
            return
        if path == "/api/anomalies":
            self._send_json(anomalies())
            return
        if path == "/api/schema":
            self._send_json(schema_summary())
            return
        if path == "/api/samples":
            self._send_json({"samples": samples()})
            return
        if path == "/api/top-products":
            self._send_json({"rows": top_products()})
            return
        if path in ("/", "/index.html"):
            self._send_file(WEB / "index.html")
            return
        safe = path.lstrip("/")
        if ".." in safe:
            self.send_error(400)
            return
        self._send_file(WEB / safe)

    def do_POST(self):
        path = urlparse(self.path).path
        payload = self._read_json()
        if path == "/api/query":
            self._send_json(execute_sql(str(payload.get("sql", "")), int(payload.get("limit", 120))))
            return
        if path == "/api/ask":
            self._send_json(ask(str(payload.get("question", ""))))
            return
        if path == "/api/doctor":
            self._send_json(sql_doctor(str(payload.get("sql", ""))))
            return
        if path == "/api/reset":
            initialize_database(force=True)
            self._send_json({"ok": True, "message": "Database reset and reseeded."})
            return
        self.send_error(404)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AstraQuery AI local SQL lab")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    initialize_database()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), AstraHandler)
    print(f"AstraQuery AI running at http://127.0.0.1:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
