import mimetypes, os
import datetime, json, re, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NTFY_IN = 'https:' + chr(47)*2 + 'ntfy' + chr(46) + 'sh' + chr(47) + 'taxi_ns_in_80252'
NTFY_OUT = 'https:' + chr(47)*2 + 'ntfy' + chr(46) + 'sh' + chr(47) + 'taxi_ns_drv_'

def _norm_ph(p):
    d = re.sub(r'\D', '', str(p or ''))
    return ('7' + d[1:]) if len(d) == 11 and d[0] in ('7', '8') else d

_ntfy_last = 0.0
def _ntfy_post(topic, obj):
    if topic == 'feed':
        return
    def _send():
        global _ntfy_last
        dt = time.time() - _ntfy_last
        if dt < 1.5:
            time.sleep(1.5 - dt)
        _ntfy_last = time.time()
        try:
            dst = ('https:' + chr(47)*2 + 'ntfy' + chr(46) + 'sh' + chr(47) + 'taxi_ns_out_820252') if topic == 'pax' else (NTFY_OUT + topic)
            req = urllib.request.Request(
                dst,
                data=json.dumps(obj, ensure_ascii=False).encode('utf-8'),
                headers={'Content-Type': 'application/json; charset=utf-8'},
                method='POST',
            )
            urllib.request.urlopen(req, timeout=6).read()
        except Exception as e:
            print('ntfy_post_err:', topic, e)
    threading.Thread(target=_send, daemon=True).start()

def build_feed(orders):
    op, ac = [], []
    for oid, o in list(orders.items()):
        st = o.get('st', 'search')
        m = re.search(r'\(?(\d+)\s*₽', str(o.get('tn', '')))
        p = int(m.group(1)) if m else int(o.get('p', 0) or o.get('pkm', 0) or 0)
        item = {'oid': oid, 'id': oid, 'st': st, 'fr': o.get('fr', ''), 'to': o.get('to', ''), 'tn': o.get('tn', ''), 'tc': o.get('tc', 'econom'), 'km': o.get('km', 0), 'min': o.get('min', 0), 'p': p, 'lat1': o.get('lat1'), 'lon1': o.get('lon1'), 'lat2': o.get('lat2'), 'lon2': o.get('lon2'), 'did': o.get('did')}
        if st in ('search', 'open', 'new'): op.append(item)
        elif st in ('taken', 'acc', 'arrived', 'arr', 'riding'):
            item['ph'] = o.get('ph', '') or o.get('p_phone', '')
            if o.get('pax_out'): item['pax_out'] = 1
            for k in ('dn', 'dp', 'car', 'wait_t0'):
                if o.get(k): item[k] = o[k]
            ac.append(item)
    return {'ts': int(time.time()), 'open': op, 'active': ac}

