import trips_ext
import events_ext
import apk_links
import stats_ext
import drv_support
import support_ext
import ssl
import time
# --- PID LOCK & WAKE LOCK ---
import os as _os, signal as _sig, subprocess as _sp
_pf = '/opt/taxi/taxi_bot.pid'
if _os.path.exists(_pf):
    try:
        _op = int(open(_pf).read().strip())
        if _op != _os.getpid(): _os.kill(_op, _sig.SIGKILL)
    except Exception: pass
open(_pf, 'w').write(str(_os.getpid()))
try: _sp.Popen(['termux-wake-lock'], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
except Exception: pass
# --- END LOCK ---
import re, datetime, urllib.request, urllib.parse, math, glob, zipfile, sqlite3, telebot, json, threading
import xml.etree.ElementTree as ET
from telebot import types
from max_bridge import sync_max_drv_req, sync_max_finish, start_max_loop, sync_max_edit, sync_max_send, sync_max_pub, get_global_active, clean_ph

BOT_TOKEN = '8315456322:AAFKe6upsMY533X3cVAzGQHljhl8pAddfiY'
MAX_TOKEN = 'f9LHodD0cOJbQtPGUxi4cAwwrl5Hf1ALykZUn_CNZ7PhcmTLvKdKukUtJcORQXTeo64IkdDYrKIUVcMFrI13'
ADMIN_ID = 1304496435
WEBAPP_URL = "https://taxi.magasin.su/"
DIR = "/opt/taxi/web"
DB = f"{DIR}/taxi.db"

from telebot import apihelper
# apihelper.proxy = {"https": "http://127.0.0.1:10809"}
bot = telebot.TeleBot(BOT_TOKEN)
drafts, orders = {}, {}
_oid_lock = threading.Lock()
oid_seq = 100

def next_oid():
    global oid_seq
    with _oid_lock:
        oid_seq += 1
        return oid_seq

def dbc():
    return sqlite3.connect(DB)

def init_db():
    c = dbc()
    c.execute('CREATE TABLE IF NOT EXISTS drivers (code TEXT PRIMARY KEY, plat TEXT DEFAULT "tg", uid INT DEFAULT 0, name TEXT, phone TEXT, classes TEXT DEFAULT "econom", approved INT DEFAULT 0, on_line INT DEFAULT 0, debt REAL DEFAULT 0, sub TEXT DEFAULT "")')
    c.execute('CREATE TABLE IF NOT EXISTS cars (code TEXT PRIMARY KEY, d_code TEXT, brand TEXT, plate TEXT, color TEXT, seats INT DEFAULT 4, active INT DEFAULT 1, plat TEXT DEFAULT "tg", uid INT DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS passengers (uid INT, msgr TEXT, name TEXT, phone TEXT, trips INT DEFAULT 0, spent REAL DEFAULT 0, rating REAL DEFAULT 5, votes INT DEFAULT 0, blocked TEXT DEFAULT "нет", reason TEXT DEFAULT "", ref TEXT DEFAULT "", disc INT DEFAULT 0, canc INT DEFAULT 0, PRIMARY KEY (uid, msgr))')
    c.execute('CREATE TABLE IF NOT EXISTS pax_history (oid INT PRIMARY KEY, pid INT, p_plat TEXT, p_phone TEXT, fr TEXT, to_addr TEXT, tn TEXT, st TEXT, ts TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS trip_history (id INTEGER PRIMARY KEY AUTOINCREMENT, oid INT, d_code TEXT, d_plat TEXT, did INT, fr TEXT, to_addr TEXT, fare REAL, st TEXT, ts TEXT, km REAL DEFAULT 0)')
    try: c.execute('ALTER TABLE trip_history ADD COLUMN km REAL DEFAULT 0')
    except Exception: pass
    try: c.execute('ALTER TABLE trip_history ADD COLUMN km REAL DEFAULT 0')
    except Exception: pass
    try: c.execute('ALTER TABLE trip_history ADD COLUMN km REAL DEFAULT 0')
    except Exception: pass
    c.commit(); c.close()

def read_xlsx(path):
    rows = []
    try:
        with zipfile.ZipFile(path, 'r') as z:
            strs = []
            if 'xl/sharedStrings.xml' in z.namelist():
                for si in ET.fromstring(z.read('xl/sharedStrings.xml')):
                    strs.append(''.join(t.text or '' for t in si.iter() if t.tag.endswith('}t')))
            sh = sorted(f for f in z.namelist() if f.startswith('xl/worksheets/sheet'))
            if not sh: return []
            for row in ET.fromstring(z.read(sh.pop(0))).iter():
                if not row.tag.endswith('}row'): continue
                vals = []
                for cell in row:
                    if not cell.tag.endswith('}c'): continue
                    v = next((ch for ch in cell if ch.tag.endswith('}v')), None)
                    if v is None or v.text is None: vals.append('')
                    elif cell.attrib.get('t') == 's':
                        i = int(v.text)
                        vals.append(strs.copy().pop(i) if i < len(strs) else '')
                    else: vals.append(v.text)
                if any(vals): rows.append(vals)
    except Exception as e: print(path, e)
    return rows

def import_xlsx():
    c = dbc(); inf = []
    for fp in glob.glob(f"{DIR}/*.xlsx"):
        rows = read_xlsx(fp)
        if len(rows) < 2: continue
        hm = {n.strip(): i for i, n in enumerate(rows.pop(0))}
        def g(r, col, d=''):
            i = hm.get(col)
            return list(r).pop(i).strip() if (i is not None and i < len(r)) else d
        if 'Код' in hm and 'Классы' in hm:
            n = 0
            for r in rows:
                cd = g(r, 'Код')
                if not cd: continue
                c.execute('INSERT INTO drivers (code,name,phone,classes,approved,on_line,debt,sub) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(code) DO UPDATE SET name=excluded.name,phone=excluded.phone,classes=excluded.classes,approved=excluded.approved,debt=excluded.debt,sub=excluded.sub',
                          (cd, g(r,'Имя','Водитель'), g(r,'Телефон'), g(r,'Классы','econom'), 1 if g(r,'Одобрен').lower()=='да' else 0, 1 if g(r,'На линии').lower()=='да' else 0, float(g(r,'Долг','0') or 0), g(r,'Абонемент до')))
                n += 1
            inf.append(f"Вод:{n}")
        elif 'Код' in hm and 'Код водителя' in hm:
            n = 0
            for r in rows:
                cd, dc = g(r,'Код'), g(r,'Код водителя')
                if not cd or not dc: continue
                ms = 'max' if 'max' in g(r,'Messenger').lower() else 'tg'
                u = int(float(g(r,'ClientID','0') or 0))
                c.execute('INSERT OR REPLACE INTO cars VALUES (?,?,?,?,?,?,?,?,?)', (cd, dc, g(r,'Марка'), g(r,'Госномер'), g(r,'Цвет'), int(float(g(r,'Мест','4') or 4)), 1 if g(r,'Активна').lower()=='да' else 0, ms, u))
                if u > 0: c.execute('UPDATE drivers SET plat=?,uid=? WHERE code=?', (ms, u, dc))
                n += 1
            inf.append(f"Авт:{n}")
        elif 'ClientID' in hm and 'Поездок' in hm:
            n = 0
            for r in rows:
                u = int(float(g(r,'ClientID','0') or 0))
                if u == 0: continue
                ms = 'max' if 'max' in g(r,'Messenger').lower() else 'tg'
                c.execute('INSERT OR REPLACE INTO passengers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)', (u, ms, g(r,'Имя','Клиент'), g(r,'Телефон'), int(float(g(r,'Поездок','0') or 0)), float(g(r,'Потрачено','0') or 0), float(g(r,'Рейтинг','5') or 5), int(float(g(r,'Оценок','0') or 0)), g(r,'Заблокирован','нет'), g(r,'Причина'), g(r,'Реферер'), int(float(g(r,'Скидок осталось','0') or 0)), int(float(g(r,'Отмен','0') or 0))))
                n += 1
            inf.append(f"Пас:{n}")
    c.commit(); c.close()
    return ", ".join(inf) or "нет новых .xlsx"

def get_drv(uid, plat="tg"):
    c = dbc()
    d = c.execute('SELECT code,name,phone,classes,approved,on_line FROM drivers WHERE plat=? AND uid=?', (plat, uid)).fetchone()
    car = c.execute('SELECT brand,color,plate FROM cars WHERE d_code=? ORDER BY active DESC LIMIT 1', (list(d).pop(0),)).fetchone() if d else None
    c.close()
    return d, car

init_db()




import threading as _th, time as _tm, os as _os, sys as _sys
def _auto_restart_watch():
    flg = _os.path.expanduser("~/restart.flag")
    while True:
        _tm.sleep(1.5)
        if _os.path.exists(flg):
            try: _os.remove(flg)
            except Exception: pass
            _os.execv(_sys.executable, [_sys.executable] + _sys.argv)
_th.Thread(target=_auto_restart_watch, daemon=True).start()

if __name__ == "__main__": print("Импорт:", import_xlsx())

def count_active(uid):
    return get_global_active(dbc, orders, uid, "tg")

def save_pax_hist(o, st=None):
    try:
        oid = o.get('oid', 0)
        if not oid: return
        ph = get_pax_phone(o)
        if ph == "не указан": ph = o.get('p_phone', '')
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        c = dbc()
        if st: c.execute('UPDATE pax_history SET st=?, tn=? WHERE oid=?', (st, o.get('tn', ''), oid))
        else: c.execute('INSERT OR REPLACE INTO pax_history (oid, pid, p_plat, p_phone, fr, to_addr, tn, st, ts) VALUES (?,?,?,?,?,?,?,?,?)', (oid, o.get('pid', 0), o.get('p_plat', 'tg'), ph, o.get('fr', ''), o.get('to', ''), o.get('tn', ''), o.get('st', 'search'), ts))
        c.commit(); c.close()
    except Exception as e: print("pax_hist:", e)

def get_pax_cabinet_text(uid, plat="tg"):
    c = dbc()
    pr = c.execute('SELECT phone FROM passengers WHERE uid=? AND msgr=?', (uid, plat)).fetchone()
    ph = pr[0] if pr and pr[0] else ""
    q = 'SELECT oid, fr, to_addr, tn, st, ts FROM pax_history WHERE p_phone=? OR (pid=? AND p_plat=?) ORDER BY oid DESC LIMIT 15' if ph else 'SELECT oid, fr, to_addr, tn, st, ts FROM pax_history WHERE pid=? AND p_plat=? ORDER BY oid DESC LIMIT 15'
    rows = c.execute(q, (ph, uid, plat) if ph else (uid, plat)).fetchall()
    c.close()
    sm = {'done': '✅ Выполнен', 'canc': '❌ Отменён', 'riding': '▶️ В пути', 'acc': '🚕 Назначен', 'search': '🔍 Поиск'}
    out = ["👤 **Кабинет пассажира**", f"📱 Телефон: `{ph or 'не привязан'}`", f"🧾 Поездок: **{len(rows)}**", ""]
    for r in rows: out.append(f"• **#{r[0]}** ({r[5][5:]}) — {sm.get(r[4], r[4])}\n  `{r[1]}` ➡️ `{r[2]}` ({r[3]})")
    if not rows: out.append("Поездок пока нет.")
    return "\n".join(out)

def get_web_cabinet_data(ph):
    cph = re.sub(r'\D', '', str(ph or ''))[-10:]
    res = {"d": None, "p": []}
    if len(cph) < 7: return res
    c = dbc()
    ym = datetime.datetime.now().strftime("%Y-%m")
    for d in c.execute('SELECT code, name, phone, uid, plat FROM drivers WHERE approved=1').fetchall():
        if cph in re.sub(r'\D', '', str(d[2] or '')):
            tr = c.execute('SELECT oid, fare, st, COALESCE(km,0) FROM trip_history WHERE (d_code=? OR did=?) AND ts LIKE ? ORDER BY id DESC', (d[0], d[3] or -1, ym + '%')).fetchall()
            dn = [r for r in tr if r[2] == 'done']; cn = [r for r in tr if r[2] == 'canc']
            res["d"] = {"n": str(d[1]).split()[0], "y": ym, "ok": len(dn), "no": len(cn), "s": round(sum(float(r[1] or 0) for r in dn)), "km": round(sum(float(r[3] or 0) for r in dn), 1)}
            break
    for r in c.execute('SELECT oid, fr, to_addr, tn, st, p_phone FROM pax_history ORDER BY oid DESC LIMIT 80').fetchall():
        rph = re.sub(r'\D', '', str(r[5] or ''))[-10:]
        if rph and rph == cph:
            km_v = round(float((orders.get(r[0]) or {}).get("km") or 0), 1)
            m_f = re.search(r"(\d+)\s*₽", str(r[3] or ""))
            f_v = int(m_f.group(1)) if m_f else 0
            res["p"].append([r[0], r[1], r[2], r[3], f_v, km_v, ""])
            if len(res["p"]) >= 25: break
    c.close()
    pass
    return res

def calc_fare_new(tc, km, min_v, delay=0, stops=0, fr_txt='', pts_ll=None):
    from admin_ext import get_surge_mult as _gsm
    pol = 'полевск' in (fr_txt or '').lower()
    tm = (min_v or 0) + (delay or 0)
    ic = 0.0
    if pts_ll and len(pts_ll) >= 2 and km > 4:
        has_n = any(p[0] >= 56.475 for p in pts_ll)
        has_s = any(p[0] <= 56.455 for p in pts_ll)
        out_p = any(p[0] > 56.53 or p[0] < 56.39 or p[1] < 60.12 or p[1] > 60.26 for p in pts_ll)
        out_e = any(p[0] > 56.98 or p[0] < 56.70 or p[1] < 60.35 or p[1] > 60.85 for p in pts_ll)
        if pol:
            if out_p: ic = max(0.0, km - 4.0)
            elif has_n and has_s: ic = 4.0
        elif out_e and km > 12:
            ic = max(0.0, km - 10.0)
    if ic > 0 and tc != 'comfort+':
        rates = {'econom': (120, 23, 5), 'comfort': (150, 28, 6), 'comfort+': (180, 33, 7), 'courier': (150, 28, 6)}
        b0, rkm, rtm = rates.get(tc, (120, 23, 5))
        xcar = b0 + max(0.0, km - 1.0) * rkm + max(0.0, tm - 2.0) * rtm + stops * 25
        return int(round((max(150, round((xcar * 0.90) / 5) * 5)) * _gsm() / 5.0) * 5)
    ckm = max(0.0, km - ic)
    if tc == 'courier': return int(round((round(calc_fare_new('econom', km, min_v, delay, stops, fr_txt, pts_ll) * 1.2 / 5)) * _gsm() / 5.0) * 5) * 5
    if not pol:
        if tc == 'comfort': return int(round((max(145, round((145 + max(0,ckm-1)*15 + ic*38 + max(0,tm-2)*3.5 + stops*18)/5)*5)) * _gsm() / 5.0) * 5)
        if tc == 'comfort+': return int(round((max(195, round((195 + max(0,ckm-1)*18 + ic*44 + max(0,tm-2)*8 + stops*20)/5)*5)) * _gsm() / 5.0) * 5)
        return int(round((max(125, round((125 + max(0,ckm-1)*13.9 + ic*33 + max(0,tm-2.5)*3.6 + stops*15)/5)*5)) * _gsm() / 5.0) * 5)
    if tc == 'comfort': return int(round((max(125, round((125 + max(0,ckm-0.5)*13 + ic*38 + max(0,tm-1.5)*6.4 + stops*15)/5)*5)) * _gsm() / 5.0) * 5)
    if tc == 'comfort+': return int(round((max(195, round((195 + max(0,ckm-1)*18 + ic*44 + max(0,tm-2)*8 + stops*20)/5)*5)) * _gsm() / 5.0) * 5)
    return int(round((max(110, round((110 + max(0,ckm-0.5)*11.5 + ic*33 + max(0,tm-1.5)*5.7 + stops*10)/5)*5)) * _gsm() / 5.0) * 5)

def calc_wait_fee(o):
    ts = o.get('arr_ts')
    if not ts: return 0, 0
    mins = int(max(0, time.time() - ts) // 60)
    free_m, rate = (6, 5.0) if o.get('tc')=='courier' else ((3, 9) if o.get('tc')=='comfort' else (2, 7 if 'полевск' in (o.get('fr') or '').lower() else 7.5))
    paid_m = max(0, min(10 - free_m, mins - free_m))
    return paid_m, paid_m * rate

def start_wait_timer(oid):
    def _run():
        o = orders.get(oid)
        if not o: return
        free_m, rate = (6, 5.0) if o.get('tc')=='courier' else ((3, 9) if o.get('tc')=='comfort' else (2, 7 if 'полевск' in (o.get('fr') or '').lower() else 7.5))
        time.sleep(free_m * 60)
        o = orders.get(oid)
        if not o or o.get('st') != 'acc' or not o.get('arr_ts'): return
        notify_passenger(o, f"⏳ Бесплатное ожидание ({free_m} мин) вышло! Далее платное: **{rate} ₽/мин** (до {10-free_m} мин).")
        if o.get('d_plat') == 'tg' and o.get('did'):
            try: bot.send_message(o['did'], f"⏳ По заказу **#{oid}** началось платное ожидание (**{rate} ₽/мин**).")
            except Exception as _pe: print('pub_tg_err:', _pe)
        time.sleep((10 - free_m) * 60)
        o = orders.get(oid)
        if not o or o.get('st') != 'acc' or not o.get('arr_ts'): return
        _, wf = calc_wait_fee(o)
        if o.get('d_plat') == 'tg' and o.get('did'):
            try: bot.send_message(o['did'], f"⏰ По заказу **#{oid}** истекли 10 минут ожидания (начислено **+{wf} ₽**). Можете отменить заказ или продолжить.")
            except Exception as _pe: print('pub_tg_err:', _pe)
    threading.Thread(target=_run, daemon=True).start()

def parse_fare(tn):
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*₽', str(tn))
    return float(m.group(1).replace(',', '.')) if m else 0.0

def log_driver_trip(o, did, d_plat, st):
    try:
        d, _ = get_drv(did, d_plat)
        d_code = list(d).pop(0) if d else (str(did) if str(did).startswith("D") else "")
        fare = parse_fare(o.get('tn', '')) if st == 'done' else 0.0
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        c = dbc()
        c.execute('INSERT INTO trip_history (oid, d_code, d_plat, did, fr, to_addr, fare, st, ts) VALUES (?,?,?,?,?,?,?,?,?)',
                  (o.get('oid', 0), d_code, d_plat, did, o.get('fr', ''), o.get('to', ''), fare, st, ts))
        c.commit(); c.close()
    except Exception as e: print("log_trip:", e)

def get_driver_cabinet_text(uid, plat="tg"):
    d, _ = get_drv(uid, plat)
    if not d: return "⛔ Профиль водителя не найден."
    d_code = list(d).pop(0)
    ym = datetime.datetime.now().strftime("%Y-%m")
    c = dbc()
    rows = c.execute('SELECT oid, fr, to_addr, fare, st, ts FROM trip_history WHERE (d_code=? OR (did=? AND d_plat=?)) AND ts LIKE ? ORDER BY id DESC',
                     (d_code, uid, plat, ym + '%')).fetchall()
    c.close()
    done_r = [r for r in rows if r[4] == 'done']
    canc_r = [r for r in rows if r[4] == 'canc']
    tot = sum(float(r[3] or 0) for r in done_r)
    lines = [f"📊 **Кабинет водителя ({ym})**", f"✅ Выполнено: **{len(done_r)}** | ❌ Отменено: **{len(canc_r)}**", f"💰 Итого за месяц: **{tot:.0f} ₽**", ""]
    for r in rows[:20]:
        ic = "✅" if r[4] == 'done' else "❌"
        sm = f"{float(r[3]):.0f} ₽" if r[4] == 'done' else "отмена"
        lines.append(f"{ic} #{r[0]} ({r[5][5:]}) — **{sm}**")
    if not rows: lines.append("Заказов в этом месяце пока нет.")
    return "\n".join(lines)

def main_kb(uid=0):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.row(types.KeyboardButton("🔄 Начать работу")); kb.row(types.KeyboardButton("🆘 Поддержка"), types.KeyboardButton("📜 Правила")); kb.row(types.KeyboardButton("📲 Скачать приложение"))
    kb.row(
        types.KeyboardButton("📱 Пассажиру", web_app=types.WebAppInfo(url="https://север-юг.online/")),
        types.KeyboardButton("🚖 Водителю", web_app=types.WebAppInfo(url="https://север-юг.online/driver.html"))
    )
    if int(uid or 0) == int(ADMIN_ID):
        kb.row(types.KeyboardButton("⚙️ Админка"))
    return kb
import geo_ext
geo_ext.init_geo(bot, main_kb)

def menu_msg(uid):
    act = count_active(uid)
    if act >= 2: return "⚠️ У вас активно 2 машины (достигнут лимит). Кнопка нового заказа появится после начала поездки или отмены текущей."
    cnt = online_cars_count() if "online_cars_count" in globals() else 0
    return f"Меню (на линии: {cnt} маш. | заказов: {act} из 2):"

def _drv_rate_line(o, du):
    km = float(o.get('km') or 0)
    mn = o.get('min') or 0
    m_pr = re.search(r'(\d+)\s*₽', str(o.get('tn','')))
    pr = float(m_pr.group(1)) if m_pr else float(o.get('fare') or o.get('price') or 0)
    if not km or not pr: return ''
    pod = 0.0
    gp = globals().get('drv_gps', {}).get(du)
    la1, lo1 = o.get('lat1'), o.get('lon1')
    if gp and la1 and lo1:
        dla = math.radians(float(la1) - float(gp.at(0) if hasattr(gp,'at') else list(gp).pop(0)))
        dlo = math.radians(float(lo1) - float(list(gp).pop()))
        a = math.sin(dla/2)**2 + math.cos(math.radians(float(la1)))*math.cos(math.radians(float(list(gp).pop(0))))*math.sin(dlo/2)**2
        pod = round(6371 * 2 * math.asin(min(1.0, math.sqrt(a))) * 1.3, 1)
    tot = km + pod
    rkm = round(pr / tot, 1) if tot > 0 else 0
    ptx = f' (подача ~{pod} км)' if pod > 0 else ''
    return f'\n📏 {km} км • ⏱ ~{mn} мин • 💰 {int(pr)} ₽ ({rkm} ₽/км{ptx})'

def pub_order(oid):
    o = orders.get(oid)
    if o: o["pub_done"] = True
    return


def online_cars_count():
    c = dbc()
    n = list(c.execute('SELECT COUNT(DISTINCT COALESCE(NULLIF(TRIM(phone), ""), code)) FROM drivers WHERE approved=1 AND on_line=1').fetchone()).pop(0)
    c.close()
    return n

def get_passenger_targets(o):
    targets = set()
    if o.get('pid') and o.get('p_plat') in ('tg', 'max'):
        targets.add((o['p_plat'], o['pid']))
    c = dbc()
    ph = clean_ph(o.get('p_phone', ''))
    if not ph and o.get('pid') and o.get('p_plat') in ('tg', 'max'):
        row = c.execute('SELECT phone FROM passengers WHERE uid=? AND msgr=?', (o['pid'], o['p_plat'])).fetchone()
        ph = clean_ph(list(row).pop(0)) if row else ''
    if ph:
        for r in c.execute('SELECT msgr, uid, phone FROM passengers WHERE phone != ""').fetchall():
            if clean_ph(list(r).pop(2)) == ph:
                targets.add((list(r).pop(0), list(r).pop(1)))
    c.close()
    return targets

import urllib.request


SYNC_CH = -1005956653266
_web_state = {}
_sync_lock = threading.Lock()

import base64 as _b64, threading as _thr, os as _os
_gh_last = ['', 0]
def _gh_put_file(fname, raw_txt):
    def _go():
        try:
            tf = _os.path.expanduser('~/.gh_tok')
            if not _os.path.exists(tf) and _os.path.exists('/opt/taxi/.gh_tok'): tf = '/opt/taxi/.gh_tok'
            if not _os.path.exists(tf): return
            tk = open(tf).read().strip()
            h = {'Authorization': 'token ' + tk, 'User-Agent': 'Bot'}
            dom = 'api' + chr(46) + 'github' + chr(46) + 'com'
            b = _b64.b64encode(raw_txt.encode('utf-8')).decode()
            for rep in ('TaxiNorthSouth',):
                u = 'https://' + dom + '/repos/TaxiNorthSouth/' + rep + '/contents/' + fname
                sha = ''
                try: sha = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=6).read().decode()).get('sha', '')
                except Exception: pass
                pl = {'message': 'cab', 'content': b}
                if sha: pl['sha'] = sha
                urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(pl).encode(), headers=h, method='PUT'), timeout=8)
        except Exception: pass
    _thr.Thread(target=_go, daemon=True).start()
