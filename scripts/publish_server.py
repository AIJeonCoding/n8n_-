#!/usr/bin/env python3
"""
n8n에서 HTTP POST로 호출하면 티스토리에 자동 발행하는 로컬 서버.
POST /publish { "title": "...", "content": "...", "tags": ["...", "..."] }
"""

import json
import subprocess
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime

SCRIPT_DIR = Path(__file__).parent
OUTPUT_DIR = SCRIPT_DIR.parent / "output" / "blog"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
BLOG_NAME = "aiautomate"
PORT = 5679


class PublishHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/publish":
            self.send_response(404)
            self.end_headers()
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_length).decode("utf-8"))

        title = body.get("title", "제목 없음")
        html_content = body.get("content", "")
        tags = body.get("tags", [])

        html_path = OUTPUT_DIR / f"post_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        html_path.write_text(html_content, encoding="utf-8")

        cmd = [
            sys.executable,
            str(SCRIPT_DIR / "tistory_post.py"),
            "post",
            BLOG_NAME,
            title,
            str(html_path),
        ]
        if tags:
            cmd.append(",".join(tags))

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode == 0:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "ok",
                "message": result.stdout.strip(),
                "url": f"https://{BLOG_NAME}.tistory.com"
            }).encode())
            print(f"[OK] {title}")
        else:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "error",
                "message": result.stderr.strip()
            }).encode())
            print(f"[FAIL] {title}: {result.stderr[:200]}")

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), PublishHandler)
    print(f"발행 서버 시작: http://localhost:{PORT}/publish")
    print("n8n에서 POST 요청을 기다리는 중...")
    server.serve_forever()
