import sqlite3, time, glob, gzip, datetime, html
from telebot import types

DB = "/opt/taxi/web/taxi.db"
ADMIN_ID = 1304496435

def _nginx_stats():
    now_dt = datetime.datetime.now()
    today_s = now_dt.strftime("%d/%b/%Y")
    yest_s = (now_dt - datetime.timedelta(days=1)).strftime("%d/%b/%Y")
    pax_apk, drv_apk, pax_apk_t, drv_apk_t = set(), set(), set(), set()
    pax_apk_tot = drv_apk_tot = 0
    site_all, site_today, site_yest, drv_web = set(), set(), set(), set()
    files = sorted(glob.glob("/var/log/nginx/access.log*"))
    my_ips = set()
    for fn in files:
        try:
            f = gzip.open(fn, "rt", errors="ignore") if fn.endswith(".gz") else open(fn, "r", errors="ignore")
            for ln in f:
                if "Infinix X6833B" in ln or "ums512_1h10_Natv" in ln:
                    p = ln.split()
                    if p: my_ips.add(p[0])
            f.close()
        except Exception:
            pass
    for fn in files:
        try:
            f = gzip.open(fn, "rt", errors="ignore") if fn.endswith(".gz") else open(fn, "r", errors="ignore")
            for ln in f:
                p = ln.split()
                if len(p) < 9: continue
                ip, dt, req, st = p[0], p[3], p[6], p[8]
                if st not in ("200", "206", "304"): continue
                if "\"-\"" in ln or "Mozilla/5.0\"" in ln or ip in my_ips or any(k in ln.lower() for k in ("infinix x6833b", "ums512_1h10_natv", "bot", "crawl", "spider", "curl/", "python-", "wget")): continue
                if req.startswith("/sever-yug.apk"):
                    pax_apk.add(ip); pax_apk_tot += 1
                    if today_s in dt: pax_apk_t.add(ip)
                elif req.startswith("/sever-yug-driver.apk"):
                    drv_apk.add(ip); drv_apk_tot += 1
                    if today_s in dt: drv_apk_t.add(ip)
                elif req in ("/", "/index.html") or req.startswith("/?"):
                    site_all.add(ip)
                    if today_s in dt: site_today.add(ip)
                    elif yest_s in dt: site_yest.add(ip)
                elif req.startswith("/driver.html"):
                    drv_web.add(ip)
            f.close()
        except Exception:
            pass
    return len(pax_apk), len(pax_apk_t), len(drv_apk), len(drv_apk_t), len(site_today), len(site_yest), len(site_all), len(drv_web), pax_apk_tot, drv_apk_tot

def _get_missed_items(c):
    items = []
    seen_oids = set()
    for r in c.execute("SELECT oid, fr, to_addr, fare, st, ts FROM trip_history WHERE st != \"done\" ORDER BY id DESC").fetchall():
        oid, fr, to_a, fare, st_v, ts_v = r
        px = c.execute("SELECT fr, to_addr, tn, p_phone FROM pax_history WHERE oid=? ORDER BY rowid DESC LIMIT 1", (oid,)).fetchone() if oid else None
        if oid: seen_oids.add(str(oid))
        items.append({
            "ts": ts_v, "st": st_v,
            "a": fr or (px[0] if px else "") or "",
            "b": to_a or (px[1] if px else "") or "",
            "fare": fare, "tn": (px[2] if px else "") or "",
            "ph": (px[3] if px else "") or ""
        })
    for r in c.execute("SELECT oid, fr, to_addr, tn, p_phone, st, ts FROM pax_history WHERE st != \"done\" ORDER BY rowid DESC").fetchall():
        oid, fr, to_a, tn, ph, st_v, ts_v = r
        if oid and str(oid) in seen_oids: continue
        if oid: seen_oids.add(str(oid))
        items.append({
            "ts": ts_v, "st": st_v, "a": fr or "", "b": to_a or "",
            "fare": "", "tn": tn or "", "ph": ph or ""
        })
    return items