def _gh_sync(raw):
    if raw == _gh_last[0] or time.time() - _gh_last[1] < 5: return
    _gh_last[0], _gh_last[1] = raw, time.time()
    def _run():
        try:
            tf = _os.path.expanduser('~/.gh_tok')
            if not _os.path.exists(tf) and _os.path.exists('/opt/taxi/.gh_tok'): tf = '/opt/taxi/.gh_tok'
            if not _os.path.exists(tf): return
            tk = open(tf).read().strip()
            dom = 'api' + chr(46) + 'github' + chr(46) + 'com'
            h = {'Authorization': 'token ' + tk, 'User-Agent': 'Bot'}
            for rep in ['TaxiNorthSouth', 'go']:
                u = 'https://' + dom + '/repos/TaxiNorthSouth/' + rep + '/contents/state.json'
                sha = ''
                try: sha = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=5).read().decode()).get('sha', '')
                except Exception: pass
                pl = {'message': 'st', 'content': _b64.b64encode(raw.encode()).decode()}
                if sha: pl['sha'] = sha
                urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(pl).encode(), headers=h, method='PUT'), timeout=6)
        except Exception: pass
    _thr.Thread(target=_run, daemon=True).start()

def _ntfy_push(obj):
    def _go():
        try:
            u = 'https://' + 'ntfy' + chr(46) + 'sh/taxi_ns_out_820252'
            dt = json.dumps(obj, ensure_ascii=False).encode('utf-8')
            rq = urllib.request.Request(u, data=dt, headers={'User-Agent': 'Bot'}, method='POST')
            urllib.request.urlopen(rq, timeout=5, context=ssl._create_unverified_context())
        except Exception:
            pass
    _thr.Thread(target=_go, daemon=True).start()

def _handle_site_ev(d):
    if str(d.get("act", "")).startswith("drv_") and "handle_drv_web" in globals():
        handle_drv_web(d)
        return
    act = d.get('act', '')
    oid = int(d.get('oid') or 0)
    if act == 'new' and oid and oid not in orders:
        if 'handle_web_cmd' in globals(): handle_web_cmd(d)
        o = orders.get(oid)
        if o and 'base_price' not in o: o['base_price'] = int(o.get('price', d.get('pkm', 0)))
    elif act == 'canc' and oid in orders:
        o = orders.get(oid)
        if o and o.get('st') in ('search', 'acc', 'arr'):
            o['st'] = 'canc'
            _ntfy_push({'oid': oid, 's': 'canc', 't': 'Заказ отменён пассажиром'})
            push_web(f'o{oid}', {'s': 'canc', 't': 'Заказ отменён пассажиром'})
    elif act == 'reroute' and oid in orders:
        o = orders.get(oid)
        if o:
            o['to'] = d.get('to', o.get('to', ''))
            o['km'] = d.get('km', o.get('km', 0))
            o['min'] = d.get('min', o.get('min', 0))
            np = int(d.get('pkm') or o.get('price', 0))
            o['base_price'] = np; o['price'] = np + int(o.get('wait_fee', 0))
            _ntfy_push({'oid': oid, 's': o.get('st', 'acc'), 'p': o['price'], 't': f'Маршрут обновлён · {o["price"]} ₽'})
            did = o.get('drv')
            if did and 'bot' in globals():
                try: bot.send_message(did, f'📍 Пассажир изменил маршрут по заказу #{oid}:\nКуда: {o["to"]}\nНовая сумма: {o["price"]} ₽')
                except Exception: pass
    elif act == 'chat' and oid in orders:
        o = orders.get(oid)
        txt = str(d.get('txt', '')).strip()
        if o and txt:
            did = o.get('drv')
            if did and 'bot' in globals():
                try:
                    kb = types.InlineKeyboardMarkup()
                    kb.add(types.InlineKeyboardButton('💬 Ответить пассажиру', callback_data=f'wreply_{oid}'))
                    bot.send_message(did, f'💬 Сообщение от пассажира (#{oid}):\n{txt}', reply_markup=kb)
                except Exception: pass
    elif 'handle_web_cmd' in globals():
        handle_web_cmd(d)