def setup_driver_ext(ns):
    def push_feed():
        return
        try:
            import base64, urllib.request
            data = build_feed(ns["orders"])
            _ntfy_post("feed", data)
            tk = open("/opt/taxi/.gh_tok").read().strip()
            u = "".join([
                "https://", "api.", "github.", "com",
                "/repos/TaxiNorthSouth/TaxiNorthSouth/contents/drv_feed.json",
            ])
            hdr = {"Authorization": "token " + tk, "User-Agent": "Bot"}
            sha = None
            try:
                sha = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=hdr), timeout=6).read()).get("sha")
            except Exception:
                pass
            pl = {
                "message": "feed",
                "content": base64.b64encode(json.dumps(data, ensure_ascii=False).encode("utf-8")).decode("ascii"),
            }
            if sha:
                pl["sha"] = sha
            urllib.request.urlopen(
                urllib.request.Request(u, data=json.dumps(pl).encode("utf-8"), headers=hdr, method="PUT"),
                timeout=8,
            ).read()
        except Exception as e:
            print("push_feed_err:", e)

    def get_roster():
        c = ns['dbc'](); out = []
        for r in c.execute("SELECT code, name, phone, classes, approved, on_line FROM drivers WHERE approved=1").fetchall():
            car = c.execute("SELECT brand, plate, color FROM cars WHERE d_code=? AND active=1", (r[0],)).fetchone()
            ym = datetime.datetime.now().strftime('%Y-%m')
            dn = c.execute("SELECT fare, COALESCE(km,0), ts, fr, to_addr FROM trip_history WHERE d_code=? AND st='done' AND CAST(ts AS TEXT) LIKE ? ORDER BY ts DESC, rowid DESC", (r[0], ym + '%')).fetchall()
            hist = [[str(x[2])[:16], x[3], x[4], int(x[0] or 0), round(float(x[1] or 0), 1)] for x in dn[:15]]
            out.append({'ok': True, 'code': r[0], 'name': str(r[1] or '').split()[0], 'phone': r[2], 'ph': r[2], 'on_line': int(r[5] or 0), 'car': f"{car[2]} {car[0]} ({car[1]})" if car else 'Авто не привязано', 'm': ym, 'd': len(dn), 'km': round(sum(float(x[1] or 0) for x in dn), 1), 's': int(sum(float(x[0] or 0) for x in dn)), 't': hist})
        c.close(); return {'drivers': out}

    def handle_drv(d):
        act, c = str(d.get('act', '')), ns['dbc']()
        if act == 'drv_login':
            ph, rid = _norm_ph(d.get('ph', '')), str(d.get('rid', ''))
            hit = next((x for x in get_roster()['drivers'] if _norm_ph(x['phone']) == ph), None)
            res = hit if hit else {'ok': False, 'err': 'Водитель не найден'}
            if rid: _ntfy_post(rid, res)
            c.close(); return res
        elif act == 'drv_line':
            c.execute("UPDATE drivers SET on_line=? WHERE code=?", (1 if d.get('on') else 0, str(d.get('did', ''))))
            c.commit(); c.close()
            if 'sync_fleet' in ns: ns['sync_fleet']()
            push_feed(); return {'ok': True}
        elif act == 'drv_take':
            oid, did = int(d.get('oid') or 0), str(d.get('did', ''))
            o = ns['orders'].get(oid)
            if o and o.get('st') in ('search', 'open', 'new'):
                drv = c.execute("SELECT name, phone FROM drivers WHERE code=?", (did,)).fetchone()
                car = c.execute("SELECT brand, plate, color FROM cars WHERE d_code=? AND active=1", (did,)).fetchone()
                dname = str(drv[0] or 'Водитель').split()[0] if drv else 'Водитель'
                cs = f"{car[2]} {car[0]} {car[1]}" if car else 'Авто уточняется'
                o['st'], o['did'], o['d_plat'] = 'taken', did, 'web'
                o['dn'], o['dp'], o['car'] = dname, (drv[1] if drv else ''), cs
                for mid in o.get('msgs', []):
                    try: ns['bot'].delete_message(mid[0], mid[1])
                    except Exception: pass
                o['msgs'] = []
                for mo in o.get('max_msgs', []):
                    if 'sync_max_edit' in ns: ns['sync_max_edit'](mo, None)
                o['max_msgs'] = []
                if 'push_web' in ns: ns['push_web'](f'o{oid}', {'st': 'acc', 'dn': dname, 'dp': drv[1] if drv else '', 'car': cs, 'text': f'🚕 Машина назначена! {cs} · {dname}'})
                if '_ntfy_push' in ns: ns['_ntfy_push']({'oid': oid, 's': 'acc', 'dn': dname, 'dp': drv[1] if drv else '', 'car': cs, 't': f'🚕 Машина назначена! {cs} · {dname}'})
                _ntfy_post('pax', {'oid': oid, 's': 'acc', 'dn': dname, 'dp': drv[1] if drv else '', 'car': cs, 't': f'🚕 Машина назначена! {cs} · {dname}'})
                if 'notify_passenger' in ns: ns['notify_passenger'](o, f"🚕 **Машина назначена! (#{oid})**\n🚘 **{cs}**\n👤 Водитель: {dname}\n📍 Едет на: `{o.get('fr','')}`", order_id=oid)
                push_feed(); c.close(); return {'ok': True}
            c.close(); return {'ok': False}
        elif act == 'drv_st':
            oid, st, did = int(d.get('oid') or 0), str(d.get('st', '')), str(d.get('did', ''))
            o = ns['orders'].get(oid)
            if o and str(o.get('did')) == did:
                o['st'] = st
                w_st = {'arrived': 'arr', 'riding': 'riding', 'done': 'done', 'canc': 'canc'}.get(st, st)
                msg_t = {'arrived': '📍 Водитель на месте!', 'riding': '🚀 Поехали!', 'done': '🏁 Поездка завершена!', 'canc': '❌ Заказ отменён'}.get(st, st)
                if 'push_web' in ns: ns['push_web'](f'o{oid}', {'st': w_st, 'text': msg_t})
                drv = c.execute("SELECT name, phone FROM drivers WHERE code=?", (did,)).fetchone()
                car = c.execute("SELECT brand, plate, color FROM cars WHERE d_code=? AND active=1", (did,)).fetchone()
                dname = str(drv[0] or 'Водитель').split()[0] if drv else 'Водитель'
                cs = f"{car[2]} {car[0]} {car[1]}" if car else 'Авто уточняется'
                ev_p = {'oid': oid, 's': w_st, 't': msg_t, 'dn': dname, 'dp': drv[1] if drv else '', 'car': cs}
                if w_st == 'arr':
                    o['wait_t0'] = o.get('wait_t0') or int(time.time())
                    ev_p['wait_t0'] = o['wait_t0']
                if '_ntfy_push' in ns: ns['_ntfy_push'](ev_p)
                _ntfy_post('pax', ev_p)
                if 'notify_passenger' in ns: ns['notify_passenger'](o, msg_t, order_id=oid)
                if st in ('done', 'canc'):
                    if 'log_driver_trip' in ns:
                        try: ns['log_driver_trip'](o, did, 'web', st)
                        except Exception: pass
                    if 'save_pax_hist' in ns:
                        try: ns['save_pax_hist'](o, st)
                        except Exception: pass
                    ns['orders'].pop(oid, None)
                push_feed(); c.close(); return {'ok': True}
            c.close(); return {'ok': False}
        c.close(); return {'ok': True}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _cors(self, code=200):
            self.send_response(code); self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS'); self.send_header('Access-Control-Allow-Headers', 'Content-Type'); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.end_headers()
        def do_OPTIONS(self): self._cors(200)
        def do_GET(self):
            p = self.path.split('?')[0]
        if p not in ('/feed', '/roster', '/state'):
            rel = 'index.html' if p == '/' else ('test/driver.html' if p == '/driver' else p.lstrip('/'))
            fp = os.path.normpath(os.path.join('/opt/taxi/web', rel))
            if fp.startswith('/opt/taxi/web') and os.path.isfile(fp):
                mt = mimetypes.guess_type(fp)[0] or 'application/octet-stream'
                if mt.startswith('text/') or 'javascript' in mt or 'json' in mt:
                    mt += '; charset=utf-8'
                self.send_response(200); self.send_header('Content-Type', mt); self.send_header('Cache-Control', 'no-store'); self.end_headers()
                self.wfile.write(open(fp, 'rb').read()); return
            if p == '/driver':
                self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers()
                html = "Ошибка"
                try: html = open('/opt/taxi/web/test/driver.html', encoding='utf-8').read()
                except Exception: pass
                self.wfile.write(html.encode('utf-8'))
            elif p == '/roster': self._cors(200); self.wfile.write(json.dumps(get_roster(), ensure_ascii=False).encode('utf-8'))
            elif p == '/state': self._cors(200); self.wfile.write(json.dumps(ns.get('_web_state', {}), ensure_ascii=False).encode('utf-8'))
            else: self._cors(200); self.wfile.write(json.dumps(build_feed(ns['orders']), ensure_ascii=False).encode('utf-8'))
        def do_POST(self):
            ln = int(self.headers.get('Content-Length', 0))
            d = json.loads(self.rfile.read(ln).decode('utf-8') or '{}')
            act = str(d.get('act', ''))
            if act.startswith('drv_'): res = handle_drv(d)
            elif act == 'out':
                oid = int(d.get('oid') or 0)
                o = ns['orders'].get(oid)
                if o:
                    o['pax_out'] = 1
                    threading.Thread(target=push_feed, daemon=True).start()
                res = {'ok': True, 'oid': oid}
            elif act == 'edit':
                oid = int(d.get('oid') or 0)
                o = ns['orders'].get(oid)
                if o and o.get('st') in ('search', 'open', 'new'):
                    if d.get('fr'): o['fr'] = str(d['fr'])
                    if d.get('to'): o['to'] = str(d['to'])
                    if d.get('p'):
                        pr_v = int(float(d['p']))
                        o['p'] = o['pkm'] = pr_v
                        base_n = str(o.get('tn', 'Эконом')).split('(')[0].strip()
                        o['tn'] = f"{base_n} ({pr_v} ₽)"
                    if d.get('km') is not None: o['km'] = float(d['km'] or 0)
                    if d.get('min') is not None: o['min'] = float(d['min'] or 0)
                    for k in ('lat1', 'lon1', 'lat2', 'lon2'):
                        if d.get(k) is not None: o[k] = d[k]
                    threading.Thread(target=push_feed, daemon=True).start()
                res = {'ok': True, 'oid': oid}
            elif act in ('', 'new', 'cab') and d.get('fr') and d.get('to'):
                oid = int(d.get('oid') or d.get('id') or (ns['next_oid']() if 'next_oid' in ns else int(time.time()) % 9000 + 1000))
                if oid not in ns['orders']:
                    tc = str(d.get('tc') or d.get('tar') or 'econom')
                    pr_v = int(re.sub(r'\D', '', str(d.get('p') or d.get('fare') or d.get('pr') or d.get('tn') or '150')) or 150)
                    base_n = {'comfort': 'Комфорт', 'comfort_plus': 'Комфорт+', 'courier': 'Доставка', 'delivery': 'Доставка'}.get(tc, 'Эконом')
                    ns['orders'][oid] = {'oid': oid, 'pid': ns.get('ADMIN_ID', 0), 'p_plat': 'web', 'p_phone': str(d.get('ph') or ''), 'pn': f"Сайт ({d.get('ph') or 'клиент'})", 'pm': None, 'fr': str(d['fr']), 'to': str(d['to']), 'tn': f"{base_n} ({pr_v} ₽)", 'tc': tc, 'p': pr_v, 'pkm': pr_v, 'km': float(d.get('km') or 0), 'min': float(d.get('min') or 0), 'lat1': d.get('lat1'), 'lon1': d.get('lon1'), 'lat2': d.get('lat2'), 'lon2': d.get('lon2'), 'st': 'search', 'did': None, 'msgs': [], 'max_msgs': []}
                    if 'save_pax_hist' in ns:
                        threading.Thread(target=ns['save_pax_hist'], args=(ns['orders'][oid],), daemon=True).start()
                    if 'pub_order' in ns:
                        threading.Thread(target=ns['pub_order'], args=(oid,), daemon=True).start()
                    threading.Thread(target=push_feed, daemon=True).start()
                res = {'ok': True, 'oid': oid}
            else:
                if 'on_web_channel' in ns:
                    import types as _tp
                    ns['on_web_channel'](_tp.SimpleNamespace(text=json.dumps(d, ensure_ascii=False), message_id=0, chat=_tp.SimpleNamespace(id=ns.get('SYNC_CH', 0))))
                res = {'ok': True}
            self._cors(200); self.wfile.write(json.dumps(res, ensure_ascii=False).encode('utf-8'))

    def _srv():
        ThreadingHTTPServer.allow_reuse_address = True
        ThreadingHTTPServer(('0.0.0.0', 8081), Handler).serve_forever()

    def _feed_loop():
        import os, subprocess
        ls = ''
        while True:
            try:
                if os.system("true >/dev/null 2>&1") != 0:
                    import socket
                    tok = open(os.path.expanduser("~/.cf_tok")).read().strip()
                    p_ok = False
                    try:
                        with socket.create_connection(("127.0.0.1", 10809), timeout=0.2): p_ok = True
                    except Exception: pass
                    env = dict(os.environ)
                    if p_ok:
                        env["HTTP_PROXY"] = env["HTTPS_PROXY"] = "http://127.0.0.1:10809"
                    else:
                        env.pop("HTTP_PROXY", None); env.pop("HTTPS_PROXY", None)
                    subprocess.Popen(["cloudflared", "tunnel", "--protocol", "http2", "run", "--token", tok], env=env, stdout=open(os.path.expanduser("~/cf.log"), "a"), stderr=subprocess.STDOUT, start_new_session=True)
            except Exception: pass
            try:
                _bf = build_feed(ns['orders'])
                sg = json.dumps([_bf['open'], _bf['active']], ensure_ascii=False)
                if sg != ls: ls = sg; push_feed()
            except Exception: pass
            time.sleep(3)

    threading.Thread(target=_srv, daemon=True).start()
    threading.Thread(target=_feed_loop, daemon=True).start()
    return handle_drv, push_feed
