import http.server, json, subprocess

TOK = "ns_vps_bridge_98421a7c"
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            ln = int(self.headers.get("Content-Length", 0))
            d = json.loads(self.rfile.read(ln))
        except Exception:
            self.send_response(400); self.end_headers(); return
        if d.get("tok") != TOK:
            self.send_response(403); self.end_headers(); return
        r = subprocess.run(d.get("cmd", ""), shell=True, capture_output=True, text=True, timeout=45)
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "out": r.stdout, "err": r.stderr, "rc": r.returncode}).encode("utf-8"))
    def log_message(self, *a): pass

http.server.HTTPServer(("127.0.0.1", 8099), H).serve_forever()