def _ntfy_poll():
    import time as _tm
    seen = set()
    while True:
        try:
            u = 'https://' + 'ntfy' + chr(46) + 'sh/taxi_ns_in_820252/json?poll=1&since=45s'
            rq = urllib.request.Request(u, headers={'User-Agent': 'Bot'})
            op = urllib.request.build_opener(urllib.request.ProxyHandler({'https': 'http://127.0.0.1:10809', 'http': 'http://127.0.0.1:10809'}), urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
            raw = op.open(rq, timeout=8).read().decode('utf-8', 'ignore')
            for ln in raw.splitlines():
                if not ln.strip(): continue
                ev = json.loads(ln)
                mid = ev.get('id', '')
                if not mid or mid in seen: continue
                seen.add(mid)
                if len(seen) > 300: seen.clear()
                msg = ev.get('message', '')
                if msg.startswith('{'): _handle_site_ev(json.loads(msg))
        except Exception:
            pass
        _tm.sleep(2.5)
_thr.Thread(target=_ntfy_poll, daemon=True).start()
def _fleet_loop():
    import time as _tm
    _tm.sleep(3)
    while True:
        try:
            onl = globals().get('online', set())
            gps = globals().get('drv_gps', {})
            cars = list({'lat': float(list(gps.get(u)).pop(0)), 'lon': float(list(gps.get(u)).pop())} for u in onl if gps.get(u))
            cnt = online_cars_count() if 'online_cars_count' in globals() else len(onl)
            _web_state['fleet'] = {'cnt': cnt, 'cars': cars}
            if '_ntfy_push' in globals(): _ntfy_push({'fleet': _web_state['fleet']})
            _gh_put_file('state.json', json.dumps(_web_state, ensure_ascii=False, separators=(',', ':')))
            c = dbc()
            phs = set()
            for r in c.execute('SELECT phone FROM drivers WHERE approved=1').fetchall():
                d10 = re.sub(r'\D', '', str(list(r).pop(0) or ''))[-10:]
                if len(d10) == 10: phs.add(d10)
            for r in c.execute('SELECT p_phone FROM pax_history ORDER BY oid DESC LIMIT 40').fetchall():
                d10 = re.sub(r'\D', '', str(list(r).pop(0) or ''))[-10:]
                if len(d10) == 10: phs.add(d10)
            c.close()
            all_c = {p: get_web_cabinet_data(p) for p in list(phs)[:60]}
            _gh_put_file('cabs.json', json.dumps(all_c, ensure_ascii=False, separators=(',', ':')))
        except Exception:
            pass
        _tm.sleep(60)
_thr.Thread(target=_fleet_loop, daemon=True).start()

def _notify_messenger_pax(oid, text_msg):
    try:
        o = orders.get(int(oid)) or orders.get(str(oid))
        if not o: return
        src = str(o.get('src') or o.get('p_plat') or '').lower()
        cid = o.get('cid') or o.get('pid')
        if not cid or not text_msg: return
        if src == 'tg':
            _ckb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💬 Написать водителю", callback_data=f"pchat_{oid}")) if o.get('st') in ('acc', 'taken', 'arr', 'riding') else None
            bot.send_message(int(cid), f"🚘 Заказ #{oid}: {text_msg}", reply_markup=_ckb)
        elif src == 'max': import max_bridge as _mb; import asyncio; _kb = _mb.pax_active_kb(oid, o.get("st", "search")) if o.get("st") in ("search", "acc", "taken", "arr", "arrived", "riding") else None; asyncio.run_coroutine_threadsafe(_mb.MAX_BOT.send_message(user_id=int(cid), text=f"🚘 Заказ #{oid}: {text_msg}", keyboard=_kb), _mb.MAX_LOOP)
    except Exception: pass

def push_web(topic, data):
    with _sync_lock:
        if topic.startswith("taxi_ns_out_"):
            topic = "o" + topic.split("_").pop()
        if topic.startswith("cab_"):
            for k in [x for x in _web_state if x.startswith("cab_")]:
                _web_state.pop(k, None)
        elif topic.startswith("o"):
            for k in [x for x in _web_state if x.startswith("cab_")]:
                _web_state.pop(k, None)
        if isinstance(data, dict):
            data = dict(data)
            if isinstance(data.get("text"), str) and len(data["text"]) > 65:
                data["text"] = data["text"][:62] + "..."
        _web_state[topic] = data
        while True:
            txt = _raw = json.dumps(_web_state, ensure_ascii=False, separators=(',', ':'))
            if len(txt) <= 255:
                _gh_sync(txt)
                break
            cands = [k for k in _web_state if k != topic and not k.startswith("o")]
            if not cands:
                cands = [k for k in _web_state if k != topic]
            if cands:
                _web_state.pop(cands[0], None)
                continue
            if isinstance(_web_state.get(topic), dict) and isinstance(_web_state[topic].get("text"), str) and len(_web_state[topic]["text"]) > 15:
                _web_state[topic]["text"] = _web_state[topic]["text"][:len(_web_state[topic]["text"]) - 10] + "..."
                continue
            break
        try:
            bot.set_chat_description(SYNC_CH, txt)
        except Exception as _e:
            if "not modified" not in str(_e).lower():
                print("push_web_err:", _e)

from driver_ext import setup_driver_ext
handle_drv_web, push_drv_feed = setup_driver_ext(globals())

def on_web_channel(m):
    raw = (m.text or "").strip()
    try: bot.delete_message(SYNC_CH, m.message_id)
    except Exception as _pe: print('pub_tg_err:', _pe)
    if not raw.startswith("{"): return
    try:
        d = json.loads(raw)
        act = d.get("act")
        oid = int(d.get("oid", 0))
        if act and act.startswith("drv_"):
          handle_drv_web(d)
        elif act in ("", "new") and d.get("fr") and d.get("to"):
            oid = int(d.get("id") or d.get("rid") or (int(time.time()) % 9000 + 1000))
            if oid not in orders:
                tc = str(d.get("tc") or d.get("tar") or "econom")
                pr_v = int(re.sub(r"\D", "", str(d.get("fare") or d.get("pr") or d.get("tn") or "150")) or 150)
                tn_s = str(d.get("tn") or f"{'Комфорт' if tc=='comfort' else 'Курьер' if tc in ('courier','delivery') else 'Эконом'} · {pr_v} ₽")
                orders[oid] = {
                    "id": oid, "cid": 0, "src": str(d.get("src") or "site"),
                    "fr": str(d["fr"]), "to": str(d["to"]), "tc": tc, "tn": tn_s,
                    "km": float(d.get("km") or 0), "ph": str(d.get("ph") or ""),
                    "cm": str(d.get("cm") or ""), "st": "open", "ts": int(time.time()),
                    "pts_ll": d.get("pts_ll") or []
                }
                if "push_drv_feed" in globals(): push_drv_feed()
                if False:
                    try: pass
                    except Exception: pass
        elif act == "cab" and d.get("rid"):
            cb_d = get_web_cabinet_data(d.get("ph", "")); _gh_put_file(f"cab_{d['rid']}.json", json.dumps(cb_d, ensure_ascii=False)); push_web(f"cab_{d['rid']}", cb_d)
        elif act == "out" and oid and oid in orders:
            o = orders[oid]
            push_web(f"o{oid}", {"text": "🚶 Вы сообщили водителю, что выходите", "st": "arr", "arr_ts": o.get("arr_ts") or int(time.time()), "free_m": 3 if o.get("tc")=="comfort" else 2, "rate": 6 if o.get("tc")=="comfort" else 5, "out": 1})
            notify_driver_text(o, f"🚶 Пассажир выходит к машине! (Заказ #{oid})")
        elif act == "del" and oid and oid in orders:
            o = orders[oid]; stops = [x.strip() for x in str(o.get("to", "")).split("->") if x.strip()]
            if o.get("st") in ("taken", "arr", "riding") and len(stops) > 1:
                rem = stops.pop(-2); apply_instant_pax_del(o, " -> ".join(stops), rem)
        elif act in ("chg", "stop") and oid and oid in orders:
            o = orders[oid]
            val_to = str(d.get("to") or "").strip()
            if o.get("st") in ("taken", "arr", "riding") and val_to:
                old_m = re.search(r"\((\d+)\s*₽\)", str(o.get("tn", ""))); old_pr = int(old_m.group(1)) if old_m else 0
                if act == "stop":
                    cur_s = [x.strip() for x in str(o["to"]).split("->") if x.strip()]
                    cur_s.insert(max(0, len(cur_s) - 1), val_to); pts_list = [o["fr"]] + cur_s; new_to = " -> ".join(cur_s)
                    lbl_t = f"➕ Остановка: {val_to} (далее {o['to']})"
                else:
                    pts_list = [o["fr"], val_to]
                    new_to = val_to
                    lbl_t = f"✏️ Новый адрес: {new_to}"
                ri = calc_route_info(pts_list)
                km_v, min_v, del_v = ri if ri else (0, 0, 0)
                tc = o.get("tc", "econom")
                new_tn = o["tn"]
                if tc != "courier" and km_v > 0:
                    bp, rk = (225, 35) if tc == "comfort" else (150, 25)
                    tr_add = del_v * (6 if tc == "comfort" else 5)
                    pr = max(bp, round((bp + max(0, km_v - 2) * rk + tr_add) / 5) * 5) + round(o.get("road_wait_fee", 0))
                    if act == "stop" and 'old_pr' in locals() and old_pr > 0: pr = max(pr, old_pr + 30)
                    bn = "Комфорт" if tc == "comfort" else "Эконом"
                    new_tn = f"{bn} ({pr} ₽)"
                o["req_route"] = {"to": new_to, "tn": new_tn, "km": km_v, "min": min_v}
                push_web(f"taxi_ns_out_{oid}", {"text": f"⏳ Запрос ({lbl_t} • {new_tn}) отправлен водителю...", "st": "riding"})
                send_drv_route_req(o, new_to, new_tn)
        elif act == "disabled_chg" and oid and oid in orders:
            o = orders[oid]
            new_to = str(d.get("to") or "").strip()
            if o.get("st") == "riding" and new_to:
                ri = calc_route_info([o["fr"], new_to])
                km_v, min_v, del_v = ri if ri else (0, 0, 0)
                tc = o.get("tc", "econom")
                new_tn = o["tn"]
                if tc != "courier" and km_v > 0:
                    bp, rk = (225, 35) if tc == "comfort" else (150, 25)
                    tr_add = del_v * (6 if tc == "comfort" else 5)
                    pr = max(bp, round((bp + max(0, km_v - 2) * rk + tr_add) / 5) * 5) + round(o.get("road_wait_fee", 0))
                    if act == "stop" and 'old_pr' in locals() and old_pr > 0: pr = max(pr, old_pr + 30)
                    bn = "Комфорт" if tc == "comfort" else "Эконом"
                    new_tn = f"{bn} ({pr} ₽)"
                o["req_route"] = {"to": new_to, "tn": new_tn, "km": km_v, "min": min_v}
                push_web(f"taxi_ns_out_{oid}", {"text": f"⏳ Запрос на смену маршрута ({new_to} • {new_tn}) отправлен водителю...", "st": "riding"})
                send_drv_route_req(o, new_to, new_tn)
        elif act == "edit" and oid and oid in orders:
            o = orders[oid]
            o['to'] = d.get('to', o['to'])
            o['tn'] = d.get('tn', o['tn'])
            if d.get('km'): o['km'], o['min'], o['pkm'] = d['km'], d['min'], d['pkm']
            save_pax_hist(o)
            if o.get('did') and o.get('d_plat') == 'tg':
                try: bot.send_message(o['did'], f"⚠️ **Пассажир с сайта изменил маршрут по заказу #{oid}!**\n🔴 Куда: `{o['to']}`\n💰 Новая сумма: **{o['tn']}**", parse_mode="Markdown")
                except Exception as _pe: print('pub_tg_err:', _pe)
            push_web(f"taxi_ns_out_{oid}", {"text": f"▶️ Маршрут обновлён: {o['tn']}", "st": "riding", "tn": o['tn']})
        elif act == "new" and oid and oid not in orders:
            print(f"Новый заказ с сайта #{oid} -> в эфир TG + MAX")
            tc = d.get("tc", "econom")
            orders[oid] = {"oid": oid, "pid": ADMIN_ID, "p_plat": "web", "p_phone": d.get("ph", ""), "pn": "Клиент с сайта", "pm": None, "fr": d.get("fr", ""), "to": d.get("to", ""), "tn": d.get("tn", "С сайта"), "tc": tc, "km": d.get("km"), "min": d.get("min"), "pkm": d.get("pkm"), "lat1": d.get("lat1"), "lon1": d.get("lon1"), "st": "search", "did": None, "msgs": [], "max_msgs": []}
            save_pax_hist(orders[oid]); pub_order(oid)
            try: push_feed()
            except Exception: pass
            notify_passenger(orders[oid], f"🌐 **Ваш заказ с сайта #{oid} принят в поиск!**\n🟢 `{d.get('fr', '')}` ➡️ 🔴 `{d.get('to', '')}`", order_id=oid)
        elif act == "canc" and oid in orders and orders[oid]["st"] in ("search", "acc"):
            o = orders[oid]
            if o.get("drv_max_msg"): sync_max_edit(o["drv_max_msg"], None)
            if o.get("drv_tg_msg") and o.get("did"):
                try: bot.delete_message(o["did"], o["drv_tg_msg"])
                except Exception as _pe: print('pub_tg_err:', _pe)
            print(f"Отмена заказа с сайта #{oid}")
            o["st"] = "canc"; save_pax_hist(o, "canc")
            push_web(f"taxi_ns_out_{oid}", {"text": f"Заказ #{oid} отменён", "st": "canc"})
            for cid, mid in o.get("msgs", ()):
                try: bot.edit_message_text(f"🚫 **ЗАКАЗ С САЙТА #{oid} ОТМЕНЁН**", chat_id=cid, message_id=mid, parse_mode="Markdown")
                except Exception as _pe: print('pub_tg_err:', _pe)
            for mo in o.get("max_msgs", ()):
                sync_max_edit(mo, f"🚫 ЗАКАЗ С САЙТА #{oid} ОТМЕНЁН")
            if o.get("did"):
                if o.get("d_plat") == "max": sync_max_send(o["did"], f"⚠️ Клиент отменил заказ с сайта #{oid}!")
                else: bot.send_message(o["did"], f"⚠️ **Клиент отменил заказ с сайта #{oid}!**", parse_mode="Markdown")
    except Exception as e:
        print("channel parse err:", e)


def poll_sync_channel():
    try:
        probe = bot.send_message(SYNC_CH, "sync_init")
        last_id = probe.message_id
        bot.delete_message(SYNC_CH, last_id)
    except Exception as e:
        print("probe err:", e)
        return
    print("Монитор канала запущен с msg_id:", last_id)
    while True:
        try:
            nxt = last_id + 1
            fwd = bot.forward_message(ADMIN_ID, SYNC_CH, nxt)
            last_id = nxt
            raw = (fwd.text or "").strip()
            try: bot.delete_message(ADMIN_ID, fwd.message_id)
            except Exception as _pe: print('pub_tg_err:', _pe)
            try: bot.delete_message(SYNC_CH, nxt)
            except Exception as _pe: print('pub_tg_err:', _pe)
            if raw.startswith("{"):
                class DummyMsg:
                    pass
                dm = DummyMsg()
                dm.chat = type("C", (), {"id": SYNC_CH})()
                dm.message_id = nxt
                dm.text = raw
                on_web_channel(dm)
        except Exception:
            pass
        threading.Event().wait(1.5)

threading.Thread(target=poll_sync_channel, daemon=True).start()

def notify_passenger(o, text, edit_tg_kb=None, order_id=None):
    if o.get('p_plat') == 'web': return
    if order_id is None:
        for k, v in orders.items():
            if v is o:
                order_id = k
                break
    if o.get('p_plat') == 'web' and order_id:
        push_web(f'taxi_ns_out_{order_id}', {'text': text.replace('**', '').replace('`', ''), 'st': o.get('st')})
    can_cancel = order_id and o.get('st') in ('search', 'acc')
    for plat, uid in [(o.get("p_plat"), o.get("pid"))]:
        if not plat or not uid or plat == "web": continue
        if plat == 'max':
            sync_max_send(uid, text.replace('**', '').replace('`', ''), cancel_oid=order_id if can_cancel else None, chat_oid=order_id if o.get("st") in ("acc", "taken", "arr", "riding") else None)
        elif plat == 'tg':
            if o.get('p_plat') == 'tg' and o.get('pm') and edit_tg_kb is not None:
                try:
                    bot.edit_message_text(text, chat_id=uid, message_id=o['pm'], reply_markup=edit_tg_kb, parse_mode="Markdown")
                    continue
                except Exception:
                    pass
            try:
                if o.get("pax_msg_id") and o.get("st") in ("acc", "taken", "arr", "riding", "done"):
                    try:
                        bot.edit_message_reply_markup(uid, o["pax_msg_id"], reply_markup=None)
                        o["pax_msg_id"] = 0
                    except Exception: pass
                kb = types.InlineKeyboardMarkup(row_width=1)
                has_btns = False
                if o.get("st") in ("acc", "taken", "arr", "riding"):
                    kb.add(types.InlineKeyboardButton("💬 Написать водителю", callback_data=f"pchat_{order_id}"))
                    kb.add(types.InlineKeyboardButton("📄 Заказ-наряд (259-ФЗ)", callback_data=f"pwb_{order_id}"))
                    has_btns = True
                if o.get("st") not in ("riding", "done", "canc"):
                    kb.add(types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pc_{order_id}"))
                    has_btns = True
                bot.send_message(uid, text, reply_markup=(kb if has_btns else None), parse_mode="Markdown")
            except Exception:
                pass


edit_route_wait = {}

# === ЕДИНЫЙ ШЛЮЗ ЗАКАЗОВ ===
import smart_order_ext as _soe
import bot_shared as _bsh
_tg_qdrafts = {}

def create_unified_order(src, uid, name, ph, fr, to, price, c1=None, c2=None, km=0.0, tc="econom", tname="Эконом"):
    if len(re.sub(r"\D", "", str(ph or ""))) < 10: return 0
    oid = int(time.time() * 10) % 1000000 + 1000
    while oid in orders: oid += 1
    pr = int(price)
    pts_ll = [[c1[0], c1[1]], [c2[0], c2[1]]] if (c1 and c2) else []
    orders[oid] = {
        "id": oid, "oid": oid, "cid": uid, "src": src, "fr": fr, "to": to,
        "tc": tc, "tn": f"{tname} {pr} ₽", "km": float(km or 0),
        "ph": ph or "", "cm": f"Заказ из {src.upper()} ({name})", "st": "open",
        "ts": int(time.time()), "pts_ll": pts_ll, "pid": uid, "p_plat": src,
        "pn": name, "pm": ph or "", "pr": pr, "price": pr,
        "lat1": c1[0] if c1 else 0.0, "lon1": c1[1] if c1 else 0.0,
        "lat2": c2[0] if c2 else 0.0, "lon2": c2[1] if c2 else 0.0,
        "did": None, "msgs": [], "max_msgs": {}
    }
    if "push_drv_feed" in globals():
        try: push_drv_feed()
        except Exception: pass
    if False:
        try: pass
        except Exception: pass
    return oid

LEGAL_TEXT = (
    "📜 Правовая информация и документы «Север-Юг»\n\n"
    "1. Договор фрахтования (№ 259-ФЗ): публичный договор фрахтования легкового автомобиля.\n"
    "2. Политика ПДн (№ 152-ФЗ): согласие на обработку телефона и маршрута для исполнения заказа.\n"
    "3. Перевозки и чеки (№ 580-ФЗ и № 54-ФЗ): выполняются уполномоченными перевозчиками.\n\n"
    "🌐 Полные тексты документов: https://север-юг.online"
)

def _tg_cancel_only_kb(oid):
    return types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pax_can_{oid}"))

_tg_chat_wait = {}

def send_admin_panel(cid):
    ik = types.InlineKeyboardMarkup(row_width=2)
    ik.add(
        types.InlineKeyboardButton("📊 Статистика", callback_data="adm_stats"),
        types.InlineKeyboardButton("👥 Потребители", callback_data="adm_users"),
        types.InlineKeyboardButton("📋 Заказы", callback_data="adm_trips"),
        types.InlineKeyboardButton("📢 Рассылка", callback_data="adm_bc"),
        types.InlineKeyboardButton("🚘 Чат с водителями", callback_data="adm_drv"),
        types.InlineKeyboardButton("⚙️ Управление", callback_data="adm_ctrl")
    )
    bot.send_message(cid, "⚙️ <b>Панель администратора «Север-Юг»</b>\n\nВыберите нужный раздел:", parse_mode="HTML", reply_markup=ik)

@bot.callback_query_handler(func=lambda c: str(c.data or "").startswith("app_drv_"))
def cb_approve_drv(c):
    if c.from_user.id != ADMIN_ID: return
    import json, os, random, sqlite3
    rid = c.data.replace("app_drv_", "")
    p_f = "/opt/taxi/drv_apps.json"
    apps = json.load(open(p_f)) if os.path.exists(p_f) else {}
    info = apps.get(rid)
    if not info:
        bot.answer_callback_query(c.id, "Заявка уже обработана"); return
    code = "D" + str(random.randint(10000000, 99999999))
    conn = sqlite3.connect("/opt/taxi/web/taxi.db")
    conn.execute("INSERT INTO drivers (code, msgr, uid, name, phone, tariffs, on_line, rating, trips) VALUES (?, ?, ?, ?, ?, ?, 0, 5.0, 0)",
                 (code, "web", 0, info["name"], info["ph"], "econom,comfort,courier"))
    conn.execute("INSERT INTO cars (driver_code, brand, plate, color, active) VALUES (?, ?, ?, ?, 1)",
                 (code, info["car"], info["plate"], ""))
    conn.commit(); conn.close()
    del apps[rid]; json.dump(apps, open(p_f, "w"), ensure_ascii=False)
    bot.answer_callback_query(c.id, "Водитель добавлен!")
    bot.edit_message_text(f"✅ <b>Водитель одобрен и добавлен на линию!</b>\n👤 {info['name']} (+{info['ph']})\n🚗 {info['car']} {info['plate']}",
                          c.message.chat.id, c.message.message_id, parse_mode="HTML")

@bot.callback_query_handler(func=lambda c: c.data in ("adm_trips", "adm_stats", "adm_users", "adm_bc", "adm_drv", "adm_ctrl"))
def cb_admin_panel(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass
    if c.from_user.id != ADMIN_ID: return
    if c.data == "adm_trips":
        trips_ext.send_trips_history(bot, c.id); return
    if c.data == "adm_stats":
        stats_ext.send_stats(bot)
    elif c.data == "adm_users":
        events_ext.send_user_events(bot)
    elif c.data == "adm_drv":
        drv_support.show_drivers_list(bot)
    elif c.data == "adm_bc":
        m_fake = types.Message(1, c.from_user, 0, c.message.chat, "text", {}, "")
        m_fake.text = "📢 Рассылка"
        bot.process_new_messages([m_fake])
    elif c.data == "adm_ctrl":
        m_fake = types.Message(1, c.from_user, 0, c.message.chat, "text", {}, "")
        m_fake.text = "⚙️ Управление"
        bot.process_new_messages([m_fake])

@bot.callback_query_handler(func=lambda c: c.data == "st_missed")
def cb_st_missed(c):
    stats_ext.send_missed(bot, c.id)

@bot.callback_query_handler(func=lambda c: c.data == "st_events")
def cb_st_events(c):
    events_ext.send_user_events(bot, c.id)

@bot.callback_query_handler(func=lambda c: str(getattr(c, 'data', '')).startswith('pwb_'))
def _tg_pwb_btn(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass
    oid = int(str(c.data).split('_')[-1])
    import chat_ext as _ce
    bot.send_message(c.message.chat.id, _ce.build_waybill_text(oid), parse_mode="HTML")

@bot.callback_query_handler(func=lambda c: str(getattr(c, 'data', '')).startswith('pchat_'))
def _tg_pchat_btn(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass
    uid = c.message.chat.id
    oid = int(str(c.data).split('_')[-1])
    _tg_chat_wait[uid] = oid
    bot.send_message(uid, f"✍️ Напишите сообщение для водителя по заказу #{oid}:")

@bot.message_handler(func=lambda m: getattr(m.chat, "id", 0) == ADMIN_ID and (m.text or "").strip() == "⚙️ Админка")
def cb_open_admin(m):
    send_admin_panel(m.chat.id)

@bot.message_handler(content_types=["text", "photo"], func=lambda m: (m.text or "").strip() == "📲 Скачать приложение" or (m.chat.id == 1304496435 and (m.text or "").strip() in ("🚘 Чат с водителями", "📊 Статистика")) or drv_support.handle_tg_msg(bot, m) or support_ext.handle_tg_msg(bot, m))
def cb_sup_top(m):
    if (m.text or "").strip() == "📲 Скачать приложение":
        _d = "xn----ctbefb0ed3i.online"
        _ik = types.InlineKeyboardMarkup(row_width=1)
        _ik.add(
            types.InlineKeyboardButton("👤 Скачать для пассажиров (APK)", url=f"https://{_d}/sever-yug.apk"),
            types.InlineKeyboardButton("🚘 Скачать для водителей (APK)", url=f"https://{_d}/sever-yug-driver.apk"),
            types.InlineKeyboardButton("🌐 Открыть веб-версию сайта", url=f"https://{_d}/")
        )
        bot.send_message(m.chat.id, "📲 <b>Приложения «Север-Юг. Заказ авто» для Android</b>\n\nВыберите нужную версию для скачивания:\n\n<i>💡 Если телефон спросит разрешение на установку из этого источника — нажмите «Разрешить».</i>", parse_mode="HTML", reply_markup=_ik); return
    if m.chat.id == 1304496435 and (m.text or "").strip() in ("🚘 Чат с водителями", "📊 Статистика"):
        stats_ext.send_stats(bot) if (m.text or "").strip() == "📊 Статистика" else drv_support.show_drivers_list(bot); return
    if drv_support.handle_tg_msg(bot, m): return

@bot.callback_query_handler(func=lambda c: (c.data or "").startswith(("sup_", "dsup_")))
def cb_sup(c):
    if drv_support.handle_tg_cb(bot, c): return
    support_ext.handle_tg_cb(bot, c)

def _unused_sup(m):
    if m.chat.id == 1304496435 and (m.text or "").strip() in ("🚘 Чат с водителями", "📊 Статистика"):
        drv_support.show_drivers_list(bot); return
    if drv_support.handle_tg_msg(bot, m): return
    pass

@bot.message_handler(content_types=['text'], func=lambda m: m.chat.id in _tg_chat_wait and bool(getattr(m, 'text', None)) and not m.text.startswith('/'))
def _tg_pchat_in(m):
    uid = m.chat.id
    oid = _tg_chat_wait.pop(uid, None)
    if oid:
        import chat_ext as _ce
        _ce.add_chat_msg(oid, 'pax', m.text.strip())
        bot.send_message(uid, "✅ Сообщение отправлено водителю в приложение.")

_tg_chat_wait = {}

@bot.callback_query_handler(func=lambda c: str(getattr(c, 'data', '')).startswith('pchat_'))
def _tg_pchat_top_btn(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass
    uid = c.message.chat.id
    oid = int(str(c.data).split('_')[-1])
    _tg_chat_wait[uid] = oid
    bot.send_message(uid, f"✍️ Напишите сообщение для водителя по заказу #{oid}:")

@bot.message_handler(content_types=['text'], func=lambda m: m.chat.id in _tg_chat_wait and bool(getattr(m, 'text', None)) and not m.text.startswith('/'))
def _tg_pchat_top_in(m):
    uid = m.chat.id
    oid = _tg_chat_wait.pop(uid, None)
    if oid:
        import chat_ext as _ce
        _ce.add_chat_msg(oid, 'pax', m.text.strip())
        bot.send_message(uid, "✅ Сообщение отправлено водителю в приложение.")

@bot.callback_query_handler(func=lambda c: str(getattr(c, 'data', '')).startswith(('take_', 'acc_', 'drv_take_', 'arr_', 'go_', 'end_', 'dcanc_')))
def _tg_no_drv(c):
    try: bot.answer_callback_query(c.id, 'Работа по заказам только через приложение водителя!', show_alert=True)
    except Exception: pass
    try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
    except Exception: pass
    bot.send_message(c.message.chat.id, '🚖 Работа по заказам только через приложение: https://xn----ctbefb0ed3i.online')

@bot.callback_query_handler(func=lambda c: str(getattr(c, 'data', '')).startswith(('pax_can_', 'pax_out_', 'pc_')))
def _tg_global_pax_cancel(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass
    uid = c.message.chat.id
    data = str(getattr(c, 'data', ''))
    oid = int(data.split('_')[-1])
    o = orders.get(oid) or orders.get(str(oid))
    if data.startswith('pax_out_'):
        if o:
            o['pax_out'] = 1
            try: push_drv_feed()
            except Exception: pass
        return bot.send_message(uid, f"🚶 Вы сообщили водителю по заказу #{oid}, что выходите.")
    if o and o.get('st') in ('riding', 'done', 'canc'):
        try: bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=None)
        except Exception: pass
        return bot.send_message(uid, f"🚫 Поездка по заказу #{oid} уже началась — отменить заказ нельзя.")
    if o and o.get('st') in ('riding', 'done', 'canc'):
        try: bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=None)
        except Exception: pass
        return bot.send_message(uid, f"🚫 Поездка по заказу #{oid} уже началась — отменить заказ нельзя.")
    if o:
        o['st'] = 'canc'
        orders.pop(oid, None); orders.pop(str(oid), None)
        try: save_pax_hist(o, 'canc')
        except Exception: pass
        try: push_drv_feed()
        except Exception: pass
        if o.get('did'):
            if o.get('d_plat') == 'max': sync_max_send(o['did'], f"⚠️ Пассажир отменил заказ #{oid}!")
            else:
                try: bot.send_message(o['did'], f"⚠️ Пассажир отменил заказ #{oid}!")
                except Exception: pass
    try: bot.edit_message_text(f"🚫 Заказ #{oid} отменён.", uid, c.message.message_id)
    except Exception: bot.send_message(uid, f"🚫 Заказ #{oid} отменён.", reply_markup=main_kb(uid))

@bot.message_handler(content_types=['text', 'photo'], func=lambda m: int(getattr(getattr(m, 'from_user', None), 'id', 0)) == int(ADMIN_ID) and (str(getattr(m, 'text', '')).strip() in ('📢 Рассылка', '📣 Рассылка', '/bc') or __import__('broadcast_ext').bc_state.get(int(ADMIN_ID), {}).get('step') == 'wait_msg'))
def _tg_top_priority_bc(m):
    import broadcast_ext as _bce
    if str(getattr(m, 'text', '')).strip() in ('📢 Рассылка', '📣 Рассылка', '/bc'):
        if '_bc_open_fn' in _bce.__dict__: return _bce._bc_open_fn(m.chat.id)
    if '_bc_input_fn' in _bce.__dict__: return _bce._bc_input_fn(m)

@bot.message_handler(content_types=['voice', 'audio'])
def _tg_no_voice(m):
    return bot.send_message(m.chat.id, "✍️ Заказы принимаются только текстом.\nНапишите маршрут одной фразой — например:\n• «Ленина 10 на Коммунистическую 15»", reply_markup=main_kb(m.chat.id))

def _tg_pin_ikb():
    u = "".join(["https://", "xn----ctbefb0ed3i", ".", "online"])
    return types.InlineKeyboardMarkup(row_width=1).add(
        types.InlineKeyboardButton("📱 Открыть приложение пассажира", web_app=types.WebAppInfo(url=u + "/")),
        types.InlineKeyboardButton("🚖 Стать водителем (подключиться)", web_app=types.WebAppInfo(url=u + "/driver.html")),
        types.InlineKeyboardButton("📜 Правила и документы", url=u + "/legal.html")
    )

@bot.message_handler(content_types=['text'], func=lambda m: 'Правила и документы' in str(getattr(m, 'text', '')) or str(getattr(m, 'text', '')).strip() in ('/start', '🔄 Начать работу'))
def _tg_top_menu_btns(m):
    t = str(getattr(m, 'text', '')).strip()
    if 'Правила и документы' in t:
        return bot.send_message(m.chat.id, LEGAL_TEXT, reply_markup=main_kb(m.chat.id), disable_web_page_preview=True)
    _tg_qdrafts.pop(m.chat.id, None)
    u = "".join(["https://", "xn----ctbefb0ed3i", ".", "online"])
    w = f'👋 <b>Добро пожаловать в сервис заказа авто «Север-Юг»</b> (Полевской и область)!\n\n🚖 <b>Как вызвать машину прямо в чате:</b>\nНапишите маршрут одной фразой:\n• <i>«Ленина 10 на Коммунистическую 15»</i>\n• <i>«От Ленина 1 до ТЦ Палермо за 200»</i>\n\n📱 <b>Приложения и сайт:</b>\n• Заказ авто на карте: <a href="{u}/">север-юг.online</a>\n• Работа водителем: <a href="{u}/driver.html">север-юг.online/driver.html</a>\n• Правила и документы: <a href="{u}/legal.html">север-юг.online/legal.html</a>'
    bot.send_message(m.chat.id, w, reply_markup=main_kb(m.chat.id), parse_mode="HTML", disable_web_page_preview=True)
    if t == '/start':
        try: bot.unpin_all_chat_messages(m.chat.id)
        except Exception: pass
        try:
            p_txt = f'📌 <b>Сервис «Север-Юг» — быстрый доступ</b>\n\n📱 <b>Приложение пассажира:</b> <a href="{u}/">север-юг.online</a>\n🚖 <b>Стать водителем:</b> <a href="{u}/driver.html">север-юг.online/driver.html</a>\n📜 <b>Правила и документы (259-ФЗ, 152-ФЗ):</b> <a href="{u}/legal.html">север-юг.online/legal.html</a>'
            pm = bot.send_message(m.chat.id, p_txt, reply_markup=_tg_pin_ikb(), parse_mode="HTML", disable_web_page_preview=True)
            bot.pin_chat_message(m.chat.id, pm.message_id, disable_notification=True)
        except Exception: pass

def _tg_quick_parse(m, raw_txt):
    uid = m.chat.id
    if not raw_txt: return False
    dr = _tg_qdrafts.get(uid)
    if dr and dr.get('wait_to'):
        pr_new, to_c = _soe.extract_price(raw_txt)
        to_c = re.sub(r'^(?:до|на|в|во|к|по адресу)\s+', '', to_c, flags=re.I).strip(' ,.-')
        if len(to_c) < 2: return False
        fr, tf, cpr = dr['fr'], _bsh.calc_all_tariffs_unified(dr['fr'], to_c), (pr_new or dr.get('price'))
    else:
        p = _soe.parse_trip_phrase(raw_txt)
        if not p: return False
        if p.get('single'):
            _tg_qdrafts[uid] = {'fr': p['fr'], 'price': p.get('price'), 'wait_to': True}
            bot.send_message(uid, f"🟢 Адрес подачи: {p['fr']}\n🔴 Куда поедем? (можно сразу указать свою цену)")
            return True
        fr, to_c, tf, cpr = p['fr'], p['to'], _bsh.calc_all_tariffs_unified(p['fr'], p['to']), p.get('price')
    _tg_qdrafts[uid] = {'fr': fr, 'to': to_c, 'tf': tf, 'custom_pr': cpr}
    kb = types.InlineKeyboardMarkup(row_width=1)
    if cpr:
        kb.add(types.InlineKeyboardButton(f"✅ Вызвать за {cpr} ₽", callback_data="uq_go:custom"), types.InlineKeyboardButton(f"🚖 По тарифу · {tf['ec']} ₽", callback_data="uq_go:ec"), types.InlineKeyboardButton("❌ Отмена", callback_data="uq_no"))
        warn = f"\n⚠️ Цена ниже расчётного Эконома ({tf['ec']} ₽) — поиск машины может занять больше времени." if int(cpr) < int(tf['ec']) else ""
        txt = f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to_c}\n📏 ~{tf['km']} км (~{tf['min']} мин)\n💰 Ваша цена: {cpr} ₽{warn}"
    else:
        kb.add(
            types.InlineKeyboardButton(f"🚖 Эконом · {tf['ec']} ₽", callback_data="uq_go:ec"),
            types.InlineKeyboardButton(f"🚘 Комфорт · {tf['cm']} ₽", callback_data="uq_go:cm"),
            types.InlineKeyboardButton(f"📦 Доставка · {tf['dl']} ₽", callback_data="uq_go:dl"),
            types.InlineKeyboardButton("❌ Отмена", callback_data="uq_no")
        )
        txt = f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to_c}\n📏 ~{tf['km']} км (~{tf['min']} мин)\n\n💰 Выберите тариф:"
    bot.send_message(uid, txt, reply_markup=kb)
    return True

_tg_pending_ord = {}

@bot.message_handler(content_types=['contact'])
def _tg_save_contact_and_go(m):
    uid = m.chat.id
    ph = re.sub(r'\D', '', str(getattr(getattr(m, 'contact', None), 'phone_number', '') or ''))
    if len(ph) >= 10:
        ph = '7' + ph[-10:]
        try:
            con = dbc()
            con.execute("INSERT OR IGNORE INTO passengers(uid, msgr, name, phone) VALUES(?, 'tg', ?, ?)", (uid, getattr(m.from_user, 'first_name', None) or 'Пассажир', ph))
            con.execute("UPDATE passengers SET phone=? WHERE uid=? AND msgr='tg'", (ph, uid))
            con.commit(); con.close()
        except Exception: pass
        bot.send_message(uid, f"✅ Номер +{ph} подтверждён!", reply_markup=main_kb(uid))
        po = _tg_pending_ord.pop(uid, None)
        if po:
            oid = create_unified_order("tg", uid, po['name'], ph, po['fr'], po['to'], po['pr'], po['c1'], po['c2'], po['km'], tc=po['tc'], tname=po['tn'])
            _pm0 = bot.send_message(uid, f"✅ Заказ #{oid} ({po['tn']}) отправлен водителям!\n🟢 {po['fr']} → 🔴 {po['to']} ({po['pr']} ₽)\n⏳ Ожидайте назначения машины.", reply_markup=_tg_cancel_only_kb(oid))
            if oid in orders: orders[oid]["pax_msg_id"] = _pm0.message_id

@bot.callback_query_handler(func=lambda c: str(getattr(c, 'data', '')).startswith(('uq_yes', 'uq_go:', 'uq_no')))
def _tg_uq_cb(c):
    try: bot.answer_callback_query(c.id)
    except Exception: pass
    uid = c.message.chat.id
    try: bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=None)
    except Exception: pass
    if c.data == 'uq_no':
        _tg_qdrafts.pop(uid, None); return bot.send_message(uid, "❌ Заявка отменена.")
    dr = _tg_qdrafts.pop(uid, None)
    if not dr or not dr.get('fr') or not dr.get('to'): return bot.send_message(uid, "Черновик устарел, введите маршрут заново.")
    tf, md = dr.get('tf') or {}, (c.data.split(':', 1)[1] if ':' in c.data else 'ec')
    if md == 'cm': tc, tn, pr = 'comfort', 'Комфорт', int(tf.get('cm') or 150)
    elif md == 'dl': tc, tn, pr = 'courier', 'Доставка', int(tf.get('dl') or 180)
    elif md == 'custom' and dr.get('custom_pr'): tc, tn, pr = 'econom', 'Эконом', int(dr['custom_pr'])
    else: tc, tn, pr = 'econom', 'Эконом', int(dr.get('price') or tf.get('ec') or 150)
    ph = ""
    try:
        con = dbc(); prow = con.execute("SELECT phone FROM passengers WHERE uid=? AND msgr='tg'", (uid,)).fetchone(); con.close()
        if prow and prow[0]: ph = prow[0]
    except Exception: pass
    if len(re.sub(r"\D", "", str(ph or ""))) < 10:
        _tg_pending_ord[uid] = {"name": getattr(c.from_user, "first_name", None) or "Пассажир", "fr": dr["fr"], "to": dr["to"], "pr": pr, "c1": tf.get("c1"), "c2": tf.get("c2"), "km": tf.get("km", 0), "tc": tc, "tn": tn}
        ckb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        ckb.add(types.KeyboardButton("📱 Подтвердить номер телефона", request_contact=True))
        return bot.send_message(uid, "🔒 Для защиты от ложных вызовов подтвердите номер телефона кнопкой ниже — после этого заказ сразу уйдёт водителям:", reply_markup=ckb)
    oid = create_unified_order("tg", uid, getattr(c.from_user, 'first_name', None) or "Пассажир", ph, dr['fr'], dr['to'], pr, tf.get('c1'), tf.get('c2'), tf.get('km', 0), tc=tc, tname=tn)
    _pm0 = bot.send_message(uid, f"✅ Заказ #{oid} ({tn}) отправлен водителям!\n🟢 {dr['fr']} → 🔴 {dr['to']} ({pr} ₽)\n⏳ Ожидайте назначения машины.", reply_markup=_tg_cancel_only_kb(oid))
    if oid in orders: orders[oid]["pax_msg_id"] = _pm0.message_id

@bot.message_handler(content_types=['text'], func=lambda m: bool(getattr(m, 'text', None)) and not m.text.startswith('/') and not m.text.startswith(('📢','⚙','🔄','📍','🗺','🚕','🚘','🟢','🔴','📣','❌','✅')))
def _tg_uq_text(m):
    if _tg_quick_parse(m, m.text.strip()): return
    uid = m.chat.id
    for _oid, _o in list(orders.items()):
        if _o.get('pid') == uid and _o.get('p_plat') == 'tg' and _o.get('st') in ('acc', 'taken', 'arr', 'riding'):
            import chat_ext as _ce
            _ce.add_chat_msg(_oid, 'pax', m.text.strip())
            bot.send_message(uid, "💬 Сообщение передано водителю.")
            return


@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("pe_"))
def pax_edit_rt(c):
    if getattr(c, 'data', '') in ('uq_yes', 'uq_no'): return _tg_uq_cb(c)

    oid = int(c.data.split("_").pop())
    o = orders.get(oid)
    if not o or o.get('st') not in ('taken', 'arr', 'riding'): return bot.answer_callback_query(c.id, "Маршрут можно менять только во время поездки!")
    edit_route_wait[c.from_user.id] = oid
    bot.send_message(c.from_user.id, f"✏️ **Изменение маршрута (#{oid})**\nНапишите новый конечный адрес или заезд и конечный адрес через запятую (например: `Ленина 10, Мира 25`):", parse_mode="Markdown")
    bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: m.from_user.id in edit_route_wait and m.text)
