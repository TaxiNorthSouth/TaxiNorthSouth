import sqlite3, threading, time
from telebot import types

DB = '/opt/taxi/web/taxi.db'
_state = {}

def _targets(grp):
    c = sqlite3.connect(DB)
    if grp == 'drv_all':
        rows = c.execute("SELECT DISTINCT COALESCE(plat,'tg'), uid FROM drivers WHERE uid IS NOT NULL AND uid != ''").fetchall()
    elif grp == 'drv_on':
        rows = c.execute("SELECT DISTINCT COALESCE(plat,'tg'), uid FROM drivers WHERE on_line=1 AND uid IS NOT NULL AND uid != ''").fetchall()
    else:
        rows = c.execute("SELECT DISTINCT COALESCE(msgr,'tg'), uid FROM passengers WHERE COALESCE(blocked,0)=0 AND uid IS NOT NULL AND uid != ''").fetchall()
    c.close()
    return [(str(p).lower(), str(u)) for p, u in rows if str(u).isdigit()]

def init_bc(bot, admin_id, max_send):
    @bot.message_handler(func=lambda m: m.from_user and m.from_user.id == admin_id and m.text == "📣 Рассылка")
    def bc_menu(m):
        _state.pop(admin_id, None)
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton(f"🚕 Всем водителям ({len(_targets('drv_all'))})", callback_data="bc_grp:drv_all"),
            types.InlineKeyboardButton(f"🟢 Водителям на линии ({len(_targets('drv_on'))})", callback_data="bc_grp:drv_on"),
            types.InlineKeyboardButton(f"👤 Всем пассажирам ({len(_targets('pax_all'))})", callback_data="bc_grp:pax_all"),
            types.InlineKeyboardButton("❌ Отмена", callback_data="bc_cancel")
        )
        bot.send_message(m.chat.id, "📣 <b>Массовая рассылка (Telegram + MAX)</b>\nВыберите аудиторию:", parse_mode="HTML", reply_markup=kb)

    @bot.callback_query_handler(func=lambda c: c.from_user and c.from_user.id == admin_id and c.data.startswith("bc_"))
    def bc_cb(c):
        if c.data == "bc_cancel":
            _state.pop(admin_id, None)
            bot.edit_message_text("❌ Рассылка отменена.", c.message.chat.id, c.message.message_id)
            return
        if c.data.startswith("bc_grp:"):
            grp = c.data.split(":", 1)[1]
            _state[admin_id] = {"grp": grp, "step": "wait_msg"}
            bot.edit_message_text(f"✏️ Отправьте текст сообщения (или фото с подписью) для рассылки.\nПолучателей: <b>{len(_targets(grp))}</b>", c.message.chat.id, c.message.message_id, parse_mode="HTML")
            return
        if c.data == "bc_go":
            st = _state.pop(admin_id, None)
            if not st or "text" not in st:
                bot.answer_callback_query(c.id, "Нет данных для рассылки")
                return
            tgs = _targets(st["grp"])
            bot.edit_message_text(f"⏳ Запущена рассылка на <b>{len(tgs)}</b> чел...", c.message.chat.id, c.message.message_id, parse_mode="HTML")
            def run():
                ok_tg = ok_max = err = 0
                for plat, uid in tgs:
                    try:
                        if plat == "max":
                            max_send(int(uid), st["text"])
                            ok_max += 1
                        else:
                            if st.get("photo"):
                                bot.send_photo(int(uid), st["photo"], caption=st["text"])
                            else:
                                bot.send_message(int(uid), st["text"])
                            ok_tg += 1
                    except Exception:
                        err += 1
                    time.sleep(0.05)
                bot.send_message(admin_id, f"✅ <b>Рассылка завершена!</b>\nTelegram: {ok_tg} | MAX: {ok_max} | Ошибок: {err}", parse_mode="HTML")
            threading.Thread(target=run, daemon=True).start()

    @bot.message_handler(content_types=["text", "photo"], func=lambda m: m.from_user and m.from_user.id == admin_id and _state.get(admin_id, {}).get("step") == "wait_msg")
    def bc_catch(m):
        txt = (m.caption if m.content_type == "photo" else m.text) or ""
        ph = m.photo[-1].file_id if m.content_type == "photo" and m.photo else None
        if not txt and not ph:
            return
        st = _state[admin_id]
        st["text"], st["photo"], st["step"] = txt, ph, "confirm"
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(types.InlineKeyboardButton("✅ Отправить", callback_data="bc_go"), types.InlineKeyboardButton("❌ Отмена", callback_data="bc_cancel"))
        bot.send_message(m.chat.id, f"👀 <b>Предпросмотр ({len(_targets(st['grp']))} чел.):</b>\n\n{txt}", parse_mode="HTML", reply_markup=kb)
