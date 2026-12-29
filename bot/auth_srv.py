import json, os, random, re, secrets, sqlite3, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = '/opt/taxi/web/taxi.db'

def norm_ph(v):
    d = re.sub(r'\D+', '', str(v or ''))
    if len(d) == 11 and d[0] in ('7', '8'): return '7' + d[1:]
    if len(d) == 10 and d[0] == '9': return '7' + d
    return d

def get_tokens():
    s = open('/opt/taxi/bot.py', encoding='utf-8', errors='ignore').read()
    m1 = re.search(r'BOT_TOKEN\s*=\s*["\']([^"\']+)["\']', s)
    m2 = re.search(r'MAX_TOKEN\s*=\s*["\']([^"\']+)["\']', s)
    return (m1.group(1) if m1 else ''), (m2.group(1) if m2 else '')

def get_bot_links():
    tg_tok, max_tok = get_tokens()
    tg_user, max_user = '', ''
    if tg_tok:
        try:
            u = 'https://' + 'api.telegram.org/bot' + tg_tok + '/getMe'
            r = json.loads(urllib.request.urlopen(u, timeout=4).read().decode())
            tg_user = (r.get('result') or {}).get('username', '')
        except Exception:
            pass
    if max_tok:
        try:
            u = 'https://' + 'botapi.max.ru/me'
            req = urllib.request.Request(u, headers={'Authorization': max_tok})
            r = json.loads(urllib.request.urlopen(req, timeout=4).read().decode())
            max_user = r.get('username') or ''
        except Exception:
            pass
    return tg_user, max_user

def send_tg(chat_id, text):
    tg_tok, _ = get_tokens()
    if not tg_tok or not chat_id: return False
    try:
        u = 'https://' + 'api.telegram.org/bot' + tg_tok + '/sendMessage'
        data = urllib.parse.urlencode({'chat_id': str(chat_id), 'text': text}).encode('utf-8')
        urllib.request.urlopen(u, data=data, timeout=5)
        return True
    except Exception:
        return False

def send_max(user_id, text):
    _, max_tok = get_tokens()
    if not max_tok or not user_id: return False
    try:
        u = 'https://' + 'botapi.max.ru/messages?user_id=' + str(int(user_id))
        body = json.dumps({'text': text}).encode('utf-8')
        req = urllib.request.Request(u, data=body, headers={'Authorization': max_tok, 'Content-Type': 'application/json'}, method='POST')
        urllib.request.urlopen(req, timeout=5)
        return True
    except Exception:
        return False

def find_targets(c, ph):
    tg_ids, max_ids = set(), set()
    c.execute('CREATE TABLE IF NOT EXISTS tg_users (phone TEXT PRIMARY KEY, chat_id TEXT, source TEXT)')
    try:
        for r in c.execute("SELECT uid FROM passengers WHERE phone=? AND msgr='max'", (ph,)).fetchall():
            if r[0]: max_ids.add(str(r[0]))
    except Exception: pass
    for r in c.execute('SELECT chat_id, source FROM tg_users WHERE phone=?', (ph,)).fetchall():
        if r[0]:
            if (r[1] or '').lower() == 'max' or str(r[0]).startswith('-'):
                max_ids.add(str(r[0]).lstrip('-'))
            else:
                tg_ids.add(str(r[0]))
    try:
        cols = [x[1] for x in c.execute('PRAGMA table_info(drivers)').fetchall()]
        for row in c.execute('SELECT * FROM drivers').fetchall():
            d = dict(zip(cols, row))
            if norm_ph(d.get('ph') or d.get('phone') or '') == ph:
                for k in ('tg_id', 'chat_id', 'telegram_id', 'uid'):
                    if d.get(k): tg_ids.add(str(d[k]))
                for k in ('max_id', 'max_uid', 'max_user_id'):
                    if d.get(k): max_ids.add(str(d[k]))
    except Exception:
        pass
    return list(tg_ids), list(max_ids)