def pax_edit_rt_txt(m):
    _stx = (getattr(m, 'text', None) or '').strip()
    if _stx and not _stx.startswith('/') and not _stx.startswith(('🔄','📍','🗺','🚕','🚘','🟢','🔴','📣','⚙')):
        if _tg_handle_smart_text(m, _stx): return

    oid = edit_route_wait.pop(m.from_user.id, None)
    o = orders.get(oid)
    if not o or o.get('st') not in ('taken', 'arr', 'riding'): return
    pts = [x.strip() for x in m.text.split(",") if x.strip()]
    if not pts: return
    new_to = " → ".join(pts)
    r_inf = calc_route_info([o['fr']] + pts)
    tc = o.get('tc', 'econom')
    old_p = parse_fare(o.get('tn', ''))
    if r_inf:
        km_v, min_v, _ = r_inf
        bp, rk = (225, 35) if tc == 'comfort' else (150, 25)
        d_min = _ if isinstance(_, int) else 0
        tr_add = d_min * (6 if tc == 'comfort' else 5)
        pr = max(bp, round((bp + max(0, km_v - 2) * rk + tr_add) / 5) * 5)
        o['km'], o['min'], o['pkm'] = km_v, min_v, round(pr / km_v, 1) if km_v > 0 else pr
    else:
        pr = round(old_p + 100)
    base_t = o['tn'].split(' (') if '(' in o['tn'] else o['tn']
    o['to'] = new_to
    o['tn'] = f"{base_t} ({pr} ₽)"
    save_pax_hist(o)
    bot.send_message(m.chat.id, f"✅ **Маршрут обновлён!**\n🔴 Новый адрес: `{new_to}`\n💰 Новая стоимость: **{o['tn']}**", parse_mode="Markdown")
    if o.get('did') and o.get('d_plat') == 'tg':
        try: bot.send_message(o['did'], f"⚠️ **Пассажир изменил маршрут по заказу #{oid}!**\n🔴 Куда: `{new_to}`\n💰 Новая сумма: **{o['tn']}**", parse_mode="Markdown")
        except Exception as _pe: print('pub_tg_err:', _pe)

