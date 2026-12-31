import drv_support
from admin_ext import check_driver_shift_allowed, mark_driver_online
import math
def _hav_m(la1, lo1, la2, lo2):
    if not (la1 and lo1 and la2 and lo2): return 0.0
    R = 6371000.0
    dl = math.radians(float(la2) - float(la1))
    dn = math.radians(float(lo2) - float(lo1))
    a = math.sin(dl/2)**2 + math.cos(math.radians(float(la1)))*math.cos(math.radians(float(la2)))*math.sin(dn/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))

import datetime, json, os, re, sqlite3, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def _norm_ph(p):
    d = re.sub(r'\D', '', str(p or ''))
    return ('7' + d[1:]) if len(d) == 11 and d[0] in ('7', '8') else (('7' + d) if len(d) == 10 and d[0] == '9' else d)

_GF = '/opt/taxi/drv_gps.json'
_LIVE_GPS = json.load(open(_GF)) if os.path.exists(_GF) else {}

def _handle_traccar(handler, body_bytes=b''):
    try:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(handler.path).query)
        did = (q.get('id') or q.get('deviceid') or [''])[0].strip()
        lat_s = (q.get('lat') or [''])[0].strip()
        lon_s = (q.get('lon') or [''])[0].strip()
        if (not did or not lat_s) and body_bytes:
            qb = urllib.parse.parse_qs(body_bytes.decode('utf-8', 'ignore'))
            did = did or (qb.get('id') or qb.get('deviceid') or [''])[0].strip()
            lat_s = lat_s or (qb.get('lat') or [''])[0].strip()
            lon_s = lon_s or (qb.get('lon') or [''])[0].strip()
        if did and lat_s and lon_s:
            if did == 'D69076846': did = 'D81994820'
            la, lo = float(lat_s), float(lon_s)
            if abs(la) > 1 and abs(lo) > 1:
                _LIVE_GPS[did] = [la, lo, time.time()]
                json.dump(_LIVE_GPS, open(_GF, 'w'))
    except Exception: pass
    handler.send_response(200)
    handler.end_headers()
    handler.wfile.write(b'OK')


