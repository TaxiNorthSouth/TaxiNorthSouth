import json, sqlite3, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        oid = int((qs.get('oid') or ['0'])[0])
        c = sqlite3.connect('/opt/taxi/web/taxi.db')
        c.execute('CREATE TABLE IF NOT EXISTS order_chat (id INTEGER PRIMARY KEY AUTOINCREMENT, oid INT, sender TEXT, text TEXT, ts INT)')
        if u.path == '/chat_send':
            snd = 'drv' if (qs.get('sender') or [''])[0] == 'drv' else 'pax'
            txt = ((qs.get('text') or [''])[0]).strip()[:400]
            if oid and txt:
                c.execute('INSERT INTO order_chat (oid, sender, text, ts) VALUES (?, ?, ?, ?)', (oid, snd, txt, int(time.time())))
                c.commit()
            c.close(); out = b'{"ok":true}'
        else:
            rows = c.execute('SELECT id, sender, text, ts FROM order_chat WHERE oid=? ORDER BY id ASC LIMIT 60', (oid,)).fetchall()
            c.close(); out = json.dumps({'ok': True, 'msgs': [{'id': r[0], 'sender': r[1], 'text': r[2], 'ts': r[3]} for r in rows]}, ensure_ascii=False).encode('utf-8')
        self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass
ThreadingHTTPServer(('127.0.0.1', 8082), H).serve_forever()