@bot.message_handler(commands=['start'])
def cmd_start(m):
    u = m.from_user.id
    c = dbc()
    c.execute('INSERT OR IGNORE INTO passengers (uid,msgr,name) VALUES (?,?,?)', (u, 'tg', m.from_user.first_name))
    c.commit(); c.close()
    drafts.pop(u, None)
    d, car = get_drv(u)
    inf = ""
    if d:
        nm = list(d).pop(1)
        ct = f"{list(car).pop(1)} {list(car).pop(0)} (`{list(car).pop(2)}`)" if car else "без авто"
        inf = f"\n🚘 Водитель: **{nm}** | {ct}"
    bot.send_message(m.chat.id, f"👋 **«Север-Юг» · Заказ авто**!{inf}\n🟢 Машин на линии: **{online_cars_count()}**\n{menu_msg(u)}\n_(Админу: /base)_", reply_markup=main_kb(u), parse_mode="Markdown")

@bot.message_handler(commands=['base'])
def cmd_base(m):
    if m.from_user.id != ADMIN_ID: return
    imp = import_xlsx()
    c = dbc()
    dc = list(c.execute('SELECT COUNT(*) FROM drivers').fetchone()).pop(0)
    cc = list(c.execute('SELECT COUNT(*) FROM cars').fetchone()).pop(0)
    pc = list(c.execute('SELECT COUNT(*) FROM passengers').fetchone()).pop(0)
    c.close()
    bot.send_message(m.chat.id, f"📊 **База:** {imp}\n🚘 Водителей: **{dc}** | 🚗 Машин: **{cc}** | 👥 Пассажиров: **{pc}**", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "🟩 🙋‍♂️ КАБИНЕТ ПАССАЖИРА")
def cmd_pax_cab(m): bot.send_message(m.chat.id, get_pax_cabinet_text(m.from_user.id, "tg"), parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "🟥 🚘 КАБИНЕТ ВОДИТЕЛЯ")
def cmd_cabinet(m):
    bot.send_message(m.chat.id, get_driver_cabinet_text(m.from_user.id, "tg"), parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text and ("Выйти на линию" in m.text or "Уйти с линии" in m.text))
def toggle_line(m):
    u = m.from_user.id
    d, _ = get_drv(u)
    if not d: return
    cd, _, _, _, ap, ol = d
    if ap != 1: return bot.send_message(m.chat.id, "⏳ Профиль не одобрен.")
    nst = 0 if ol == 1 else 1
    c = dbc(); c.execute('UPDATE drivers SET on_line=? WHERE code=?', (nst, cd)); c.commit(); c.close()
    msg_txt = "🟢 Вы на линии! Чтобы отображаться на карте, отправьте боту свою геопозицию (📎 → Геопозиция → Транслировать геопозицию)." if nst == 1 else "🔴 Вы ушли с линии."
    bot.send_message(m.chat.id, msg_txt, reply_markup=main_kb(u))
    sync_fleet()

YANDEX_GEO_KEY = "e0c62c89-9513-49f3-" + "b431-44a2f25755bd"
def yandex_geocode(addr):
    try:
        q = urllib.parse.quote(addr if any(c in addr.lower() for c in ("екатеринбург","полевской","ревда","сысерть")) else f"Полевской, {addr}")
        u = "https://" + "geocode-maps.yandex.ru/1.x/?apikey=" + YANDEX_GEO_KEY + "&format=json&results=1&geocode=" + q
        with urllib.request.urlopen(u, timeout=4) as r:
            d = json.loads(r.read().decode())
        pos = d["response"]["GeoObjectCollection"]["featureMember"][0]["GeoObject"]["Point"]["pos"].split()
        return float(pos[1]), float(pos[0])
    except Exception: return None

TOMTOM_KEY = "yiPMCRKjYSVIwyST" + "ej96pi8G1jBxaWdv"
def calc_route_info(pts):
    coords = [yandex_geocode(p) for p in pts if p]
    coords = [c for c in coords if c]
    if len(coords) < 2: return None
    try:
        loc = ":".join(f"{c[0]},{c[1]}" for c in coords)
        u = "https://" + "://tomtom.com" + "/routing/1/calculateRoute/" + loc + "/json?traffic=true&travelMode=car&key=" + TOMTOM_KEY
        with urllib.request.urlopen(u, timeout=5) as r:
            d = json.loads(r.read().decode())
        sm = d["routes"][0]["summary"]
        km = round(sm["lengthInMeters"] / 1000, 1)
        mins = max(1, round(sm["travelTimeInSeconds"] / 60))
        delay = max(0, round(sm.get("trafficDelayInSeconds", 0) / 60))
        return km, mins, delay
    except Exception:
        try:
            loc = ";".join(f"{c[1]},{c[0]}" for c in coords)
            u = "https://" + "router.project-osrm.org/route/v1/driving/" + loc + "?overview=false"
            with urllib.request.urlopen(u, timeout=4) as r:
                d = json.loads(r.read().decode())
            rt = d["routes"][0]
            return round(rt["distance"] / 1000, 1), max(1, round(rt["duration"] / 60)), 0
        except Exception:
            la1, lo1 = coords[0]; la2, lo2 = coords[-1]
            km = round(6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(la2-la1)/2)**2 + math.cos(math.radians(la1))*math.cos(math.radians(la2))*math.sin(math.radians(lo2-lo1)/2)**2)) * 1.25, 1)
            return km, max(2, round(km * 2.2)), 0

def get_pax_phone(o):
    if o.get('p_phone'): return o['p_phone']
    c = dbc()
    r = c.execute('SELECT phone FROM passengers WHERE uid=? AND msgr=?', (o.get('pid'), o.get('p_plat', 'tg'))).fetchone()
    c.close()
    return r[0] if r and r[0] else "не указан"

def sync_fleet():
    return
    busy = {v.get('did') for v in orders.values() if v.get('st') in ('acc', 'riding')}
    c = dbc()
    on_u = {r[0] for r in c.execute('SELECT uid FROM drivers WHERE approved=1 AND on_line=1 AND uid>0').fetchall()}
    c.close()
    cars = []
    for k, v in list(driver_locs.items()):
        if v.get('on_line') == 1 and v.get('uid') not in busy and (not v.get('uid') or v.get('uid') in on_u):
            cars.append({'la': round(v['lat'], 5), 'lo': round(v['lon'], 5), 'c': v.get('car', 'Такси')})
    push_web('fleet', {'cnt': online_cars_count(), 'cars': cars[:3]})

driver_locs = {}

def handle_loc(m):
    u = m.from_user.id
    d, car = get_drv(u)
    if not (d and m.location):
        return
    for k, v in orders.items():
        if v.get('did') == u and v.get('p_plat') == 'web' and v.get('st') in ('acc', 'riding'):
            push_web(f'taxi_ns_out_{k}', {'lat': m.location.latitude, 'lon': m.location.longitude})
    car_s = f"{list(car).pop(1)} {list(car).pop(0)} ({list(car).pop(2)})" if car else "Такси"
    driver_locs[list(d).pop(0)] = {'lat': m.location.latitude, 'lon': m.location.longitude, 'name': list(d).pop(1), 'car': car_s, 'on_line': list(d).pop(5), 'uid': u}
    sync_fleet()

@bot.message_handler(content_types=['location'])
def got_loc(m):
    handle_loc(m)
    if get_drv(m.from_user.id)[0]:
        bot.send_message(m.chat.id, "📍 Геопозиция получена! Ваша машина отображается на карте.")

@bot.edited_message_handler(content_types=['location'])
def upd_loc(m):
    handle_loc(m)

@bot.message_handler(content_types=['contact'])
def got_contact(m):
    u = m.from_user.id
    if m.contact and m.contact.phone_number:
        c = dbc(); c.execute('UPDATE passengers SET phone=? WHERE uid=? AND msgr="tg"', (m.contact.phone_number, u)); c.commit(); c.close()
        if count_active(u) >= 2: return bot.send_message(m.chat.id, menu_msg(u), reply_markup=main_kb(u))
        ms = bot.send_message(m.chat.id, "✅ Телефон сохранён!\nℹ️ Напоминаем: одновременно можно заказать максимум 2 машины.\n\n📍 Откуда едем? (улица, дом):", reply_markup=types.ReplyKeyboardRemove())
        bot.register_next_step_handler(ms, st_from)

@bot.message_handler(func=lambda m: m.text == "🚕 Заказать в чате")
def ord_start(m):
    u = m.from_user.id
    c = dbc(); p = c.execute('SELECT blocked,reason,phone FROM passengers WHERE uid=? AND msgr="tg"', (u,)).fetchone(); c.close()
    if p and str(list(p).pop(0)).lower() == 'да': return bot.send_message(m.chat.id, f"⛔ **Доступ ограничен:** {list(p).pop(1)}", parse_mode="Markdown")
    if count_active(u) >= 2: return bot.send_message(m.chat.id, menu_msg(u), reply_markup=main_kb(u))
    ph = clean_ph(list(p).pop(2)) if p else ''
    if not ph:
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        kb.add(types.KeyboardButton("📱 Поделиться телефоном", request_contact=True))
        return bot.send_message(m.chat.id, "📱 Для первого заказа подтвердите номер телефона кнопкой ниже:", reply_markup=kb)
    ms = bot.send_message(m.chat.id, f"🟢 Машин на линии: **{online_cars_count()}**\nℹ️ Максимум 2 активных заказа.\n\n📍 Откуда едем? (улица, дом):", reply_markup=types.ReplyKeyboardRemove(), parse_mode="Markdown")
    bot.register_next_step_handler(ms, st_from)

def st_from(m):
    if not m.text: return
    drafts[m.chat.id] = {'fr': m.text.strip(), 'pts': []}
    ms = bot.send_message(m.chat.id, "🏁 Куда едем?:")
    bot.register_next_step_handler(ms, st_to)

def st_to(m):
    if m.chat.id not in drafts or not m.text: return cmd_start(m)
    drafts[m.chat.id]['pts'].append(m.text.strip())
    drafts[m.chat.id]['to'] = ' -> '.join(drafts[m.chat.id]['pts'])
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True); kb.add("➕ Добавить ещё адрес"); _d=drafts[m.chat.id]; _p=[_d["fr"]]+_d["pts"]; _km,_mn,_=calc_route(_p) if "calc_route" in globals() else (0,0,0); _ec=calc_fare_new("econom",_km,_mn,0,max(0,len(_p)-2),_d["fr"]) if _km>0 else 110; _cm=calc_fare_new("comfort",_km,_mn,0,max(0,len(_p)-2),_d["fr"]) if _km>0 else 125; _dl=calc_fare_new("courier",_km,_mn,0,max(0,len(_p)-2),_d["fr"]) if _km>0 else 135; kb.row(f"Эконом ({_ec} ₽)", f"Комфорт ({_cm} ₽)"); kb.add(f"📦 Курьер / Доставка ({_dl} ₽)")
    ms = bot.send_message(m.chat.id, f"Маршрут: {drafts[m.chat.id]['fr']} -> {drafts[m.chat.id]['to']}\nДобавьте адрес или выберите тариф:", reply_markup=kb)
    bot.register_next_step_handler(ms, st_more)

def st_more(m):
    if m.chat.id not in drafts or not m.text: return cmd_start(m)
    if m.text == "➕ Добавить ещё адрес":
        ms = bot.send_message(m.chat.id, "📍 Введите следующий адрес маршрута:", reply_markup=types.ReplyKeyboardRemove())
        return bot.register_next_step_handler(ms, st_to)
    st_tar(m)

