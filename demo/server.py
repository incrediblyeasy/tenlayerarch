"""Local web server for the detector demo.  python -m demo.server   then open http://127.0.0.1:8765"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .engine import ATTACKS, DURATION_S, analyse, analyse_csv, train, make_session
from ten_layer_detector.sim.realism import PLATFORMS

HERE = Path(__file__).parent


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json", extra=None):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        try:
            if u.path == "/":
                return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/options":
                return self._send(200, json.dumps({"platforms": list(PLATFORMS), "attacks": ATTACKS, "duration": DURATION_S}))
            if u.path == "/api/run":
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                st = q.get("strength")
                r = analyse(q.get("platform", "multirotor_hover"), q.get("attack", "step"), float(q.get("onset", 40)), int(q.get("seed", 1)), float(st) if st else None)
                return self._send(200, json.dumps(r))
            if u.path == "/api/sample.csv":
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                s, _ = make_session(q.get("platform", "multirotor_hover"), q.get("attack", "ramp"), float(q.get("onset", 40)), int(q.get("seed", 5)))
                return self._send(200, s.to_csv(index=False), "text/csv", {"Content-Disposition": "attachment; filename=sample_session.csv"})
            return self._send(404, json.dumps({"error": "not found"}))
        except Exception as e:  # shown in the page
            return self._send(400, json.dumps({"error": str(e)}))

    def do_POST(self):
        try:
            if urlparse(self.path).path == "/api/upload":
                n = int(self.headers.get("Content-Length", 0))
                return self._send(200, json.dumps(analyse_csv(self.rfile.read(n).decode("utf-8", "replace"))))
            return self._send(404, json.dumps({"error": "not found"}))
        except Exception as e:
            return self._send(400, json.dumps({"error": str(e)}))

    def log_message(self, *a):
        pass


def main():
    print("Loading detector (first run trains it, about 20 s)...", flush=True)
    train()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Ready: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    main()
