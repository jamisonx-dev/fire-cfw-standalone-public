"""Serve the editor with a simulated Fire instead of real MIDI: py tests/serve_fake.py  ->  http://localhost:5506   (/old = a v0.51, which can only be read)"""
import http.server
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        if self.path.startswith("/real"):
            pass
        else:
            fake = (ROOT / "tests/fake_fire.js").read_text(encoding="utf-8")
            fake += ("\nwindow.FIRE = new FakeFire({ version: %d }); window.MIDI = fakeMidi(FIRE);"
                     "\nnavigator.requestMIDIAccess = async () => MIDI.access;\n") % (11 if self.path.startswith("/old") else 12)
            page = page.replace("<script>", "<script>" + fake + "</script>\n<script>", 1)
        body = page.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 5506), H).serve_forever()
