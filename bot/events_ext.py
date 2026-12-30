import sqlite3, time, html, datetime

DB = "/opt/taxi/web/taxi.db"
ADMIN_ID = 1304496435

def log_event(msgr, uid, uname, action, phone=""):
    try:
        c = sqlite3.connect(DB)
        c.execute("CREATE TABLE IF NOT EXISTS user_events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, msgr TEXT, uid TEXT, uname TEXT, phone TEXT, action TEXT)")
        now = int(time.time())
        c.execute("INSERT INTO user_events (ts, msgr, uid, uname, phone, action) VALUES (?, ?, ?, ?, ?, ?)",
                  (now, str(msgr), str(uid), str(uname or ""), str(phone or ""), str(action or "")[:160]))
        if str(msgr) == "tg":
            c.execute("CREATE TABLE IF NOT EXISTS tg_users (chat_id INTEGER PRIMARY KEY, ts INTEGER)")
            c.execute("INSERT OR IGNORE INTO tg_users (chat_id, ts) VALUES (?, ?)", (int(uid), now))
        c.execute("INSERT OR IGNORE INTO passengers (uid, msgr, phone, ts) VALUES (?, ?, ?, ?)", (str(uid), str(msgr), str(phone or ""), now))
        c.commit()
        c.close()
    except Exception:
        pass

def send_user_events(bot, cb_id=None):
    if cb_id:
        try: bot.answer_callback_query(cb_id)
        except Exception: pass
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS user_events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER, msgr TEXT, uid TEXT, uname TEXT, phone TEXT, action TEXT)")
    users = c.execute("SELECT msgr, uid, MAX(uname), MAX(phone), COUNT(*), MAX(ts) FROM user_events GROUP BY msgr, uid ORDER BY MAX(ts) DESC LIMIT 15").fetchall()
    rows = c.execute("SELECT ts, msgr, uid, uname, phone, action FROM user_events ORDER BY id DESC LIMIT 15").fetchall()
    c.close()
    if not users and not rows:
        bot.send_message(ADMIN_ID, "📭 Журнал действий потребителей пока пуст — как только кто-то нажмёт /start или любую кнопку в TG/MAX, здесь появится полная история.")
        return
    u_lines = []
    for msgr, uid, uname, ph, cnt, last_ts in users:
        ico = "✈️" if msgr == "tg" else "💬"
        dt = datetime.datetime.fromtimestamp(int(last_ts)).strftime("%d.%m %H:%M")
        who = html.escape(uname or f"ID {uid}")
        ph_s = f" · 📱 {html.escape(ph)}" if ph else ""
        u_lines.append(f"{ico} <b>{who}</b>{ph_s} — действий: <b>{cnt}</b> (посл: {dt})")
    a_lines = []
    for ts, msgr, uid, uname, ph, act in rows:
        ico = "✈️" if msgr == "tg" else "💬"
        dt = datetime.datetime.fromtimestamp(int(ts)).strftime("%d.%m %H:%M")
        who = html.escape(uname or f"ID {uid}")
        a_lines.append(f"• {dt} {ico} <b>{who}</b>: <i>{html.escape(act)}</i>")
    txt = "👥 <b>Активные потребители (последние 15):</b>\n\n" + "\n".join(u_lines) + "\n\n🕒 <b>Лента последних нажатий:</b>\n\n" + "\n".join(a_lines)
    bot.send_message(ADMIN_ID, txt, parse_mode="HTML")
