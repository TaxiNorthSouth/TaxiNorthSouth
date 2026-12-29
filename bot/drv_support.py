import sqlite3, time, sys, json, urllib.request
from telebot import types

DB = "/opt/taxi/web/taxi.db"
ADMIN_ID = 1304496435
_drv_rep_code = None

def _init():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS driver_support (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, sender TEXT, text TEXT, ts INTEGER)")
    c.commit(); c.close()

def _get_bot(bot=None):
    if bot: return bot
    m = sys.modules.get("__main__")
    if m and getattr(m, "bot", None): return m.bot
    import telebot
    tok = json.load(open("/opt/taxi/prod_tokens.json")).get("tg", "")
    return telebot.TeleBot(tok) if tok else None

def _notify_driver_messengers(b, c, cd, text):
    row = c.execute("SELECT plat, uid, phone FROM drivers WHERE code=? LIMIT 1", (cd,)).fetchone()
    if not row: return
    plat, uid, ph = str(row[0] or ""), str(row[1] or ""), str(row[2] or "")
    ph10 = "".join(ch for ch in ph if ch.isdigit())[-10:]
    tg_ids, max_ids = set(), set()
    if uid and uid.isdigit():
        if plat == "max": max_ids.add(int(uid))
        else: tg_ids.add(int(uid))
    if len(ph10) == 10:
        for r in c.execute("SELECT uid, msgr FROM passengers WHERE phone LIKE ?", (f"%{ph10}",)).fetchall():
            if r[0] and str(r[0]).isdigit():
                if r[1] == "max": max_ids.add(int(r[0]))
                else: tg_ids.add(int(r[0]))
        try:
            for r in c.execute("SELECT chat_id FROM tg_users WHERE phone LIKE ?", (f"%{ph10}",)).fetchall():
                if r[0] and str(r[0]).isdigit(): tg_ids.add(int(r[0]))
        except Exception: pass
    msg_html = f"📢 <b>Сообщение от диспетчера «Север-Юг»:</b>\n\n{text}"
    for tid in tg_ids:
        try: b.send_message(tid, msg_html, parse_mode="HTML")
        except Exception: pass
    if max_ids:
        try:
            import max_bridge
            for mid in max_ids:
                max_bridge.sync_max_send(mid, f"📢 Сообщение от диспетчера «Север-Юг»:\n\n{text}")
        except Exception: pass

def handle_api(bot, d):
    _init()
    act, code = str(d.get("act", "")), str(d.get("code", "")).strip()
    if act == "drv_sup_list":
        c = sqlite3.connect(DB)
        rows = c.execute("SELECT id, sender, text, ts FROM driver_support WHERE code=? ORDER BY id DESC LIMIT 30", (code,)).fetchall()
        c.close()
        return {"ok": True, "msgs": [{"id": r[0], "sender": r[1], "text": r[2], "ts": r[3]} for r in reversed(rows)]}
    if act == "drv_sup_send":
        txt = str(d.get("text", "")).strip()
        if not code or not txt: return {"ok": False}
        c = sqlite3.connect(DB)
        c.execute("INSERT INTO driver_support (code, sender, text, ts) VALUES (?, ?, ?, ?)", (code, "drv", txt, int(time.time())))
        info = c.execute("SELECT name, phone FROM drivers WHERE code=? LIMIT 1", (code,)).fetchone()
        c.commit(); c.close()
        nm, ph = (info[0] or code, info[1] or "") if info else (code, "")
        b = _get_bot(bot)
        if b:
            kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💬 Ответить водителю", callback_data=f"dsup_{code}"))
            try: b.send_message(ADMIN_ID, f"🚘 <b>Сообщение от водителя</b>\n👤 {nm} | 📱 {ph}\n\n{txt}", parse_mode="HTML", reply_markup=kb)
            except Exception: pass
        return {"ok": True}
    return None

def show_drivers_list(bot):
    c = sqlite3.connect(DB)
    rows = c.execute("SELECT code, name, phone FROM drivers ORDER BY name").fetchall()
    c.close()
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("📢 Написать ВСЕМ водителям", callback_data="dsup_ALL"))
    for r in rows:
        kb.add(types.InlineKeyboardButton(f"🚘 {r[1] or r[0]} ({r[2] or r[0]})"[:40], callback_data=f"dsup_{r[0]}"))
    _get_bot(bot).send_message(ADMIN_ID, "🚘 <b>Выберите водителя для отправки сообщения:</b>", parse_mode="HTML", reply_markup=kb)

def handle_tg_cb(bot, c):
    global _drv_rep_code
    data = c.data or ""
    if data.startswith("dsup_"):
        _drv_rep_code = data.split("_", 1)[1]
        b = _get_bot(bot)
        b.answer_callback_query(c.id, "Введите сообщение")
        lbl = "ВСЕМ водителям" if _drv_rep_code == "ALL" else _drv_rep_code
        b.send_message(ADMIN_ID, f"✍️ Напишите сообщение для ({lbl}):")
        return True
    return False

def handle_tg_msg(bot, m):
    global _drv_rep_code
    if m.chat.id == ADMIN_ID and _drv_rep_code and m.text and not m.text.startswith("/"):
        _init()
        b = _get_bot(bot)
        code, _drv_rep_code = _drv_rep_code, None
        c = sqlite3.connect(DB)
        codes = [r[0] for r in c.execute("SELECT code FROM drivers").fetchall()] if code == "ALL" else [code]
        for cd in codes:
            c.execute("INSERT INTO driver_support (code, sender, text, ts) VALUES (?, ?, ?, ?)", (cd, "adm", m.text.strip(), int(time.time())))
            _notify_driver_messengers(b, c, cd, m.text.strip())
        c.commit(); c.close()
        b.send_message(ADMIN_ID, f"✅ Сообщение доставлено ({len(codes)} вод.) в приложение и мессенджер.")
        return True
    return False