def build_feed(orders):
    _sk_map = {}
    try:
        for _p10, _oid in sqlite3.connect('/opt/taxi/web/taxi.db').execute('SELECT ph10, oid FROM skipped_orders'): _sk_map.setdefault(int(_oid), []).append(_p10)
    except Exception: pass
    op, ac = [], []
    for oid, o in list(orders.items()):
        st = {'acc': 'taken', 'arr': 'arrived', 'open': 'search'}.get(o.get('st', 'search'), o.get('st', 'search'))
        m = re.search(r'\(?(\d+)\s*₽', str(o.get('tn', '')))
        p = int(m.group(1)) if m else int(o.get('p', 0) or o.get('pkm', 0) or 0)
        item = {
            'oid': oid, 'id': oid, 'st': st,
            'fr': o.get('fr', ''), 'to': o.get('to', ''),
            'tn': o.get('tn', ''), 'tc': o.get('tc', 'econom'),
            'km': o.get('km', 0), 'min': o.get('min', 0), 'p': p,
            'lat1': o.get('lat1'), 'lon1': o.get('lon1'),
            'lat2': o.get('lat2'), 'lon2': o.get('lon2'),
            'did': o.get('did'), 'plat': o.get('p_plat', 'web')
        }
        if st in ('search', 'open', 'new'):
            if int(oid) in _sk_map: item['skip_phones'] = _sk_map[int(oid)]
            op.append(item)
        elif st in ('taken', 'arrived', 'riding'):
            item['ph'] = o.get('ph', '') or o.get('p_phone', '')
            if o.get('pax_out'):
                item['pax_out'] = 1
            for k in ('dn', 'dp', 'car', 'wait_t0', 'stop_wait_t0', 'stop_wait_s'):
                if o.get(k) is not None:
                    item[k] = o[k]
            _sw_s = int(o.get('stop_wait_s', 0)) + (max(0, int(time.time()) - int(o['stop_wait_t0'])) if o.get('stop_wait_t0') else 0)
            if _sw_s > 0:
                _rt = 7 if o.get('tc') == 'comfort_plus' else (6 if o.get('tc') in ('comfort', 'delivery', 'courier') else 5)
                item['p'] = int(item.get('p', 0)) + int(_sw_s * _rt // 60)
            ac.append(item)
    now_t = time.time()
    for _it in ac:
        _g = _LIVE_GPS.get(str(_it.get('did', '')))
        if _g and (now_t - _g[2] < 600):
            _it['d_lat'], _it['d_lon'] = _g[0], _g[1]
    _on_s = {r[0] for r in sqlite3.connect('/opt/taxi/web/taxi.db').execute('SELECT code FROM drivers WHERE on_line=1')}
    _cars = [{'did': k, 'lat': v[0], 'lon': v[1]} for k, v in _LIVE_GPS.items() if k in _on_s and now_t - v[2] < 86400]
    return {'ts': int(now_t), 'open': op, 'active': ac, 'cnt': len(_cars), 'cars': _cars}

def setup_driver_ext(ns):
    def push_feed():
        pass

    def get_roster():
        c = ns['dbc']()
        out, seen = [], set()
        rows = c.execute("SELECT code, name, phone, classes, approved, on_line FROM drivers WHERE approved IN (1, '1', 'да') ORDER BY on_line DESC").fetchall()
        for r in rows:
            ph10 = _norm_ph(r[2])[-10:]
            key = ph10 or str(r[0])
            if key in seen:
                continue
            seen.add(key)
            car = c.execute("SELECT brand, plate, color FROM cars WHERE d_code=? AND active=1", (r[0],)).fetchone()
            ym = datetime.datetime.now().strftime('%Y-%m')
            dn = c.execute(
                "SELECT fare, COALESCE(km,0), ts, fr, to_addr FROM trip_history WHERE d_code=? AND st='done' AND CAST(ts AS TEXT) LIKE ? ORDER BY ts DESC, rowid DESC",
                (r[0], ym + '%')
            ).fetchall()
            hist = [[str(x[2])[:16], x[3], x[4], int(x[0] or 0), round(float(x[1] or 0), 1)] for x in dn[:20]]
            out.append({
                'ok': True, 'code': r[0],
                'name': str(r[1] or '').split()[0],
                'phone': r[2], 'ph': r[2],
                'on_line': int(r[5] or 0),
                'car': f"{car[2]} {car[0]} ({car[1]})" if car else 'Авто не привязано',
                'm': ym, 'd': len(dn),
                'km': round(sum(float(x[1] or 0) for x in dn), 1),
                's': int(sum(float(x[0] or 0) for x in dn)),
                't': hist
            })
        c.close()
        return {'drivers': out}

    def handle_drv(d):
        _ds = drv_support.handle_api(ns.get('bot'), d)
        if _ds is not None: return _ds
        _did_g = str(d.get('did', d.get('code', '')))
        if _did_g and d.get('lat') and d.get('lon'):
            try:
                _la, _lo = float(d['lat']), float(d['lon'])
                if _la > 1 and _lo > 1:
                    _LIVE_GPS[_did_g] = (_la, _lo, time.time())
            except Exception:
                pass
        if str(d.get('act', '')) == 'drv_line' and not d.get('on') and _did_g in _LIVE_GPS:
            _LIVE_GPS.pop(_did_g, None)
        if str(d.get('act', '')) == 'drv_gps':
            _ph_in = re.sub(r"\D", "", str(d.get("ph") or d.get("phone") or ""))
            if not d.get("did") and _ph_in:
                try:
                    _c2 = sqlite3.connect("/opt/taxi/web/taxi.db")
                    for _rc, _rp in _c2.execute("SELECT code, phone FROM drivers").fetchall():
                        if re.sub(r"\D", "", str(_rp or ""))[-10:] == _ph_in[-10:]:
                            d["did"] = _rc; break
                    _c2.close()
                except Exception: pass
            _did = str(d.get('did') or d.get('code') or '').strip()
            if not _did and d.get('ph'):
                _p10 = "".join(ch for ch in str(d.get('ph')) if ch.isdigit())[-10:]
                _c = ns['dbc']()
                _r = _c.execute("SELECT code FROM drivers WHERE phone LIKE ? LIMIT 1", (f"%{_p10}",)).fetchone()
                _c.close()
                if _r: _did = _r[0]
            try:
                _la, _lo = float(d.get('lat') or 0), float(d.get('lon') or 0)
                if _did and _la and _lo:
                    _LIVE_GPS[_did] = [_la, _lo, time.time()]
                    open(_GF, 'w').write(json.dumps(_LIVE_GPS))
            except Exception:
                pass
            return {'ok': True}
        act, c = str(d.get('act', '')), ns['dbc']()
        if act == 'stop_wait':
            oid = int(d.get('oid') or 0)
            o = ns['orders'].get(oid)
            if o and o.get('st') == 'riding':
                now_s = int(time.time())
                if o.get('stop_wait_t0'):
                    o['stop_wait_s'] = int(o.get('stop_wait_s', 0)) + max(0, now_s - int(o['stop_wait_t0']))
                    o.pop('stop_wait_t0', None)
                    if 'notify_passenger' in ns:
                        ns['notify_passenger'](o, "▶️ Ожидание на заезде завершено, поездка продолжается.", order_id=oid)
                else:
                    o['stop_wait_t0'] = now_s
                    rt = 7 if o.get('tc') == 'comfort_plus' else (6 if o.get('tc') in ('comfort', 'delivery', 'courier') else 5)
                    if 'notify_passenger' in ns:
                        ns['notify_passenger'](o, f"⏸ Включено ожидание на заезде ({rt} ₽/мин).", order_id=oid)
            c.close(); return {'ok': True}
        if act == 'wait_start':
            oid = int(d.get('oid') or 0)
            o = ns['orders'].get(oid)
            if o and o.get('st') == 'arrived' and not o.get('wait_t0'):
                o['wait_t0'] = int(time.time())
            c.close()
            return {'ok': True}
        if act == 'drv_skip':
            oid, did = int(d.get('oid') or 0), str(d.get('did', ''))
            row = c.execute('SELECT phone FROM drivers WHERE code=?', (did,)).fetchone()
            ph10 = _norm_ph(row[0] if row else d.get('ph', ''))[-10:]
            if oid and len(ph10) == 10:
                c.execute('INSERT OR IGNORE INTO skipped_orders VALUES (?, ?)', (ph10, oid))
                c.commit()
            c.close(); return {'ok': True}
        if act == 'drv_claim':
            c.close(); return {'ok': True}
        if act in ('drv_line', 'drv_gps', 'drv_feed', 'drv_login', 'drv_claim'):
            sid = str(d.get('sid') or '')
            _did = str(d.get('did') or d.get('code') or '')
            if not _did and d.get('ph'):
                _p10 = "".join(ch for ch in str(d.get('ph')) if ch.isdigit())[-10:]
                _r = c.execute("SELECT code FROM drivers WHERE phone LIKE ? LIMIT 1", (f"%{_p10}",)).fetchone()
                if _r: _did = _r[0]
            if sid and _did:
                c.execute("CREATE TABLE IF NOT EXISTS drv_sessions (code TEXT PRIMARY KEY, sid TEXT)")
                if act in ('drv_login', 'drv_claim') or (act == 'drv_line' and int(d.get('on') or 0) == 1):
                    c.execute("INSERT OR REPLACE INTO drv_sessions (code, sid) VALUES (?, ?)", (_did, sid))
                elif act in ('drv_gps', 'drv_feed'):
                    r_s = c.execute("SELECT sid FROM drv_sessions WHERE code=?", (_did,)).fetchone()
                    if r_s and r_s[0] and r_s[0] != sid:
                        c.close(); return {'ok': False, 'kicked': True}
        if act == 'drv_login':
            ph = _norm_ph(d.get('ph', ''))
            hit = next((x for x in get_roster()['drivers'] if _norm_ph(x['phone']) == ph), None)
            c.close()
            if not hit and len(ph) >= 10:
                try:
                    import events_ext
                    events_ext.log_event("web", ph, "+" + ph, "Попытка входа водителя (новый номер)", "+" + ph)
                    if ns.get("bot"): ns["bot"].send_message(1304496435, "🆕 Попытка входа в кабинет водителя с нового номера: +" + ph)
                except Exception: pass
            return hit if hit else {'ok': False, 'err': 'Водитель не найден. Подайте заявку ниже'}
        elif act == 'drv_reg':
            c.close()
            r_name = str(d.get("name") or "").strip()
            r_ph = _norm_ph(d.get("ph") or "")
            r_car = str(d.get("car") or "").strip()
            r_plate = str(d.get("plate") or "").strip().upper()
            if not r_name or len(r_ph) < 10 or not r_car:
                return {"ok": False, "err": "Заполните имя, телефон и авто"}
            try:
                import json, os
                from telebot import types
                rid = str(int(time.time()))
                pf = "/opt/taxi/drv_apps.json"
                apps = json.load(open(pf)) if os.path.exists(pf) else {}
                apps[rid] = {"name": r_name, "ph": r_ph, "car": r_car, "plate": r_plate}
                json.dump(apps, open(pf, "w"), ensure_ascii=False)
                if ns.get("bot"):
                    ik = types.InlineKeyboardMarkup()
                    ik.add(types.InlineKeyboardButton("✅ Одобрить и подключить", callback_data="app_drv_" + rid))
                    txt = "🚖 Новая заявка на регистрацию водителя!\n\nИмя: " + r_name + "\nТелефон: +" + r_ph + "\nАвто: " + r_car + " (" + (r_plate or "без номера") + ")"
                    ns["bot"].send_message(1304496435, txt, reply_markup=ik)
            except Exception: pass
            return {"ok": True}
        elif act == 'drv_line':
            did = str(d.get('did', ''))
            on = 1 if d.get('on') else 0
            row = c.execute("SELECT phone FROM drivers WHERE code=?", (did,)).fetchone()
            if row and row[0]:
                ph10 = _norm_ph(row[0])[-10:]
                for r in c.execute("SELECT code, phone FROM drivers").fetchall():
                    if _norm_ph(r[1])[-10:] == ph10:
                        c.execute("UPDATE drivers SET on_line=? WHERE code=?", (on if r[0] == did else 0, r[0]))
            else:
                c.execute("UPDATE drivers SET on_line=? WHERE code=?", (on, did))
            c.commit()
            c.close()
            return {'ok': True}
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
                    try:
                        ns['bot'].delete_message(mid[0], mid[1])
                    except Exception:
                        pass
                o['msgs'] = []
                for mo in o.get('max_msgs', []):
                    if 'sync_max_edit' in ns:
                        ns['sync_max_edit'](mo, None)
                o['max_msgs'] = []
                if 'notify_passenger' in ns:
                    ns['notify_passenger'](o, f"🚕 **Машина назначена! (#{oid})**\n🚘 **{cs}**\n👤 Водитель: {dname}\n📍 Едет на: `{o.get('fr','')}`", order_id=oid)
                c.close()
                return {'ok': True}
            c.close()
            return {'ok': False}
        elif act == 'drv_st':
            oid, st, did = int(d.get('oid') or 0), str(d.get('st', '')), str(d.get('did', ''))
            o = ns['orders'].get(oid)
            if o and str(o.get('did')) == did:
                if st == 'arrived':
                    d_m = _hav_m(d.get('lat'), d.get('lon'), o.get('lat1'), o.get('lon1'))
                    if d.get('lat') and o.get('lat1') and d_m > 200:
                        o['wait_t0'] = 0
                    else:
                        o['wait_t0'] = o.get('wait_t0') or int(time.time())
                elif st == 'riding' and o.get('wait_t0'):
                    elap = max(0, int(time.time()) - int(o['wait_t0']))
                    free_s = 180 if o.get('tc') in ('comfort', 'comfort_plus') else 120
                    rate = 7 if o.get('tc') == 'comfort_plus' else (6 if o.get('tc') in ('comfort', 'delivery', 'courier') else 5)
                    if elap > free_s:
                        wf = int((elap - free_s) * rate // 60)
                        o['p'] = int(o.get('p', 0)) + wf
                        o['pkm'] = o['p']
                        bn = str(o.get('tn', 'Эконом')).split('(')[0].strip()
                        o['tn'] = f"{bn} ({o['p']} ₽)"
                    o.pop('wait_t0', None)
                o['st'] = st
                if st == 'done':
                    sw_tot = int(o.get('stop_wait_s', 0)) + (max(0, int(time.time()) - int(o['stop_wait_t0'])) if o.get('stop_wait_t0') else 0)
                    if sw_tot > 0:
                        rate = 7 if o.get('tc') == 'comfort_plus' else (6 if o.get('tc') in ('comfort', 'delivery', 'courier') else 5)
                        swf = int(sw_tot * rate // 60)
                        if swf > 0:
                            o['p'] = int(o.get('p', 0)) + swf
                            o['pkm'] = o['p']
                            bn = str(o.get('tn', 'Эконом')).split('(')[0].strip()
                            o['tn'] = f"{bn} ({o['p']} ₽)"
                            msg_t = f"🏁 Поездка завершена! Итого с учётом ожидания на заезде: {o['p']} ₽"
                msg_t = {'arrived': '📍 Водитель на месте!', 'riding': '🚀 Поехали!', 'done': '🏁 Поездка завершена!', 'canc': '❌ Заказ отменён', 'noshow': '❌ Заказ отменён (клиент не вышел)'}.get(st, st)
                if 'notify_passenger' in ns:
                    ns['notify_passenger'](o, msg_t, order_id=oid)
                if st in ('done', 'canc', 'noshow'):
                    fin_st = 'canc' if st == 'noshow' else st
                    if 'log_driver_trip' in ns:
                        try:
                            ns['log_driver_trip'](o, did, 'web', fin_st)
                        except Exception:
                            pass
                    if 'save_pax_hist' in ns:
                        try:
                            ns['save_pax_hist'](o)
                            ns['save_pax_hist'](o, fin_st)
                        except Exception:
                            pass
                    ns['orders'].pop(oid, None)
                c.close()
                return {'ok': True}
            c.close()
            return {'ok': False}
        c.close()
        return {'ok': True}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass
        def _cors(self, code=200):
            self.send_response(code)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
        def do_OPTIONS(self):
            self._cors(200)
        def do_GET(self):
            if self.path.startswith('/traccar'): return _handle_traccar(self)
            p = self.path.split('?')[0]
            if p == '/roster':
                self._cors(200)
                self.wfile.write(json.dumps(get_roster(), ensure_ascii=False).encode('utf-8'))
            else:
                self._cors(200)
                self.wfile.write(json.dumps(build_feed(ns['orders']), ensure_ascii=False).encode('utf-8'))
        def do_POST(self):
            if self.path.startswith('/traccar'):
                ln = int(self.headers.get('Content-Length', 0) or 0)
                return _handle_traccar(self, self.rfile.read(ln) if ln > 0 else b'')
            ln = int(self.headers.get('Content-Length', 0))
            d = json.loads(self.rfile.read(ln).decode('utf-8') or '{}')
            act = str(d.get('act', ''))
            if act.startswith('drv_'):
                res = handle_drv(d)
            elif act == 'out':
                oid = int(d.get('oid') or 0)
                o = ns['orders'].get(oid)
                if o:
                    o['pax_out'] = 1
                res = {'ok': True, 'oid': oid}
            elif act == 'canc':
                _co = ns['orders'].get(int(d.get('oid') or 0))
                if _co and _co.get('st') in ('riding', 'done', 'canc'): return {'ok': False, 'err': 'Поездка уже началась'}
                oid = int(d.get('oid') or 0)
                o = ns['orders'].pop(oid, None)
                if o:
                    for mid in o.get('msgs', []):
                        try:
                            ns['bot'].edit_message_text(f"🚫 **ЗАКАЗ #{oid} ОТМЕНЁН ПАССАЖИРОМ**", chat_id=mid[0], message_id=mid[1], parse_mode='Markdown')
                        except Exception:
                            pass
                    for mo in o.get('max_msgs', []):
                        if 'sync_max_edit' in ns:
                            ns['sync_max_edit'](mo, f"🚫 ЗАКАЗ #{oid} ОТМЕНЁН ПАССАЖИРОМ")
                    if 'save_pax_hist' in ns:
                        try:
                            ns['save_pax_hist'](o, 'canc')
                        except Exception:
                            pass
                res = {'ok': True}
            elif act == 'chat_send':
                import chat_ext as _ce
                msgs = _ce.add_chat_msg(d.get('oid'), d.get('sender') or 'pax', d.get('text'))
                res = {'ok': True, 'msgs': msgs}
            elif act == 'chat_get':
                import chat_ext as _ce
                res = {'ok': True, 'msgs': _ce.get_chat_msgs(d.get('oid'))}
            elif act == 'route':
                pts_in = d.get('pts') or []
                q_list, pts_ll = [], []
                for p in pts_in:
                    if not isinstance(p, dict): continue
                    la, lo = float(p.get('lat') or 0), float(p.get('lon') or 0)
                    tx = str(p.get('txt') or '').strip()
                    if la > 1 and lo > 1: pts_ll.append([la, lo])
                    if tx:
                        q_list.append(tx if ('полевск' in tx.lower() or any(w in tx.lower() for w in ('екб','екатеринбург','сысерт','ревд','арамил','кольцов'))) else 'Полевской, ' + tx)
                    elif la > 1 and lo > 1:
                        q_list.append(f"{la},{lo}")
                km, mn, dl = 0.0, 0.0, 0
                fares = None
                d_str = sum(_hav_m(pts_ll[k][0], pts_ll[k][1], pts_ll[k+1][0], pts_ll[k+1][1]) for k in range(len(pts_ll)-1)) / 1000.0 if len(pts_ll) >= 2 else 0.0
                if len(q_list) >= 2 and 'calc_route_info' in ns:
                    try:
                        ri = ns['calc_route_info'](q_list)
                        if ri and len(ri) >= 2:
                            km, mn = round(float(ri[0]), 1), max(1, round(float(ri[1])))
                            dl = int(ri[2]) if len(ri) >= 3 else 0
                    except Exception: pass
                if d_str > 0 and (km <= 0 or km > max(15.0, d_str * 2.5)):
                    km = max(0.5, round(d_str * 1.25, 1))
                    mn = max(2, round(km * 2))
                if km > 0 and 'calc_fare_new' in ns:
                    try:
                        fr0 = str((pts_in[0] or {}).get('txt') or 'Полевской')
                        st_c = max(0, len(q_list) - 2)
                        fares = {
                            '1': int(ns['calc_fare_new']('econom', km, mn, dl, st_c, fr0, pts_ll or None)),
                            '2': int(ns['calc_fare_new']('comfort', km, mn, dl, st_c, fr0, pts_ll or None)),
                            '3': int(ns['calc_fare_new']('comfort+', km, mn, dl, st_c, fr0, pts_ll or None)),
                            '4': int(ns['calc_fare_new']('courier', km, mn, dl, st_c, fr0, pts_ll or None)),
                        }
                    except Exception: pass
                res = {'ok': True, 'km': km, 'min': mn, 'fares': fares}
            elif act == 'cab':
                cb = ns['get_web_cabinet_data'](d.get('ph', '')) if 'get_web_cabinet_data' in ns else None
                res = {'ok': True, 'cab': cb}
            elif act in ('', 'new') and d.get('fr') and d.get('to'):
                ph_n = _norm_ph(d.get('ph', ''))
                has_tok = bool(sqlite3.connect('/opt/taxi/web/taxi.db').execute('SELECT 1 FROM auth_tokens WHERE phone=?', (ph_n,)).fetchone()) if len(ph_n) == 11 else False
                if len(ph_n) < 11 or ph_n == '70000000000' or not has_tok:
                    self._cors(200); self.wfile.write(json.dumps({'ok': False, 'err': 'Сначала войдите по номеру телефона'}, ensure_ascii=False).encode('utf-8')); return
                oid = int(d.get('oid') or d.get('id') or (ns['next_oid']() if 'next_oid' in ns else int(time.time()) % 9000 + 1000))
                if oid not in ns['orders']:
                    tc = str(d.get('tc') or d.get('tar') or 'econom')
                    pr_v = int(re.sub(r'\D', '', str(d.get('p') or d.get('fare') or d.get('pr') or '150')) or 150)
                    base_n = {'comfort': 'Комфорт', 'comfort_plus': 'Комфорт+', 'courier': 'Доставка', 'delivery': 'Доставка'}.get(tc, 'Эконом')
                    ns['orders'][oid] = {
                        'oid': oid, 'pid': ns.get('ADMIN_ID', 0), 'p_plat': 'web',
                        'p_phone': str(d.get('ph') or ''), 'pn': f"Сайт ({d.get('ph') or 'клиент'})",
                        'pm': None, 'fr': str(d['fr']), 'to': str(d['to']),
                        'tn': f"{base_n} ({pr_v} ₽)", 'tc': tc, 'p': pr_v, 'pkm': pr_v,
                        'km': float(d.get('km') or 0), 'min': float(d.get('min') or 0),
                        'lat1': d.get('lat1'), 'lon1': d.get('lon1'),
                        'lat2': d.get('lat2'), 'lon2': d.get('lon2'),
                        'st': 'search', 'did': None, 'msgs': [], 'max_msgs': []
                    }
                    if 'save_pax_hist' in ns:
                        threading.Thread(target=ns['save_pax_hist'], args=(ns['orders'][oid],), daemon=True).start()
                    if 'pub_order' in ns:
                        threading.Thread(target=ns['pub_order'], args=(oid,), daemon=True).start()
                res = {'ok': True, 'oid': oid}
            else:
                res = {'ok': True}
            self._cors(200)
            self.wfile.write(json.dumps(res, ensure_ascii=False).encode('utf-8'))

    def _srv():
        ThreadingHTTPServer.allow_reuse_address = True
        ThreadingHTTPServer(('0.0.0.0', 8081), Handler).serve_forever()

    threading.Thread(target=_srv, daemon=True).start()
    return handle_drv, push_feed
