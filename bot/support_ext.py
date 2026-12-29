import sqlite3, json, urllib.request, time
from telebot import types

DB = "/opt/taxi/web/taxi.db"
ADMIN_ID = 1304496435
_sup_wait = set()
_admin_reply_to = None

def _send_max_txt(uid, text):
    try:
        import max_bridge
        if getattr(max_bridge, "MAX_BOT", None) and getattr(max_bridge, "MAX_LOOP", None):
            max_bridge.sync_max_send(int(uid), text)
            return True
    except Exception:
        pass
    return False

def get_user_info(plat, uid):
    c = sqlite3.connect(DB)
    r = c.execute("SELECT name, phone FROM passengers WHERE uid=? LIMIT 1", (int(uid),)).fetchone()
    if not r or not r[1]:
        r2 = c.execute("SELECT phone FROM tg_users WHERE chat_id=? LIMIT 1", (str(uid),)).fetchone()
        ph = r2[0] if r2 else ""
        nm = r[0] if r else "Пользователь"
    else:
        nm, ph = r[0] or "Пользователь", r[1] or ""
    c.close()
    return nm, ph

def start_support_tg(bot, uid):
    _sup_wait.add(("tg", int(uid)))
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Отмена", callback_data="sup_cancel"))
    bot.send_message(uid, "🆘 <b>Служба поддержки «Север-Юг»</b>\n\nНапишите ваш вопрос или пожелание одним сообщением (можно приложить фото/скриншот) — оператор ответит вам прямо сюда в чат:", parse_mode="HTML", reply_markup=kb)

def handle_tg_msg(bot, m):
    global _admin_reply_to
    uid = m.chat.id
    txt = (m.text or m.caption or "").strip()
    if uid == ADMIN_ID and _admin_reply_to and txt and not txt.startswith("/"):
        plat, t_uid = _admin_reply_to
        _admin_reply_to = None
        ans = f"💬 <b>Ответ службы поддержки «Север-Юг»:</b>\n\n{txt}"
        ok = False
        if plat == "tg":
            try: bot.send_message(int(t_uid), ans, parse_mode="HTML"); ok = True
            except Exception: pass
        elif plat == "max":
            ok = _send_max_txt(t_uid, f"💬 Ответ службы поддержки «Север-Юг»:\n\n{txt}")
        bot.send_message(ADMIN_ID, "✅ Ответ доставлен пользователю." if ok else "⚠️ Не удалось доставить ответ.")
        return True
    if txt.lower() in ("/support", "🆘 поддержка", "поддержка"):
        start_support_tg(bot, uid)
        return True
    if ("tg", int(uid)) in _sup_wait:
        _sup_wait.discard(("tg", int(uid)))
        nm, ph = get_user_info("tg", uid)
        ph_s = f"+{ph}" if ph else "не привязан"
        hdr = f"🆘 <b>Обращение в поддержку (Telegram)</b>\n👤 {nm} | 📱 {ph_s} | ID: <code>{uid}</code>\n\n{txt or [Медиафайл]}"
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💬 Ответить", callback_data=f"sup_rep_tg_{uid}"))
        bot.send_message(ADMIN_ID, hdr, parse_mode="HTML", reply_markup=kb)
        if m.photo:
            try: bot.forward_message(ADMIN_ID, uid, m.message_id)
            except Exception: pass
        bot.send_message(uid, "✅ Ваше обращение передано в службу поддержки! Ожидайте ответ в этом чате.")
        return True
    return False

def handle_tg_cb(bot, c):
    global _admin_reply_to
    data = c.data or ""
    if data == "sup_cancel":
        _sup_wait.discard(("tg", int(c.message.chat.id)))
        try: bot.edit_message_text("❌ Обращение в поддержку отменено.", c.message.chat.id, c.message.message_id)
        except Exception: pass
        return True
    if data.startswith("sup_rep_"):
        _, _, plat, t_uid = data.split("_", 3)
        _admin_reply_to = (plat, int(t_uid))
        bot.answer_callback_query(c.id, "Введите ответ сообщением")
        bot.send_message(ADMIN_ID, f"✍️ Напишите текст ответа для пользователя ({plat.upper()}, ID {t_uid}):")
        return True
    return False

def handle_max_text(bot_tg, uid, uname, txt):
    low = (txt or "").strip().lower()
    if low in ("/support", "🆘 поддержка", "поддержка"):
        _sup_wait.add(("max", int(uid)))
        return "🆘 Служба поддержки «Север-Юг»\n\nНапишите ваш вопрос или пожелание следующим сообщением — оператор ответит вам прямо сюда в чат:"
    if ("max", int(uid)) in _sup_wait:
        _sup_wait.discard(("max", int(uid)))
        nm, ph = get_user_info("max", uid)
        if nm == "Пользователь" and uname: nm = uname
        ph_s = f"+{ph}" if ph else "не привязан"
        hdr = f"🆘 <b>Обращение в поддержку (MAX)</b>\n👤 {nm} | 📱 {ph_s} | ID: <code>{uid}</code>\n\n{txt}"
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💬 Ответить", callback_data=f"sup_rep_max_{uid}"))
        bot_tg.send_message(ADMIN_ID, hdr, parse_mode="HTML", reply_markup=kb)
        return "✅ Ваше обращение передано в службу поддержки! Ожидайте ответ в этом чате."
    return None