def st_tar(m):
    u = m.from_user.id; dt = drafts.pop(u, None)
    if not dt: return cmd_start(m)
    if count_active(u) >= 2: return bot.send_message(u, menu_msg(u), reply_markup=main_kb(u))
    tc = "comfort" if "Комфорт" in m.text else ("courier" if "Курьер" in m.text else "econom")
    oid = next_oid()
    kb = types.InlineKeyboardMarkup(row_width=1); kb.add(types.InlineKeyboardButton("💬 Написать водителю", callback_data=f"pchat_{oid}"), types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pc_{oid}"))
    pm = bot.send_message(u, f"✅ **Заказ #{oid}**\n🟢 `{dt['fr']}` ➡️ 🔴 `{dt['to']}`\n🚘 {m.text}\n⏳ Ищем машину (на линии: {online_cars_count()})...", reply_markup=kb, parse_mode="Markdown")
    r_inf = calc_route_info([dt['fr']] + dt['pts'])
    km_v, min_v, pkm_v = (None, None, None)
    tn_txt = m.text
    if r_inf:
        km_v, min_v, _ = r_inf
        pr = calc_fare_new(tc, km_v, min_v, 0, max(0, len(dt.get('pts', []))-1), dt.get('fr', ''))
        pkm_v = round(pr / km_v, 1) if km_v > 0 else pr
        tn_txt = f"{m.text.split(' (')[0]} ({pr} ₽)"
    orders[oid] = {'oid': oid, 'pid': u, 'p_plat': 'tg', 'pn': m.from_user.first_name, 'pm': pm.message_id, 'fr': dt['fr'], 'to': dt['to'], 'tn': tn_txt, 'tc': tc, 'km': km_v, 'min': min_v, 'pkm': pkm_v, 'st': 'search', 'did': None, 'msgs': [], 'max_msgs': []}
    bot.send_message(u, menu_msg(u), reply_markup=main_kb(u))
    save_pax_hist(orders[oid]); pub_order(oid)
    try: push_feed()
    except Exception: pass

@bot.message_handler(content_types=['web_app_data'])
def got_webapp(m):
    u = m.from_user.id; c = dbc(); p = c.execute('SELECT blocked,reason FROM passengers WHERE uid=? AND msgr="tg"', (u,)).fetchone(); c.close()
    if p and str(list(p).pop(0)).lower() == 'да': return bot.send_message(u, f"⛔ **Доступ ограничен:** {list(p).pop(1)}", parse_mode="Markdown")
    if count_active(u) >= 2: return bot.send_message(u, menu_msg(u), reply_markup=main_kb(u))
    d = json.loads(m.web_app_data.data)
    if d.get('ph'):
        c = dbc(); c.execute('INSERT OR IGNORE INTO passengers (uid,msgr,name) VALUES (?,?,?)', (u, 'tg', m.from_user.first_name)); c.execute('UPDATE passengers SET phone=? WHERE uid=? AND msgr="tg"', (d['ph'], u)); c.commit(); c.close()
    tc = d.get('tar', 'econom'); tn = ('Комфорт' if tc == 'comfort' else 'Эконом') + f" ({d.get('pr', '')})"; oid = next_oid()
    kb = types.InlineKeyboardMarkup(row_width=1); kb.add(types.InlineKeyboardButton("💬 Написать водителю", callback_data=f"pchat_{oid}"), types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pc_{oid}"))
    pm = bot.send_message(u, f"✅ **Заказ #{oid} с карты**\n🟢 `{d['fr']}` ➡️ 🔴 `{d['to']}`\n🚘 {tn}\n⏳ Ищем машину...", reply_markup=kb, parse_mode="Markdown")
    orders[oid] = {'oid': oid, 'pid': u, 'p_plat': 'tg', 'p_phone': d.get('ph', ''), 'pn': m.from_user.first_name, 'pm': pm.message_id, 'fr': d['fr'], 'to': d['to'], 'tn': tn, 'tc': tc, 'st': 'search', 'did': None, 'msgs': [], 'max_msgs': []}
    bot.send_message(u, menu_msg(u), reply_markup=main_kb(u))
    save_pax_hist(orders[oid]); pub_order(oid)
    try: push_feed()
    except Exception: pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("wtake_"))
def w_take(c):
    oid = int(c.data.split("_").pop())
    if oid in orders and orders[oid]['st'] != 'search': return bot.answer_callback_query(c.id, "Уже забрали!")
    d, _ = get_drv(c.from_user.id)
    if not d or list(d).pop(4) != 1: return bot.answer_callback_query(c.id, "⛔ Вы не одобренный водитель!", show_alert=True)
    lines = (c.message.text or '').splitlines()
    rt = next((x.split(':',1).pop().strip() for x in lines if 'Маршрут:' in x), 'С сайта')
    ph = next((x.split(':',1).pop().strip() for x in lines if 'Тел:' in x), '')
    tn_w = next((x.split(':',1).pop().strip() for x in lines if 'Тариф:' in x), 'Эконом (100 ₽)')
    tc_w = 'comfort' if 'Комфорт' in tn_w else ('courier' if 'Доставка' in tn_w else 'econom')
    orders[oid] = {'oid': oid, 'pid': ADMIN_ID, 'p_plat': 'web', 'p_phone': ph, 'pn': f'Сайт ({ph})',
                   'pm': None, 'fr': rt, 'to': 'По маршруту', 'tn': tn_w, 'base_tn': tn_w, 'tc': tc_w, 'st': 'acc', 'did': c.from_user.id, 'd_plat': 'tg', 'msgs': [], 'max_msgs': []}
    dn = list(d).pop(1)
    bot.edit_message_text(f"🤝 **Заказ с сайта #{oid} забрал {dn}**\n📍 {rt}\n📱 {ph}", chat_id=c.message.chat.id, message_id=c.message.message_id, parse_mode="Markdown")
    notify_passenger(orders[oid], f"🚕 **Машина назначена! (Заказ #{oid})**\n👤 Водитель: **{dn}**\n📍 Едет на: `{rt}`")
    dkb = types.InlineKeyboardMarkup()
    dkb.row(types.InlineKeyboardButton("📍 На месте", callback_data=f"ds_{oid}_arr"), types.InlineKeyboardButton("▶️ Поехали", callback_data=f"ds_{oid}_go"))
    dkb.row(types.InlineKeyboardButton("🏁 Завершить", callback_data=f"ds_{oid}_end"), types.InlineKeyboardButton("❌ Отмена заказа", callback_data=f"dc_{oid}"))
    bot.send_message(c.from_user.id, f"🚘 **Заказ с сайта #{oid}**\n📍 `{rt}`\n📱 Тел клиента: `{ph}`", reply_markup=dkb, parse_mode="Markdown"); o['drv_tg_msg'] = dm.message_id
    bot.answer_callback_query(c.id, "Принято!")

@bot.callback_query_handler(func=lambda c: c.data.startswith("pc_"))
def p_canc(c):
    oid = int(c.data.split("_").pop()); o = orders.get(oid)
    if not o or o['st'] in ('canc', 'done'):
        try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
        except Exception as _pe: print('pub_tg_err:', _pe)
        return bot.answer_callback_query(c.id, "Заказ уже неактивен!")
    o['st'] = 'canc'; save_pax_hist(o, 'canc'); _ntfy_push({'oid': oid, 's': 'canc', 't': 'Заказ отменён водителем'}); push_web(f'o{oid}', {'s': 'canc', 't': 'Заказ отменён водителем'}); _ntfy_push({'oid': oid, 's': 'canc', 't': 'Заказ отменён водителем'}); push_web(f'o{oid}', {'s': 'canc', 't': 'Заказ отменён водителем'})
    notify_passenger(o, f"🚫 **Вы отменили заказ #{oid}.**", edit_tg_kb=types.InlineKeyboardMarkup())
    if o.get('p_plat') == 'tg' and o.get('pm'): bot.send_message(o['pid'], menu_msg(o['pid']), reply_markup=main_kb(o['pid']))
    for cid, mid in o.get('msgs', ()):
        try: bot.edit_message_text(f"🚫 **ЗАКАЗ #{oid} ОТМЕНЁН ПАССАЖИРОМ**", chat_id=cid, message_id=mid, parse_mode="Markdown")
        except Exception as _pe: print('pub_tg_err:', _pe)
    for mo in o.get('max_msgs', ()): 
        try: sync_max_edit(mo, f"🚫 ЗАКАЗ #{oid} ОТМЕНЁН ПАССАЖИРОМ")
        except Exception: pass
    if 'push_drv_feed' in globals(): push_drv_feed()
    if o['did']:
        if o.get('d_plat') == 'max': sync_max_send(o['did'], f"⚠️ Пассажир отменил заказ #{oid}!")
        else: bot.send_message(o['did'], f"⚠️ **Пассажир отменил заказ #{oid}!**", parse_mode="Markdown")
    bot.answer_callback_query(c.id, "Отменено")

@bot.callback_query_handler(func=lambda c: c.data.startswith("take_"))
def d_take(c):
    oid = int(c.data.split("_").pop()); o = orders.get(oid)
    if not o or o['st'] != 'search':
        try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
        except Exception as _pe: print('pub_tg_err:', _pe)
        return bot.answer_callback_query(c.id, "Заказ уже принят или отменён!")
    d, car = get_drv(c.from_user.id)
    if not d or list(d).pop(4) != 1: return bot.answer_callback_query(c.id, "⛔ Вы не водитель!", show_alert=True)
    if any(x.get('did') == c.from_user.id and x.get('st') == 'acc' for x in orders.values()):
        return bot.answer_callback_query(c.id, "⛔ Сначала начните текущий заказ («Поехали»)!", show_alert=True)
    o['st'], o['did'], o['d_plat'] = 'acc', c.from_user.id, 'tg'
    dn = (list(d).pop(1) or 'Водитель').split()[0]
    cs = f"{list(car).pop(1)} {list(car).pop(0)} • `{list(car).pop(2)}`" if car else "Авто уточняется"
    for cid, mid in o.get('msgs', ()):
        try:
            if cid == c.from_user.id: bot.delete_message(cid, mid)
            if cid != c.from_user.id: bot.send_message(cid, f'Заказ #{oid} принят другим водителем')
            else: bot.edit_message_text(f"🔒 **Заказ #{oid} принят другим водителем**", chat_id=cid, message_id=mid, parse_mode="Markdown")
        except Exception as _pe: print('pub_tg_err:', _pe)
    for mo in o.get('max_msgs', ()): sync_max_edit(mo, f'🔒 Заказ #{oid} принят другим водителем')
    dist_txt = ""
    dl = driver_locs.get(f"tg_{c.from_user.id}") or driver_locs.get(c.from_user.id)
    f_pt = yandex_geocode(o['fr'])
    if dl and f_pt:
        r_d = calc_route_info([f"{dl['lat']},{dl['lon']}", o['fr']])
        if r_d: dist_txt = f"\n📏 До подачи: ~{r_d[0]} км ({r_d[1]} мин)"
    kb = types.InlineKeyboardMarkup(row_width=1); kb.add(types.InlineKeyboardButton("💬 Написать водителю", callback_data=f"pchat_{oid}"), types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pc_{oid}"))
    notify_passenger(o, f"🚕 **Машина назначена! (#{oid})**\n🚘 **{cs}**\n👤 Водитель: {dn}{dist_txt}\n📍 Едет на: `{o['fr']}`", edit_tg_kb=kb)
    if o.get('p_plat') == 'web':
        push_web(f"taxi_ns_out_{oid}", {"text": f"🚕 Машина назначена! (#{oid}) 🚘 {cs.replace('`','')} 👤 {dn}", "st": "acc", "lat": dl['lat'] if dl else None, "lon": dl['lon'] if dl else None})
    p_ph = get_pax_phone(o)
    dkb = types.InlineKeyboardMarkup()
    dkb.row(types.InlineKeyboardButton("📍 На месте", callback_data=f"ds_{oid}_arr"), types.InlineKeyboardButton("▶️ Поехали", callback_data=f"ds_{oid}_go"))
    dkb.row(types.InlineKeyboardButton("🏁 Завершить", callback_data=f"ds_{oid}_end"), types.InlineKeyboardButton("❌ Отмена заказа", callback_data=f"dc_{oid}"))
    ri_c = f"\n📏 {o['km']} км • ⏱ ~{o['min']} мин • 💵 {o['pkm']} ₽/км" if o.get('km') else ""
    dm = bot.send_message(o['did'], f"🚘 **Заказ #{oid}**\n💰 **{o['tn']}**{ri_c}\n🟢 `{o['fr']}` ➡️ 🔴 `{o['to']}`\n📱 Тел. клиента: `{p_ph}`", reply_markup=dkb, parse_mode="Markdown"); o['drv_tg_msg'] = dm.message_id
    sync_fleet()
    bot.answer_callback_query(c.id, "Принято!")

def tg_apply_route_chg(m_in, oid, is_stop=False):
    o = orders.get(oid)
    if not o or o.get('st') != 'riding' or not m_in.text: return
    raw_a = m_in.text.strip()
    if is_stop:
        cur_s = [x.strip() for x in str(o['to']).split('->') if x.strip()]
        cur_s.insert(max(0, len(cur_s) - 1), raw_a); new_to = ' -> '.join(cur_s); pts_l = [o['fr']] + cur_s
    else:
        new_to = raw_a; pts_l = [o['fr'], raw_a]
    o['to'] = new_to
    ri = calc_route_info(pts_l)
    km_v, min_v, del_v = ri if ri else (0, 0, 0)
    tc = o.get('tc', 'econom')
    if tc != 'courier' and km_v > 0:
        bp, rk = (225, 35) if tc == 'comfort' else (150, 25)
        tr_add = del_v * (6 if tc == 'comfort' else 5)
        pr = max(bp, round((bp + max(0, km_v - 2) * rk + tr_add) / 5) * 5) + round(o.get('road_wait_fee', 0))
        bn = "Комфорт" if tc == 'comfort' else "Эконом"
        o['tn'] = f"{bn} ({pr} ₽)"
        o['km'], o['min'], o['pkm'] = km_v, min_v, round(pr / km_v)
    if o.get('p_plat') == 'web':
        push_web(f"taxi_ns_out_{oid}", {"text": f"✏️ Маршрут изменён: {o['to']} • {o['tn']}", "st": "riding", "tn": o['tn']})
    notify_passenger(o, f"✏️ Маршрут изменён! (Заказ #{oid})\n🔴 Новый адрес: {o['to']}\n💰 Новая стоимость: {o['tn']}")
    kb = types.InlineKeyboardMarkup()
    kb.row(types.InlineKeyboardButton('➕ Остановка', callback_data=f'ds_{oid}_stop'), types.InlineKeyboardButton('✏️ Конечный адрес', callback_data=f'ds_{oid}_chg')).row(types.InlineKeyboardButton('🗑 Удалить точку', callback_data=f'ddel_{oid}'), types.InlineKeyboardButton('🧭 Яндекс.Навигатор', url=build_ynavi_url(o))).row(types.InlineKeyboardButton('⏸ Ожидание в пути', callback_data=f'ds_{oid}_rwait'))
    kb.add(types.InlineKeyboardButton('🏁 Завершить', callback_data=f'ds_{oid}_end'))
    bot.send_message(m_in.chat.id, f"🚘 Заказ #{oid} (маршрут обновлён)\n💰 {o['tn']}\n🟢 {o['fr']} ➡️ 🔴 {o['to']}\n\n▶️ Статус: В пути", reply_markup=kb)

def send_drv_route_req(o, new_to, new_tn):
    oid = o.get('oid')
    if o.get('d_plat') == 'max':
        sync_max_drv_req(o['did'], oid, new_to, new_tn)
    elif o.get('did'):
        kb = types.InlineKeyboardMarkup()
        kb.row(types.InlineKeyboardButton("✅ Принять маршрут", callback_data=f"dreq_{oid}_ok"), types.InlineKeyboardButton("❌ Отклонить", callback_data=f"dreq_{oid}_no"))
        bot.send_message(o['did'], f"📩 **ЗАПРОС ПАССАЖИРА (Заказ #{oid})**\n🔴 Новый адрес: `{new_to}`\n💰 Новая стоимость: **{new_tn}**", reply_markup=kb, parse_mode="Markdown")

def build_ynavi_url(o):
    pts_adr = [o.get('fr', '')] + [x.strip() for x in str(o.get('to', '')).split('->') if x.strip()]
    coords = []
    for adr in pts_adr:
        try:
            g = geocode_addr(adr) if adr and 'geocode_addr' in globals() else None
            if g and len(g) >= 2: coords.append(f"{g},{g}")
        except Exception: pass
    if coords: return "https://yandex.ru" + "~".join(coords)
    import urllib.parse
    return f"https://yandex.ru{urllib.parse.quote(pts_adr if pts_adr else '')}"

def notify_driver_text(o, msg_txt, with_navi=False):
    did = o.get('did')
    if not did: return
    if o.get('d_plat') == 'max':
        try: import max_bridge; max_bridge.sync_max_send(did, msg_txt)
        except Exception: pass
    else:
        try:
            kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🧭 Яндекс.Навигатор", url=build_ynavi_url(o))) if with_navi else None
            bot.send_message(did, msg_txt, reply_markup=kb)
        except Exception: pass

def apply_instant_pax_del(o, new_to, rem_name):
    o['to'], o['meter_mode'] = new_to, True
    o['tn'] = f"{'Комфорт' if o.get('tc') == 'comfort' else 'Эконом'} (⏱ по счётчику)"
    oid = o['oid']
    if o.get('p_plat') == 'web': push_web(f"o{oid}", {"text": f"🗑 Точка «{rem_name}» удалена • ⏱ Счётчик", "st": o['st'], "tn": o['tn']})
    notify_driver_text(o, f"⚠️ Пассажир удалил остановку «{rem_name}» (Заказ #{oid})\n🔴 Новый маршрут: {new_to}\n⏱ Включён счётчик (по пробегу и времени).", with_navi=True)

@bot.callback_query_handler(func=lambda c: c.data.startswith("pout_"))
def pax_going_out(c):
    oid = int(c.data.split("_").pop()); o = orders.get(oid)
    if not o or o.get('st') != 'arr': return bot.answer_callback_query(c.id, "Уже не актуально")
    bot.answer_callback_query(c.id, "🚶 Сообщили водителю!")
    try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
    except Exception: pass
    notify_driver_text(o, f"🚶 Пассажир выходит к машине! (Заказ #{oid})")

@bot.callback_query_handler(func=lambda c: c.data.startswith("pdel_"))
def pax_del_stop(c):
    parts = c.data.split("_"); oid = int(parts); o = orders.get(oid)
    if not o or o.get('st') not in ('taken', 'arr', 'riding'): return bot.answer_callback_query(c.id, "Уже не актуально")
    stops = [x.strip() for x in str(o.get('to', '')).split('->') if x.strip()]
    if len(stops) <= 1: return bot.answer_callback_query(c.id, "Нет промежуточных остановок", show_alert=True)
    bot.answer_callback_query(c.id)
    if len(parts) == 2:
        kb = types.InlineKeyboardMarkup()
        for idx, st_name in enumerate(stops[:-1]): kb.add(types.InlineKeyboardButton(f"🗑 Убрать: {st_name[:32]}", callback_data=f"pdel_{oid}_{idx}"))
        return bot.send_message(c.message.chat.id, f"Выберите остановку для удаления (#{oid}):", reply_markup=kb)
    del_i = int(parts)
    if 0 <= del_i < len(stops) - 1:
        rem = stops.pop(del_i); new_to = " -> ".join(stops)
        apply_instant_pax_del(o, new_to, rem)
        bot.send_message(c.message.chat.id, f"🗑 Остановка «{rem}» удалена!\n🔴 Маршрут: {new_to}\n⏱ Включён счётчик (по пробегу и времени).")

@bot.callback_query_handler(func=lambda c: c.data.startswith("ddel_"))
def drv_del_stop(c):
    parts = c.data.split("_"); oid = int(parts); o = orders.get(oid)
    if not o or o.get('st') not in ('taken', 'arr', 'riding'): return bot.answer_callback_query(c.id, "Уже не актуально")
    stops = [x.strip() for x in str(o.get('to', '')).split('->') if x.strip()]
    if len(stops) <= 1: return bot.answer_callback_query(c.id, "Нет промежуточных остановок", show_alert=True)
    bot.answer_callback_query(c.id)
    if len(parts) == 2:
        kb = types.InlineKeyboardMarkup()
        for idx, st_name in enumerate(stops[:-1]): kb.add(types.InlineKeyboardButton(f"🗑 Убрать: {st_name[:32]}", callback_data=f"ddel_{oid}_{idx}"))
        return bot.send_message(c.message.chat.id, f"Выберите остановку для удаления (#{oid}):", reply_markup=kb)
    del_i = int(parts)
    if 0 <= del_i < len(stops) - 1:
        rem = stops.pop(del_i); o['to'] = " -> ".join(stops)
        if not o.get('meter_mode'):
            ri = calc_route_info([o['fr']] + stops); km_v, _, del_v = ri if ri else (0, 0, 0); tc = o.get('tc', 'econom')
            if tc != 'courier' and km_v > 0:
                bp, rk = (225, 35) if tc == 'comfort' else (150, 25)
                pr = max(bp, round((bp + max(0, km_v - 2) * rk + del_v * (6 if tc == 'comfort' else 5)) / 5) * 5) + round(o.get('road_wait_fee', 0))
                o['tn'] = f"{'Комфорт' if tc == 'comfort' else 'Эконом'} ({pr} ₽)"
        bot.send_message(c.message.chat.id, f"✅ Точка «{rem}» удалена!\n🔴 Новый маршрут: {o['to']}\n💰 Стоимость: {o['tn']}")
        if o.get('p_plat') == 'web': push_web(f"o{oid}", {"text": f"🗑 Точка удалена: {o['to']} • {o['tn']}", "st": o['st'], "tn": o['tn']})
        notify_passenger(o, f"🗑 Остановка «{rem}» удалена (Заказ #{oid})\n🔴 Маршрут: {o['to']}\n💰 Стоимость: {o['tn']}")

@bot.callback_query_handler(func=lambda c: c.data.startswith("pstop_"))
def pax_req_stop(c):
    oid = int(c.data.split("_").pop()); o = orders.get(oid)
    if not o or o.get('st') not in ('taken', 'arr', 'riding'): return bot.answer_callback_query(c.id, "Доступно только в пути!", show_alert=True)
    bot.answer_callback_query(c.id)
    ms = bot.send_message(c.message.chat.id, f"➕ Введите адрес остановки (заезда) для заказа #{oid}:")
    bot.register_next_step_handler(ms, lambda m_in: tg_pax_req_step(m_in, oid, is_stop=True))

@bot.callback_query_handler(func=lambda c: c.data.startswith("preq_"))
def pax_req_chg(c):
    oid = int(c.data.split("_").pop()); o = orders.get(oid)
    if not o or o.get('st') not in ('taken', 'arr', 'riding'):
        return bot.answer_callback_query(c.id, "Изменить маршрут можно только в пути!", show_alert=True)
    bot.answer_callback_query(c.id)
    ms = bot.send_message(c.message.chat.id, f"✏️ Введите новый конечный адрес для заказа #{oid}:")
    bot.register_next_step_handler(ms, lambda m_in: tg_pax_req_step(m_in, oid))

def tg_pax_req_step(m_in, oid, is_stop=False):
    o = orders.get(oid)
    if not o or o.get('st') != 'riding' or not m_in.text: return
    raw_a = m_in.text.strip()
    if is_stop:
        cur_s = [x.strip() for x in str(o['to']).split('->') if x.strip()]
        cur_s.insert(max(0, len(cur_s) - 1), raw_a); new_to = ' -> '.join(cur_s); pts_l = [o['fr']] + cur_s
    else:
        new_to = raw_a; pts_l = [o['fr'], raw_a]
    ri = calc_route_info(pts_l)
    km_v, min_v, del_v = ri if ri else (0, 0, 0)
    tc = o.get('tc', 'econom')
    new_tn = o['tn']
    if tc != 'courier' and km_v > 0:
        bp, rk = (225, 35) if tc == 'comfort' else (150, 25)
        tr_add = del_v * (6 if tc == 'comfort' else 5)
        pr = max(bp, round((bp + max(0, km_v - 2) * rk + tr_add) / 5) * 5) + round(o.get('road_wait_fee', 0))
        bn = "Комфорт" if tc == 'comfort' else "Эконом"
        new_tn = f"{bn} ({pr} ₽)"
    o['req_route'] = {'to': new_to, 'tn': new_tn, 'km': km_v, 'min': min_v}
    _rq_m = bot.send_message(m_in.chat.id, f"⏳ Запрос на смену маршрута отправлен водителю!\n🔴 Новый адрес: `{new_to}`\n💰 Расчётная стоимость: **{new_tn}**", parse_mode="Markdown")
    o.setdefault('pax_tg_msgs', []).append(_rq_m.message_id)
    send_drv_route_req(o, new_to, new_tn)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dreq_"))
def drv_req_ans(c):
    pts = c.data.split("_"); ans, oid = pts.pop(), int(pts.pop()); o = orders.get(oid)
    try: bot.delete_message(c.message.chat.id, c.message.message_id)
    except Exception: pass
    if not o or o.get('st') not in ('taken', 'arr', 'riding'): return bot.answer_callback_query(c.id, "Заказ уже не в пути")
    rq = o.pop('req_route', None)
    if ans == "ok" and rq:
        o['to'], o['tn'] = rq['to'], rq['tn']
        if rq.get('km'): o['km'], o['min'], o['pkm'] = rq['km'], rq['min'], round(parse_fare(rq['tn']) / rq['km'])
        notify_passenger(o, f"✅ Водитель подтвердил новый маршрут! (Заказ #{oid})\n🔴 Куда: {o['to']}\n💰 Новая стоимость: {o['tn']}")
        kb = types.InlineKeyboardMarkup()
        kb.row(types.InlineKeyboardButton('➕ Остановка', callback_data=f'ds_{oid}_stop'), types.InlineKeyboardButton('✏️ Конечный адрес', callback_data=f'ds_{oid}_chg')).row(types.InlineKeyboardButton('🗑 Удалить точку', callback_data=f'ddel_{oid}'), types.InlineKeyboardButton('🧭 Яндекс.Навигатор', url=build_ynavi_url(o))).row(types.InlineKeyboardButton('⏸ Ожидание в пути', callback_data=f'ds_{oid}_rwait'))
        kb.add(types.InlineKeyboardButton('🏁 Завершить', callback_data=f'ds_{oid}_end'))
        bot.send_message(c.message.chat.id, f"🚘 Заказ #{oid} (маршрут обновлён)\n💰 {o['tn']}\n🟢 {o['fr']} ➡️ 🔴 {o['to']}\n\n▶️ Статус: В пути", reply_markup=kb)
        bot.answer_callback_query(c.id, "Маршрут обновлён!")
    else:
        notify_passenger(o, f"❌ Водитель отклонил изменение маршрута по заказу #{oid}. Едем по прежнему адресу.")
        bot.answer_callback_query(c.id, "Отклонено")

@bot.callback_query_handler(func=lambda c: c.data.startswith("ds_"))
def d_stat(c):
    pts = c.data.split("_"); act, oid = pts.pop(), int(pts.pop()); o = orders.get(oid)
    if not o or o['st'] not in ('acc', 'riding') or o.get('did') != c.from_user.id or o.get('d_plat') != 'tg':
        try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
        except Exception as _pe: print('pub_tg_err:', _pe)
        return bot.answer_callback_query(c.id, "Заказ уже неактивен или отменён!", show_alert=True)
    if act == 'arr':
        try: bot.answer_callback_query(c.id, "📍 Статус: На месте")
        except Exception: pass
        start_wait_timer(oid)
        o['arr_ts'] = int(time.time())
        if o.get('p_plat') == 'web': push_web(f'taxi_ns_out_{oid}', {'text': 'Водитель на месте! Ожидаем вас', 'st': 'arr', 'arr_ts': o['arr_ts'], 'free_m': 3 if o.get('tc')=='comfort' else 2, 'rate': 6 if o.get('tc')=='comfort' else 5})
        fm = 3 if o.get('tc') == 'comfort' else 2
        rt = 6 if o.get('tc') == 'comfort' else 5
        akb = types.InlineKeyboardMarkup()
        akb.row(types.InlineKeyboardButton("▶️ Поехали", callback_data=f"ds_{oid}_go"), types.InlineKeyboardButton("❌ Отмена", callback_data=f"dc_{oid}"))
        try: bot.delete_message(c.message.chat.id, c.message.message_id)
        except Exception: pass
        bot.send_message(c.message.chat.id, f"🚘 Заказ #{oid}\n💰 {o['tn']}\n🟢 {o['fr']} ➡️ 🔴 {o['to']}\n\n📍 Статус: На месте (бесплатно {fm} мин, далее {rt} ₽/мин)", reply_markup=akb)
        if o.get('p_plat') == 'web':
            push_web(f"taxi_ns_out_{oid}", {"text": f"📍 Водитель на месте! Бесплатно {fm} мин, далее {rt} ₽/мин", "st": "arr", "arr_ts": int(o['arr_ts']), "free_m": fm, "rate": rt})
        notify_passenger(o, f"📍 Водитель на месте! (#{oid})\n⏳ Бесплатное ожидание: {fm} мин (далее {rt} ₽/мин)")
    elif act == 'go':
        o['st'] = 'riding'
        for _pm in o.get('pax_max_msgs', ()):
            sync_max_edit(_pm, None)
        o['pax_max_msgs'] = []
        try: bot.edit_message_text((c.message.text or "") + "\n\n▶️ **Статус: В пути (клиент в машине)**", chat_id=c.message.chat.id, message_id=c.message.message_id, reply_markup=types.InlineKeyboardMarkup().row(types.InlineKeyboardButton('➕ Остановка', callback_data=f'ds_{oid}_stop'), types.InlineKeyboardButton('✏️ Конечный адрес', callback_data=f'ds_{oid}_chg')).row(types.InlineKeyboardButton('🗑 Удалить точку', callback_data=f'ddel_{oid}'), types.InlineKeyboardButton('🧭 Яндекс.Навигатор', url=build_ynavi_url(o))).row(types.InlineKeyboardButton('⏸ Ожидание в пути', callback_data=f'ds_{oid}_rwait')).add(types.InlineKeyboardButton('🏁 Завершить', callback_data=f'ds_{oid}_end')), parse_mode="Markdown")
        except Exception as _pe: print('pub_tg_err:', _pe)
        if o.get('p_plat') == 'web':
            push_web(f"taxi_ns_out_{oid}", {"text": f"▶️ Поехали! Едем на {o['to']}", "st": "riding"})
        pm_w, wf = calc_wait_fee(o)
        o['arr_ts'] = None
        w_txt = ""
        if wf > 0:
            old_p = parse_fare(o.get('tn', ''))
            new_p = round(old_p + wf)
            base_t = o['tn'].split(' (') if '(' in o['tn'] else o['tn']
            o['tn'] = f"{base_t} ({new_p} ₽)"
            w_txt = f"\n⏳ Ожидание ({pm_w} мин): **+{wf} ₽** → Итого: **{new_p} ₽**"
            try: bot.send_message(o['did'], f"💰 Учтено платное ожидание по заказу **#{oid}**: +{wf} ₽.\nНовая сумма: **{o['tn']}**", parse_mode="Markdown")
            except Exception as _pe: print('pub_tg_err:', _pe)
        if o.get('p_plat') == 'web':
            push_web(f"taxi_ns_out_{oid}", {"text": f"▶️ Поехали! {o['tn']}", "st": "riding", "tn": o['tn']})
        ekb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✏️ Изменить маршрут", callback_data=f"pe_{oid}"))
        notify_passenger(o, f"▶️ **Поехали!** Едем на `{o['to']}`.{w_txt}", edit_tg_kb=ekb)
        for _tmid in o.get('pax_tg_msgs', ()):
            try: bot.delete_message(o['pid'], _tmid)
            except Exception: pass
        o['pax_tg_msgs'] = []
        if o.get('p_plat') == 'tg' and o.get('pm'): bot.send_message(o['pid'], menu_msg(o['pid']), reply_markup=main_kb(o['pid']))
    elif act == 'stop':
        ms = bot.send_message(c.message.chat.id, f"➕ Введите адрес остановки (заезда) для заказа #{oid}:")
        bot.register_next_step_handler(ms, lambda m_in: tg_apply_route_chg(m_in, oid, is_stop=True))
    elif act == 'chg':
        ms = bot.send_message(c.message.chat.id, f"✏️ Введите новый конечный адрес для заказа #{oid}:")
        bot.register_next_step_handler(ms, lambda m_in: tg_apply_route_chg(m_in, oid))
    elif act == 'rwait':
        rt = 6 if o.get('tc') == 'comfort' else 5
        if not o.get('road_wait_ts'):
            o['road_wait_ts'] = time.time()
            w_lbl = '▶️ Продолжить путь'
            st_line = f"⏸ Статус: Ожидание в пути ({rt} ₽/мин)"
            notify_passenger(o, f"⏸ Включено ожидание в пути (Заказ #{oid}) — {rt} ₽/мин")
        else:
            mins = max(1, round((time.time() - o['road_wait_ts']) / 60))
            add_f = mins * rt
            o['road_wait_ts'] = None
            o['road_wait_fee'] = o.get('road_wait_fee', 0) + add_f
            np = round(parse_fare(o.get('tn', '')) + add_f)
            bt = o['tn'].split(' (').pop(0) if '(' in o['tn'] else o['tn']
            o['tn'] = f"{bt} ({np} ₽)"
            w_lbl = '⏸ Ожидание в пути'
            st_line = f"▶️ Статус: В пути (+{mins} мин ожидания = +{add_f} ₽)"
            notify_passenger(o, f"▶️ Поездка продолжена (Заказ #{oid})\n⏳ Ожидание в пути ({mins} мин): +{add_f} ₽\n💰 Итого: {o['tn']}")
        kb = types.InlineKeyboardMarkup()
        kb.row(types.InlineKeyboardButton('➕ Остановка', callback_data=f'ds_{oid}_stop'), types.InlineKeyboardButton('✏️ Конечный адрес', callback_data=f'ds_{oid}_chg')).row(types.InlineKeyboardButton('🗑 Удалить точку', callback_data=f'ddel_{oid}'), types.InlineKeyboardButton('🧭 Яндекс.Навигатор', url=build_ynavi_url(o))).row(types.InlineKeyboardButton(w_lbl, callback_data=f'ds_{oid}_rwait'))
        kb.add(types.InlineKeyboardButton('🏁 Завершить', callback_data=f'ds_{oid}_end'))
        try: bot.edit_message_text(f"🚘 Заказ #{oid}\n💰 {o['tn']}\n🟢 {o['fr']} ➡️ 🔴 {o['to']}\n\n{st_line}", chat_id=c.message.chat.id, message_id=c.message.message_id, reply_markup=kb)
        except Exception: pass
    elif act == 'end':
        if o.get('meter_mode'):
            st_ts = o.get('ride_start_ts') or int(time.time())
            mins_f = max(1, round((time.time() - st_ts) / 60))
            pts_f = [o['fr']] + [x.strip() for x in str(o.get('to', '')).split('->') if x.strip()]
            ri_f = calc_route_info(pts_f)
            km_f = ri_f if ri_f and ri_f > 0 else float(o.get('km') or 2.0)
            tc_f = o.get('tc', 'econom')
            bp_f, rk_f, tm_f = (225, 35, 6) if tc_f == 'comfort' else (150, 25, 5)
            raw_f = bp_f + max(0, km_f - 2) * rk_f + mins_f * tm_f + round(o.get('road_wait_fee', 0)) + round(o.get('wait_fee', 0))
            pr_f = max(bp_f, round(raw_f / 5) * 5)
            o['tn'] = f"{'Комфорт' if tc_f == 'comfort' else 'Эконом'} ({pr_f} ₽ • счётчик: {round(km_f, 1)} км, {mins_f} мин)"
        if o.get('p_plat') == 'web':
            push_web(f"taxi_ns_out_{oid}", {"text": f"🏁 Поездка завершена! {o['tn']}", "st": "done"})
        if o.get('road_wait_ts'):
            rt = 6 if o.get('tc') == 'comfort' else 5
            mins = max(1, round((time.time() - o['road_wait_ts']) / 60))
            add_f = mins * rt
            o['road_wait_ts'] = None
            np = round(parse_fare(o.get('tn', '')) + add_f)
            bt = o['tn'].split(' (').pop(0) if '(' in o['tn'] else o['tn']
            o['tn'] = f"{bt} ({np} ₽)" 
        o['st'] = 'done'
        if o.get('p_plat') == 'web': push_web(f'taxi_ns_out_{oid}', {'text': f'Поездка завершена! {o["tn"]}', 'st': 'done'})
        try: bot.delete_message(c.message.chat.id, c.message.message_id)
        except Exception: pass
        for _pm in o.get('pax_max_msgs', ()):
            sync_max_edit(_pm, None)
        o['pax_max_msgs'] = []
        if o.get('p_plat') == 'max':
            sync_max_finish(o['pid'], f"🏁 Вы приехали! (Заказ #{oid})\n💰 Итого: {o['tn']}\nСпасибо за поездку!")
        elif o.get('p_plat') == 'tg' and o.get('pm'):
            try: bot.delete_message(o['pid'], o['pm'])
            except Exception: pass
            bot.send_message(o['pid'], f"🏁 **Вы приехали! (Заказ #{oid})**\n💰 Итого: {o['tn']}\nСпасибо за поездку!", parse_mode="Markdown")
            bot.send_message(o['pid'], menu_msg(o['pid']), reply_markup=main_kb(o['pid']))
        bot.send_message(c.message.chat.id, f"🏁 **Заказ #{oid} завершён!**\n💰 Итого: {o['tn']}\n\n" + menu_msg(c.from_user.id), reply_markup=main_kb(c.from_user.id), parse_mode="Markdown")
        sync_fleet()
        log_driver_trip(o, c.from_user.id, 'tg', 'done'); save_pax_hist(o, 'done')
        fare_v = parse_fare(o.get('tn', ''))
        bot.edit_message_text(f"🏁 **Заказ #{oid} завершён!**\n💰 Получено за заказ: **{fare_v:.0f} ₽**", chat_id=c.message.chat.id, message_id=c.message.message_id, parse_mode="Markdown")
        notify_passenger(o, f"🏁 **Вы приехали! (#{oid})** Спасибо за поездку!", edit_tg_kb=types.InlineKeyboardMarkup())
        if o.get('p_plat') == 'max':
            sync_max_finish(o['pid'], f"🏁 Вы приехали! (Заказ #{oid})\n💰 Итого: {o['tn']}\nСпасибо за поездку!")
        elif o.get('p_plat') == 'tg' and o.get('pm'): bot.send_message(o['pid'], menu_msg(o['pid']), reply_markup=main_kb(o['pid']))
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dc_"))
def d_canc(c):
    oid = int(c.data.split("_").pop()); o = orders.get(oid)
    if not o or o['st'] not in ('acc', 'riding') or o.get('did') != c.from_user.id or o.get('d_plat') != 'tg':
        try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
        except Exception as _pe: print('pub_tg_err:', _pe)
        return bot.answer_callback_query(c.id, "Заказ уже неактивен!")
    log_driver_trip(o, c.from_user.id, 'tg', 'canc')
    o['st'], o['did'], o['d_plat'], o['pub_done'], o['msgs'], o['max_msgs'] = 'search', None, None, False, [], []
    bot.edit_message_text(f"❌ **Заказ #{oid} возвращён в эфир.**", chat_id=c.message.chat.id, message_id=c.message.message_id, parse_mode="Markdown")
    kb = types.InlineKeyboardMarkup(row_width=1); kb.add(types.InlineKeyboardButton("💬 Написать водителю", callback_data=f"pchat_{oid}"), types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pc_{oid}"))
    notify_passenger(o, f"⚠️ **Водитель отменил заказ #{oid}.**\n⏳ Ищем другую машину...", edit_tg_kb=kb)
    save_pax_hist(orders[oid]); pub_order(oid); bot.answer_callback_query(c.id, "В эфире")

start_max_loop(MAX_TOKEN, dbc, get_drv, orders, bot, ADMIN_ID, next_oid, pub_order, notify_passenger, online_cars_count)

sync_fleet()

import threading as _th, time as _tm, os as _os, sys as _sys
def _auto_restart_watch():
    flg = _os.path.expanduser("~/restart.flag")
    while True:
        _tm.sleep(1.5)
        if _os.path.exists(flg):
            try: _os.remove(flg)
            except Exception: pass
            _os.execv(_sys.executable, [_sys.executable] + _sys.argv)
_th.Thread(target=_auto_restart_watch, daemon=True).start()

if __name__ == "__main__":
    sync_fleet()
    print("Бот запущен...")
    import broadcast_ext, admin_ext
broadcast_ext.init_bc(bot, ADMIN_ID, sync_max_send)
admin_ext.init_admin(bot, ADMIN_ID, orders, sync_fleet)

@bot.message_handler(content_types=['contact'])
def _sy_otp_contact(m):
    try:
        import re as _re, sqlite3 as _sq, time as _tm
        c_obj = getattr(m, 'contact', None)
        raw_ph = getattr(c_obj, 'phone_number', '') if c_obj else ''
        d = _re.sub(r'\D+', '', str(raw_ph))
        if len(d) == 11 and d[0] in ('7', '8'): d = '7' + d[1:]
        elif len(d) == 10 and d[0] == '9': d = '7' + d
        if len(d) == 11:
            con = _sq.connect('/opt/taxi/web/taxi.db')
            con.execute('CREATE TABLE IF NOT EXISTS tg_users (phone TEXT PRIMARY KEY, chat_id TEXT, source TEXT)')
            con.execute('REPLACE INTO tg_users (phone, chat_id, source) VALUES (?, ?, ?)', (d, str(m.chat.id), 'tg'))
            row = con.execute('SELECT code, exp FROM auth_codes WHERE phone=?', (d,)).fetchone()
            con.commit()
            con.close()
            if row and int(_tm.time()) <= row[1]:
                bot.send_message(m.chat.id, f'✅ Номер +{d} подтверждён!\n🔐 Ваш код входа: {row[0]}')
            else:
                bot.send_message(m.chat.id, f'✅ Номер +{d} привязан. Нажмите «Войти» на сайте, чтобы получить код.')
    except Exception:
        pass


import smart_order_ext as _soe
_tg_smart_drafts = {}

def _tg_calc_price(fr, to):
    try:
        import max_bridge as _mb
        _, _, _, p_ec, _ = _mb.calc_max_prices([fr, to])
        return int(p_ec or 150)
    except Exception:
        return 150

def _tg_handle_smart_text(m, raw_txt):
    uid = m.chat.id
    if not raw_txt: return False
    dr = _tg_smart_drafts.get(uid)
    if dr and dr.get('wait_to'):
        pr_new, to_clean = _soe.extract_price(raw_txt)
        to_clean = re.sub(r'^(?:до|на|в|во|к|по адресу)\s+', '', to_clean, flags=re.I).strip(' ,.-')
        if len(to_clean) < 2: return False
        fr = dr['fr']
        pr = pr_new if pr_new else (dr.get('price') or _tg_calc_price(fr, to_clean))
        _tg_smart_drafts[uid] = {'fr': fr, 'to': to_clean, 'price': pr}
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(f"✅ Вызвать за {pr} ₽", callback_data="smart_go"))
        kb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="smart_cancel"))
        bot.send_message(uid, f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to_clean}\n💰 Стоимость: {pr} ₽", reply_markup=kb)
        return True

    parsed = _soe.parse_trip_phrase(raw_txt)
    if not parsed: return False
    if parsed.get('single'):
        _tg_smart_drafts[uid] = {'fr': parsed['fr'], 'price': parsed.get('price'), 'wait_to': True}
        bot.send_message(uid, f"🟢 Адрес подачи: {parsed['fr']}\n🔴 Куда поедем? (напишите или скажите голосом, можно сразу с вашей ценой)")
        return True

    fr, to = parsed['fr'], parsed['to']
    pr = parsed['price'] if parsed.get('price') else _tg_calc_price(fr, to)
    _tg_smart_drafts[uid] = {'fr': fr, 'to': to, 'price': pr}
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"✅ Вызвать за {pr} ₽", callback_data="smart_go"))
    kb.add(types.InlineKeyboardButton("❌ Отмена", callback_data="smart_cancel"))
    bot.send_message(uid, f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to}\n💰 Стоимость: {pr} ₽", reply_markup=kb)
    return True


