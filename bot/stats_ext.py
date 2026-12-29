import sqlite3, time, glob, gzip, datetime

DB = "/opt/taxi/web/taxi.db"
ADMIN_ID = 1304496435

def _nginx_stats():
    today_s = datetime.datetime.now().strftime("%d/%b/%Y")
    pax_apk, drv_apk, site_all, site_today, drv_web = set(), set(), set(), set(), set()
    for fn in sorted(glob.glob("/var/log/nginx/access.log*")):
        try:
            f = gzip.open(fn, "rt", errors="ignore") if fn.endswith(".gz") else open(fn, "r", errors="ignore")
            for ln in f:
                p = ln.split()
                if len(p) < 9: continue
                ip, dt, req, st = p[0], p[3], p[6], p[8]
                if st not in ("200", "206", "304"): continue
                if req.startswith("/sever-yug.apk"): pax_apk.add(ip)
                elif req.startswith("/sever-yug-driver.apk"): drv_apk.add(ip)
                elif req in ("/", "/index.html") or req.startswith("/?"):
                    site_all.add(ip)
                    if today_s in dt: site_today.add(ip)
                elif req.startswith("/driver.html"):
                    drv_web.add(ip)
            f.close()
        except Exception:
            pass
    return len(pax_apk), len(drv_apk), len(site_today), len(site_all), len(drv_web)

def send_stats(bot):
    c = sqlite3.connect(DB)
    cols = [r[1] for r in c.execute("PRAGMA table_info(passengers)").fetchall()]
    tcol = next((x for x in ("ts", "created_at", "reg_ts", "dt") if x in cols), None)
    tot = dict(c.execute("SELECT COALESCE(msgr, \"tg\"), COUNT(DISTINCT uid) FROM passengers GROUP BY COALESCE(msgr, \"tg\")").fetchall())
    ph = dict(c.execute("SELECT COALESCE(msgr, \"tg\"), COUNT(DISTINCT uid) FROM passengers WHERE length(COALESCE(phone, \"\"))>=10 GROUP BY COALESCE(msgr, \"tg\")").fetchall())
    has_tgu = c.execute("SELECT name FROM sqlite_master WHERE type=\"table\" AND name=\"tg_users\"").fetchone()
    tg_u = c.execute("SELECT COUNT(DISTINCT chat_id) FROM tg_users").fetchone()[0] if has_tgu else 0
    drv_all = c.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
    drv_on = c.execute("SELECT COUNT(*) FROM drivers WHERE on_line=1").fetchone()[0]
    trips = c.execute("SELECT COUNT(*) FROM trip_history WHERE st=\"done\"").fetchone()[0]
    now = int(time.time())
    d1 = ""
    if tcol:
        n1 = c.execute(f"SELECT COUNT(DISTINCT uid) FROM passengers WHERE CAST({tcol} AS INTEGER) >= ?", (now - 86400,)).fetchone()[0]
        n7 = c.execute(f"SELECT COUNT(DISTINCT uid) FROM passengers WHERE CAST({tcol} AS INTEGER) >= ?", (now - 7*86400,)).fetchone()[0]
        d1 = f"\n📈 За 24 часа: <b>+{n1}</b> | За 7 дней: <b>+{n7}</b>"
    c.close()
    tg_cnt = max(tot.get("tg", 0), tg_u)
    tg_ph = ph.get("tg", 0)
    mx_cnt = tot.get("max", 0)
    mx_ph = ph.get("max", 0)
    pa, da, st_t, st_a, dw = _nginx_stats()
    txt = (
        f"📊 <b>Статистика «Север-Юг»</b>\n\n"
        f"✈️ <b>Telegram:</b> {tg_cnt} чел. (с тел: {tg_ph})\n"
        f"💬 <b>MAX:</b> {mx_cnt} чел. (с тел: {mx_ph})"
        f"{d1}\n\n"
        f"🌐 <b>Сайт (уник. IP):</b> сегодня <b>{st_t}</b> / всего <b>{st_a}</b>\n"
        f"📲 <b>Скачивания APK (уник. IP):</b>\n"
        f"• Пассажирское: <b>{pa}</b>\n"
        f"• Водительское: <b>{da}</b> (веб-кабинет: {dw})\n\n"
        f"🚘 <b>Водители:</b> {drv_all} (на линии: {drv_on})\n"
        f"🏁 <b>Выполнено поездок:</b> {trips}"
    )
    bot.send_message(ADMIN_ID, txt, parse_mode="HTML")
