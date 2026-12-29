import sqlite3, sys, time

DB = "/opt/taxi/web/taxi.db"

def _db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS order_chat (id INTEGER PRIMARY KEY AUTOINCREMENT, oid INTEGER, sender TEXT, text TEXT, ts INTEGER)")
    return c

def add_chat_msg(oid, sender, text):
    oid = int(oid or 0)
    txt = str(text or "").strip()
    if not oid or not txt: return []
    c = _db()
    c.execute("INSERT INTO order_chat (oid, sender, text, ts) VALUES (?, ?, ?, ?)", (oid, str(sender), txt, int(time.time())))
    c.commit()
    rows = c.execute("SELECT id, sender, text, ts FROM order_chat WHERE oid=? ORDER BY id ASC LIMIT 60", (oid,)).fetchall()
    c.close()
    if sender == "drv":
        b = sys.modules.get("__main__")
        o = (getattr(b, "orders", {}).get(oid) or getattr(b, "orders", {}).get(str(oid))) if b else None
        if o:
            src = str(o.get("src") or o.get("p_plat") or "").lower()
            cid = o.get("cid") or o.get("pid")
            if cid:
                if src == "tg" and hasattr(b, "bot"):
                    from telebot import types
                    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💬 Ответить водителю", callback_data=f"pchat_{oid}"))
                    try: b.bot.send_message(int(cid), f"💬 <b>Водитель (#{oid}):</b> {txt}", parse_mode="HTML", reply_markup=kb)
                    except Exception: pass
                elif src == "max":
                    import max_bridge as _mb
                    _mb.sync_max_send_chat(int(cid), oid, f"💬 Водитель (#{oid}): {txt}")
    return [{"id": r[0], "sender": r[1], "text": r[2], "ts": r[3]} for r in rows]

def get_chat_msgs(oid):
    oid = int(oid or 0)
    if not oid: return []
    c = _db()
    rows = c.execute("SELECT id, sender, text, ts FROM order_chat WHERE oid=? ORDER BY id ASC LIMIT 60", (oid,)).fetchall()
    c.close()
    return [{"id": r[0], "sender": r[1], "text": r[2], "ts": r[3]} for r in rows]


def build_waybill_text(oid):
    import datetime, sys
    oid = int(oid or 0)
    b = sys.modules.get("__main__")
    o = (getattr(b, "orders", {}).get(oid) or getattr(b, "orders", {}).get(str(oid))) if b else None
    c = _db()
    if not o:
        r = c.execute("SELECT ts, fr, to_addr, fare, d_code, p_phone FROM trip_history WHERE oid=? LIMIT 1", (oid,)).fetchone()
        if r:
            o = {"ts": r[0], "fr": r[1], "to": r[2], "pr": r[3], "did": r[4], "ph": r[5]}
    if not o:
        c.close()
        return f"📄 Заказ-наряд по заказу #{oid} не найден."
    ts = int(o.get("ts") or time.time())
    dt_str = datetime.datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M")
    d_key = str(o.get("did") or o.get("d_code") or "").strip()
    drv_name = str(o.get("d_name") or "").strip()
    drv_ph = ""
    car_str = str(o.get("car") or "").strip()
    if d_key:
        d_row = c.execute("SELECT name, phone, code FROM drivers WHERE code=? OR CAST(uid AS TEXT)=? LIMIT 1", (d_key, d_key)).fetchone()
        if d_row:
            drv_name = d_row[0] or drv_name
            drv_ph = d_row[1] or ""
            d_key = d_row[2] or d_key
        c_row = c.execute("SELECT brand, color, plate FROM cars WHERE d_code=? AND active=1 LIMIT 1", (d_key,)).fetchone()
        if c_row:
            car_str = f"{c_row[1] or ''} {c_row[0] or ''} ({c_row[2] or ''})".strip()
    if not drv_name: drv_name = "Уполномоченный перевозчик"
    if not car_str: car_str = "Легковой автомобиль"

    pid = o.get("pid") or o.get("cid")
    p_name = str(o.get("pn") or "").strip()
    p_ph = str(o.get("ph") or o.get("pm") or "").strip()
    if pid and (not p_name or not p_ph):
        p_row = c.execute("SELECT name, phone FROM passengers WHERE uid=? LIMIT 1", (int(pid),)).fetchone()
        if p_row:
            if not p_name and p_row[0]: p_name = str(p_row[0]).strip()
            if not p_ph and p_row[1]: p_ph = str(p_row[1]).strip()
    c.close()

    pax_info = ", ".join(x for x in (p_name, p_ph) if x) or "Пассажир сервиса"
    fr = o.get("fr") or "г. Полевской"
    to = o.get("to") or "По маршруту"
    pr = int(o.get("pr") or o.get("price") or 0)
    return (
        f"📄 <b>ЭЛЕКТРОННЫЙ ЗАКАЗ-НАРЯД № {oid}</b>\n"
        f"<i>Договор фрахтования легкового автомобиля (ст. 27 259-ФЗ, ПП РФ № 1586)</i>\n\n"
        f"• <b>Дата и время:</b> {dt_str}\n"
        f"• <b>Инф. система:</b> Сервис «Север-Юг» (Родионов Р.В., ИНН 662600756950)\n"
        f"• <b>Фрахтовщик (водитель):</b> {drv_name}{(' (' + drv_ph + ')') if drv_ph else ''}\n"
        f"• <b>Автомобиль:</b> {car_str}\n"
        f"• <b>Фрахтователь (пассажир):</b> {pax_info}\n"
        f"• <b>Пункт подачи (А):</b> {fr}\n"
        f"• <b>Пункт назначения (Б):</b> {to}\n"
        f"• <b>Стоимость фрахтования:</b> {pr} ₽"
    )