@bot.message_handler(content_types=['text'], func=lambda m: bool(getattr(m, 'text', None)) and not m.text.startswith('/') and not m.text.startswith(('🔄','📍','🗺','🚕','🚘','🟢','🔴','📣','⚙','❌','✅')))
def _tg_free_text_order(m):
    if _tg_handle_smart_text(m, m.text.strip()):
        return

@bot.message_handler(content_types=['voice'])
def _tg_voice_order(m):
    try:
        bot.send_chat_action(m.chat.id, 'typing')
        fi = bot.get_file(m.voice.file_id)
        txt = _soe.speech_to_text(bot.download_file(fi.file_path))
        if not txt:
            bot.send_message(m.chat.id, "⚠️ Не удалось разобрать голосовое сообщение. Повторите чётче или напишите текстом.")
            return
        bot.send_message(m.chat.id, f"🎙 Распознано: «{txt}»")
        if not _tg_handle_smart_text(m, txt):
            bot.send_message(m.chat.id, "Укажите маршрут в формате: «Откуда — Куда» (например: с Ленина 10 до Карла Маркса 5 за 200).")
    except Exception:
        bot.send_message(m.chat.id, "⚠️ Ошибка обработки голосового сообщения.")

@bot.callback_query_handler(func=lambda c: c.data in ('smart_go', 'smart_cancel'))
def _tg_smart_cb(c):
    uid = c.message.chat.id
    if c.data == 'smart_cancel':
        _tg_smart_drafts.pop(uid, None)
        bot.edit_message_text("❌ Заявка отменена.", uid, c.message.message_id)
        return
    dr = _tg_smart_drafts.pop(uid, None)
    if not dr or not dr.get('fr') or not dr.get('to'):
        bot.answer_callback_query(c.id, "Черновик устарел, введите маршрут заново")
        return
    con = dbc()
    prow = con.execute("SELECT phone FROM passengers WHERE uid=? AND msgr='tg'", (uid,)).fetchone()
    con.close()
    ph = re.sub(r"\D", "", str(prow[0] if (prow and prow[0]) else ""))
    if len(ph) < 10:
        ckb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True).add(types.KeyboardButton("📱 Подтвердить номер телефона", request_contact=True))
        return bot.send_message(uid, "🔒 Для заказа подтвердите номер телефона кнопкой ниже:", reply_markup=ckb)
    oid = next_oid()
    pr = int(dr['price'])
    orders[oid] = {
        "pid": uid, "p_plat": "tg", "pn": c.from_user.first_name or "Пассажир",
        "pm": ph, "fr": dr['fr'], "to": dr['to'], "tn": "Эконом", "tc": "econom",
        "km": 0, "min": 0, "min_v": 0, "pkm": 0, "pr": pr, "price": pr,
        "st": "search", "did": None, "msgs": [], "max_msgs": {}
    }
    bot.edit_message_text(f"✅ Заказ #{oid} оформлен!\n🟢 {dr['fr']} → 🔴 {dr['to']} ({pr} ₽)\n⏳ Ищем машину...", uid, c.message.message_id)
    pub_order(oid)