class H(BaseHTTPRequestHandler):
    def _json(self, obj, st=200):
        out = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(st)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        c = sqlite3.connect(DB)
        c.execute('CREATE TABLE IF NOT EXISTS auth_codes (phone TEXT PRIMARY KEY, code TEXT, exp INT, tries INT)')
        c.execute('CREATE TABLE IF NOT EXISTS auth_tokens (token TEXT PRIMARY KEY, phone TEXT, created INT)')
        c.execute('CREATE TABLE IF NOT EXISTS tg_users (phone TEXT PRIMARY KEY, chat_id TEXT, source TEXT)')
        c.commit()

        if u.path == '/auth_req':
            ph = norm_ph((qs.get('ph') or [''])[0])
            if len(ph) != 11:
                c.close(); return self._json({'ok': False, 'err': 'Введите полный номер телефона'})
            code = f'{random.randint(1000, 9999)}'
            c.execute('REPLACE INTO auth_codes (phone, code, exp, tries) VALUES (?, ?, ?, 0)', (ph, code, int(time.time()) + 300))
            c.commit()
            tg_ids, max_ids = find_targets(c, ph)
            c.close()
            msg = f'🔐 Код входа в сервис «Север-Юг»: {code}\nНикому не сообщайте этот код.'
            sent_tg = any(send_tg(cid, msg) for cid in tg_ids)
            sent_max = any(send_max(mid, msg) for mid in max_ids)
            tg_u, max_u = get_bot_links()
            return self._json({'ok': True, 'sent': bool(sent_tg or sent_max), 'tg_bot': tg_u, 'max_bot': max_u})

        if u.path == '/auth_verify':
            ph = norm_ph((qs.get('ph') or [''])[0])
            code = str((qs.get('code') or [''])[0]).strip()
            row = c.execute('SELECT code, exp, tries FROM auth_codes WHERE phone=?', (ph,)).fetchone()
            if not row:
                c.close(); return self._json({'ok': False, 'err': 'Сначала запросите код'})
            if int(time.time()) > row[1]:
                c.execute('DELETE FROM auth_codes WHERE phone=?', (ph,)); c.commit(); c.close()
                return self._json({'ok': False, 'err': 'Код истёк, запросите новый'})
            if row[2] >= 3:
                c.execute('DELETE FROM auth_codes WHERE phone=?', (ph,)); c.commit(); c.close()
                return self._json({'ok': False, 'err': 'Превышено число попыток'})
            if code != row[0]:
                c.execute('UPDATE auth_codes SET tries=tries+1 WHERE phone=?', (ph,)); c.commit(); c.close()
                return self._json({'ok': False, 'err': 'Неверный код'})
            tok = secrets.token_urlsafe(24)
            c.execute('DELETE FROM auth_codes WHERE phone=?', (ph,))
            c.execute('INSERT INTO auth_tokens (token, phone, created) VALUES (?, ?, ?)', (tok, ph, int(time.time())))
            c.commit(); c.close()
            return self._json({'ok': True, 'token': tok, 'phone': '+' + ph})


        if u.path == '/drv_reg':
            ph = norm_ph((qs.get('ph') or [''])[0])
            name = ((qs.get('name') or [''])[0]).strip()[:80]
            car = ((qs.get('car') or [''])[0]).strip()[:60]
            color = ((qs.get('color') or [''])[0]).strip()[:30]
            plate = ((qs.get('plate') or [''])[0]).strip().upper()[:20]
            inn = re.sub(r'\D+', '', ((qs.get('inn') or [''])[0]))[:12]
            cls = ((qs.get('classes') or ['econom'])[0]).strip()[:60] or 'econom'
            if len(ph) != 11 or not name or not car or not plate:
                c.close(); return self._json({'ok': False, 'err': 'Заполните ФИО, авто и госномер'})
            c.execute('CREATE TABLE IF NOT EXISTS driver_profiles (phone TEXT PRIMARY KEY, car TEXT, color TEXT, plate TEXT, inn TEXT, created INT)')
            c.execute('REPLACE INTO driver_profiles (phone, car, color, plate, inn, created) VALUES (?, ?, ?, ?, ?, ?)', (ph, car, color, plate, inn, int(time.time())))
            row = c.execute('SELECT code, approved FROM drivers WHERE phone=?', (ph,)).fetchone()
            if row:
                c.commit(); c.close()
                return self._json({'ok': True, 'approved': bool(row[1]), 'pending': not bool(row[1]), 'code': row[0]})
            dcode = 'D' + str(random.randint(10000000, 99999999))
            tg_ids, max_ids = find_targets(c, ph)
            tg_uid = int(tg_ids[0]) if tg_ids and tg_ids[0].isdigit() else 0
            max_uid = max_ids[0] if max_ids else ''
            c.execute('INSERT INTO drivers (code, plat, uid, name, phone, classes, approved, on_line, debt, sub, max_uid) VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0.0, ?, ?)',
                      (dcode, 'app', tg_uid, name, ph, cls, '', max_uid))
            c.commit(); c.close()
            akey = open('/opt/taxi/admin_key.txt').read().strip()
            dom = 'xn----ctbefb0ed3i.online'
            u_ok = f'https://{dom}/drv_approve?code={dcode}&act=ok&key={akey}'
            u_no = f'https://{dom}/drv_approve?code={dcode}&act=no&key={akey}'
            msg = (f'🆕 Заявка нового водителя ({dcode}):\n'
                   f'👤 {name}\n📱 +{ph}\n🚘 {color} {car} ({plate})\n'
                   f'📄 ИНН: {inn or "не указан"}\n🏷 Тарифы: {cls}\n\n'
                   f'✅ Одобрить:\n{u_ok}\n\n❌ Отклонить:\n{u_no}')
            send_tg('1304496435', msg)
            send_max('78594608', msg)
            return self._json({'ok': True, 'approved': False, 'pending': True, 'code': dcode})

        if u.path == '/drv_approve':
            dcode = ((qs.get('code') or [''])[0]).strip()
            act = ((qs.get('act') or [''])[0]).strip()
            key = ((qs.get('key') or [''])[0]).strip()
            akey = open('/opt/taxi/admin_key.txt').read().strip()
            if not key or key != akey:
                c.close()
                self.send_response(403); self.end_headers(); self.wfile.write('Ошибка доступа'.encode('utf-8')); return
            row = c.execute('SELECT name, phone, uid, max_uid FROM drivers WHERE code=?', (dcode,)).fetchone()
            if not row:
                c.close()
                self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers()
                self.wfile.write('<h3>Заявка уже обработана или не найдена</h3>'.encode('utf-8')); return
            name, ph, tg_uid, max_uid = row
            if act == 'ok':
                c.execute('UPDATE drivers SET approved=1 WHERE code=?', (dcode,))
                c.commit()
                note = f'✅ {name}, ваша анкета водителя одобрена! Откройте приложение «Север-Юг» и выходите на линию.'
                if tg_uid: send_tg(str(tg_uid), note)
                if max_uid: send_max(str(max_uid), note)
                res_html = f'<h2 style="color:green;font-family:sans-serif">✅ Водитель {name} (+{ph}) одобрен и допущен на линию!</h2>'
            else:
                c.execute('DELETE FROM drivers WHERE code=?', (dcode,))
                c.commit()
                res_html = f'<h2 style="color:red;font-family:sans-serif">❌ Заявка водителя {name} (+{ph}) отклонена.</h2>'
            c.close()
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers()
            self.wfile.write(res_html.encode('utf-8')); return

        if u.path == '/auth_check':
            tok = str((qs.get('token') or [''])[0]).strip()
            row = c.execute('SELECT phone FROM auth_tokens WHERE token=?', (tok,)).fetchone()
            c.close()
            return self._json({'ok': bool(row), 'phone': ('+' + row[0]) if row else ''})

        c.close()
        self._json({'ok': False}, 404)

    def log_message(self, *a): pass

if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', 8083), H).serve_forever()
