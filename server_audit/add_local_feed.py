p = "/opt/taxi/driver_ext.py"
s = open(p, encoding="utf-8").read()

target = '        def do_GET(self):'
patch = (
    '        def do_GET(self):\n'
    '            if self.path.startswith("/feed"):\n'
    '                self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")\n'
    '                self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()\n'
    '                self.wfile.write(json.dumps(build_feed(ns["orders"]), ensure_ascii=False).encode("utf-8")); return'
)
assert target in s, "do_GET не найден"
if 'startswith("/feed")' not in s:
    s = s.replace(target, patch, 1)
    open(p, "w", encoding="utf-8").write(s)
    print("✅ Маршрут /feed добавлен в driver_ext.py!")
else:
    print("ℹ️ Маршрут /feed уже есть")