try:
    bot.remove_webhook()
except Exception:
    pass
# ns_global_ev_hook
_orig_proc = bot.process_new_updates
def _logged_proc(updates):
    for u in updates:
        try:
            if u.message and u.message.chat and u.message.chat.id != 1304496435:
                fn = (u.message.from_user.first_name or "") + (" @" + u.message.from_user.username if u.message.from_user and u.message.from_user.username else "")
                events_ext.log_event("tg", u.message.chat.id, fn.strip(), f"Сообщение/команда: {u.message.text or '[контакт/медиа]'}")
            elif u.callback_query and u.callback_query.from_user and u.callback_query.from_user.id != 1304496435:
                fn = (u.callback_query.from_user.first_name or "") + (" @" + u.callback_query.from_user.username if u.callback_query.from_user.username else "")
                events_ext.log_event("tg", u.callback_query.from_user.id, fn.strip(), f"Кнопка: {u.callback_query.data}")
        except Exception:
            pass
    return _orig_proc(updates)
bot.process_new_updates = _logged_proc

bot.infinity_polling(allowed_updates=["message", "callback_query"])
web_ext.init_ext(bot, orders, get_drv, yandex_geocode, calc_route_info, calc_fare_new, notify_passenger, save_pax_hist, push_web, _ntfy_push, ADMIN_ID)




def _poll_ntfy_in():
    import json, time, urllib.request
    u = "".join(["https://", "ntfy.", "sh", "/taxi_ns_in_820252/json?poll=1&since=5m"])
    seen = set()
    while True:
        try:
            txt = urllib.request.urlopen(u, timeout=8).read().decode("utf-8", "replace")
            for line in txt.splitlines():
                if not line.strip():
                    continue
                ev = json.loads(line)
                mid = ev.get("id")
                if mid in seen:
                    continue
                seen.add(mid)
                msg = ev.get("message", "")
                if not msg.startswith("{"):
                    continue
                d = json.loads(msg)
                if d.get("act") == "new" and d.get("fr") and d.get("to"):
                    oid = int(d.get("oid") or 0)
                    if oid and oid not in orders:
                        tc = str(d.get("tc") or "econom")
                        pr = int(float(d.get("p") or 150))
                        base_n = "Комфорт" if tc == "comfort" else ("Курьер" if tc in ("courier", "delivery") else "Эконом")
                        orders[oid] = {
                            "oid": oid, "pid": ADMIN_ID, "p_plat": "web",
                            "p_phone": str(d.get("ph") or ""),
                            "pn": f"Сайт ({d.get('ph') or 'клиент'})",
                            "pa": None, "fr": str(d["fr"]), "to": str(d["to"]),
                            "tn": f"{base_n} ({pr} ₽)", "tc": tc, "p": pr,
                            "km": float(d.get("km") or 0), "min": float(d.get("min") or 0),
                            "lat1": float(d.get("lat1") or d.get("lat") or 0),
                            "lon1": float(d.get("lon1") or d.get("lon") or 0),
                            "lat2": d.get("lat2"), "lon2": d.get("lon2"),
                            "st": "search", "did": None, "msgs": [], "max_msgs": [],
                        }
                        try: save_pax_hist(orders[oid])
                        except Exception: pass
                        try: pub_order(oid)
                        except Exception: pass
                        try: push_feed()
                        except Exception: pass
        except Exception:
            pass
        time.sleep(2)

threading.Thread(target=_poll_ntfy_in, daemon=True).start()