def send_stats(bot):
    c = sqlite3.connect(DB)
    now = int(time.time())
    cols = [r[1] for r in c.execute("PRAGMA table_info(passengers)").fetchall()]
    tcol = next((x for x in ("ts", "created_at", "reg_ts", "dt") if x in cols), None)
    tot = dict(c.execute("SELECT COALESCE(msgr, \"tg\"), COUNT(DISTINCT uid) FROM passengers GROUP BY COALESCE(msgr, \"tg\")").fetchall())
    ph = dict(c.execute("SELECT COALESCE(msgr, \"tg\"), COUNT(DISTINCT uid) FROM passengers WHERE length(COALESCE(phone, \"\"))>=10 GROUP BY COALESCE(msgr, \"tg\")").fetchall())
    has_tgu = c.execute("SELECT name FROM sqlite_master WHERE type=\"table\" AND name=\"tg_users\"").fetchone()
    tg_u = c.execute("SELECT COUNT(DISTINCT chat_id) FROM tg_users").fetchone()[0] if has_tgu else 0
    d1 = ""
    if tcol:
        n1 = c.execute(f"SELECT COUNT(DISTINCT uid) FROM passengers WHERE CAST({tcol} AS INTEGER) >= ?", (now - 86400,)).fetchone()[0]
        n7 = c.execute(f"SELECT COUNT(DISTINCT uid) FROM passengers WHERE CAST({tcol} AS INTEGER) >= ?", (now - 7*86400,)).fetchone()[0]
        d1 = f"\n📈 Прирост: за 24ч <b>+{n1}</b> | за 7д <b>+{n7}</b>"

    drv_all = c.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
    drv_on = c.execute("SELECT COUNT(*) FROM drivers WHERE on_line=1").fetchone()[0]

    done_cnt = c.execute("SELECT COUNT(*) FROM trip_history WHERE st=\"done\"").fetchone()[0]
    done_sum = c.execute("SELECT COALESCE(SUM(CAST(fare AS INTEGER)), 0) FROM trip_history WHERE st=\"done\"").fetchone()[0]
    missed = _get_missed_items(c)
    miss_24 = sum(1 for x in missed if str(x["ts"]).isdigit() and int(x["ts"]) >= now - 86400)
    c.close()

    _st = _nginx_stats(); pa, pa_t, da, da_t, st_t, st_y, st_a, dw = _st[:8]; pa_tot, da_tot = (_st[8], _st[9]) if len(_st) > 9 else (pa, da)
    tg_cnt = max(tot.get("tg", 0), tg_u)
    tg_ph = ph.get("tg", 0)
    mx_cnt = tot.get("max", 0)
    mx_ph = ph.get("max", 0)

    txt = (
        f"📊 <b>Полная статистика «Север-Юг»</b>\n\n"
        f"✈️ <b>Telegram:</b> {tg_cnt} чел. (с тел: {tg_ph})\n"
        f"💬 <b>MAX:</b> {mx_cnt} чел. (с тел: {mx_ph})"
        f"{d1}\n\n"
        f"🌐 <b>Сайт (уник. IP):</b>\n"
        f"• Сегодня: <b>{st_t}</b> | Вчера: <b>{st_y}</b> | Всего: <b>{st_a}</b>\n"
        f"📲 <b>Скачивания APK (уник. IP):</b>\n"
        f"• Пассажирское: <b>{pa}</b> (всего скач.: <b>{pa_tot}</b>) (сегодня: +{pa_t})\n"
        f"• Водительское: <b>{da}</b> (всего скач.: <b>{da_tot}</b>) (сегодня: +{da_t}, веб: {dw})\n\n"
        f"🚘 <b>Водители:</b> {drv_all} (на линии: {drv_on})\n"
        f"🏁 <b>Выполнено заказов:</b> {done_cnt} (на {done_sum} ₽)\n"
        f"⚠️ <b>Незабранных / отменённых:</b> {len(missed)} (за 24ч: {miss_24})"
    )
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("👥 Действия пользователей", callback_data="st_events"))
    bot.send_message(ADMIN_ID, txt, parse_mode="HTML", reply_markup=kb)

def send_missed(bot, cb_id=None):
    if cb_id:
        try: bot.answer_callback_query(cb_id)
        except Exception: pass
    c = sqlite3.connect(DB)
    items = _get_missed_items(c)[:20]
    c.close()
    if not items:
        bot.send_message(ADMIN_ID, "✅ Незабранных или отменённых заявок в базе пока нет.")
        return
    lines = []
    for x in items:
        a_v, b_v = html.escape(str(x["a"])), html.escape(str(x["b"]))
        tn_v, ph_v = html.escape(str(x["tn"])), html.escape(str(x["ph"]))
        ts_v = x["ts"]
        dt_s = datetime.datetime.fromtimestamp(int(ts_v)).strftime("%d.%m %H:%M") if str(ts_v).isdigit() else html.escape(str(ts_v or ""))
        rt = f"{a_v} → {b_v}" if (a_v and b_v) else (a_v or b_v or "маршрут не указан")
        pr = f" · <b>{x['fare']} ₽</b>" if x["fare"] else (f" · {tn_v}" if tn_v else "")
        ph_s = f" · 📱 {ph_v}" if ph_v else ""
        lines.append(f"❌ <b>{dt_s}</b> [{html.escape(str(x['st']))}]: {rt}{pr}{ph_s}")
    bot.send_message(ADMIN_ID, "⚠️ <b>Последние незабранные / отменённые заявки:</b>\n\n" + "\n\n".join(lines), parse_mode="HTML")
