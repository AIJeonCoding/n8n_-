#!/usr/bin/env python3
"""CJ대한통운 추적 HTTP 서버.

n8n (Docker) 에서 host.docker.internal:5680/track 으로 POST 호출하면
cj_tracker.track()을 실행해 JSON 반환.

실행:
    python3 cj_tracker_server.py
    → http://localhost:5680 에서 listen
"""
import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))
from cj_tracker import track

PORT = 5680


class TrackHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/track":
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as e:
            self._send_json(400, {"ok": False, "error": f"invalid json: {e}"})
            return

        invc_no = str(data.get("invcNo") or data.get("trackingNumber") or "").strip()
        if not invc_no:
            self._send_json(400, {"ok": False, "error": "invcNo missing"})
            return

        print(f"[track] {invc_no}")
        try:
            result = track(invc_no)
            self._send_json(200, result)
            print(f"  → {result.get('currentStatus', 'FAIL')}")
        except Exception as e:
            self._send_json(500, {"ok": False, "error": f"track failed: {e}", "invcNo": invc_no})
            print(f"  ✗ {e}")

    def do_GET(self):
        # health check
        if self.path == "/health":
            self._send_json(200, {"ok": True, "service": "cj_tracker"})
            return
        self._send_json(405, {"ok": False, "error": "POST /track only"})

    def log_message(self, *_):
        return  # 기본 로그 silent (print로 대체)


if __name__ == "__main__":
    print(f"cj_tracker_server listening on http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), TrackHandler).serve_forever()
