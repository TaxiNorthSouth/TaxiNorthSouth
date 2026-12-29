import sqlite3, threading, time
from telebot import types

DB = '/opt/taxi/web/taxi.db'
bc_state = {}

def _get_targets(aud):
    c = sqlite3.connect(DB)
    tg_ids, max_ids = [], []
    if aud in ('all', 'tg'):
        rows = c.execute("SELECT DISTINCT uid FROM passengers WHERE LOWER(COALESCE(msgr,''))='tg' AND uid>0").fetchall()
        tg_ids = [int(r[0]) for r in rows if r[0]]
    if aud in ('all', 'max'):
        rows = c.execute("SELECT DISTINCT uid FROM passengers WHERE LOWER(COALESCE(msgr,''))='max' AND uid>0").fetchall()
        max_ids = [int(r[0]) for r in rows if r[0]]
    c.close()
    return tg_ids, max_ids

def init_bc(bot, admin_id, sync_max_send):
    def _open_menu(chat_id):
        bc_state.pop(admin_id, None)
        tg_ids, max_ids = _get_targets('all')
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton(f"👥 Всем (TG + MAX): {len(tg_ids) + len(max_ids)} чел.", callback_data="bc_aud:all"),
            types.InlineKeyboardButton(f"✈️ Только Telegram: {len(tg_ids)} чел.", callback_data="bc_aud:tg"),
            types.InlineKeyboardButton(f"💬 Только MAX: {len(max_ids)} чел.", callback_data="bc_aud:max"),
            types.InlineKeyboardButton("❌ Закрыть", callback_data="bc_cancel")
        )
        bot.send_message(
            chat_id,
            f"📢 <b>Рассылка по базе клиентов</b>\n\n"
            f"• Telegram: <b>{len(tg_ids)}</b>\n"
            f"• MAX: <b>{len(max_ids)}</b>\n"
            f"• Всего: <b>{len(tg_ids) + len(max_ids)}</b>\n\n"
            f"Выберите получателей:",
            parse_mode="HTML",
            reply_markup=kb
        )

    def _handle_input(m):
        st = bc_state.get(admin_id)
        if not st or st.get('step') != 'wait_msg':
            return False
        txt = str(getattr(m, 'caption', None) or getattr(m, 'text', None) or '').strip()
        photo_id = m.photo[-1].file_id if getattr(m, 'photo', None) else None
        if not txt and not photo_id:
            bot.send_message(m.chat.id, "⚠️ Отправьте текст сообщения или фото с подписью.")
            return True
        st['step'] = 'confirm'
        st['text'] = txt
        st['photo'] = photo_id
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton("🚀 Запустить рассылку", callback_data="bc_send_now"),
            types.InlineKeyboardButton("❌ Отмена", callback_data="bc_cancel")
        )
        aud_names = {'all': 'Всем (TG + MAX)', 'tg': 'Только Telegram', 'max': 'Только MAX'}
        bot.send_message(m.chat.id, f"👀 <b>Предпросмотр рассылки</b> ({aud_names.get(st['aud'])}):", parse_mode="HTML")
        if photo_id:
            bot.send_photo(m.chat.id, photo_id, caption=txt, reply_markup=kb)
        else:
            bot.send_message(m.chat.id, txt, reply_markup=kb)
        return True

    globals()['_bc_open_fn'] = _open_menu
    globals()['_bc_input_fn'] = _handle_input

    @bot.message_handler(content_types=['text'], func=lambda m: getattr(m, 'from_user', None) and m.from_user.id == admin_id and str(getattr(m, 'text', '')).strip() in ('📢 Рассылка', '📣 Рассылка', '/bc'))
    def bc_cmd(m):
        _open_menu(m.chat.id)

    @bot.message_handler(content_types=['text', 'photo'], func=lambda m: getattr(m, 'from_user', None) and m.from_user.id == admin_id and bc_state.get(admin_id, {}).get('step') == 'wait_msg')
    def bc_msg_in(m):
        _handle_input(m)

    @bot.callback_query_handler(func=lambda c: getattr(c, 'from_user', None) and c.from_user.id == admin_id and str(getattr(c, 'data', '')).startswith('bc_'))
    def bc_cb(c):
        data = str(c.data)
        if data == 'bc_cancel':
            bc_state.pop(admin_id, None)
            try: bot.edit_message_text("❌ Рассылка отменена.", c.message.chat.id, c.message.message_id)
            except Exception: bot.send_message(c.message.chat.id, "❌ Рассылка отменена.")
            return bot.answer_callback_query(c.id)
        if data.startswith('bc_aud:'):
            aud = data.split(':', 1)[1]
            bc_state[admin_id] = {'step': 'wait_msg', 'aud': aud}
            kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Отмена", callback_data="bc_cancel"))
            bot.edit_message_text(
                "✍️ <b>Отправьте текст рассылки</b> (или фото с подписью) в этот чат:",
                c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb
            )
            return bot.answer_callback_query(c.id)
        if data == 'bc_send_now':
            st = bc_state.pop(admin_id, None)
            if not st or not (st.get('text') or st.get('photo')):
                return bot.answer_callback_query(c.id, "Черновик устарел")
            bot.answer_callback_query(c.id, "Рассылка запущена!")
            try: bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)
            except Exception: pass
            bot.send_message(c.message.chat.id, "⏳ Рассылка запущена в фоне, по завершении придёт отчёт...")

            def _worker():
                tg_ids, max_ids = _get_targets(st['aud'])
                ok_c, err_c = 0, 0
                for u in tg_ids:
                    try:
                        if st.get('photo'):
                            bot.send_photo(u, st['photo'], caption=st.get('text') or '')
                        else:
                            bot.send_message(u, st['text'])
                        ok_c += 1
                    except Exception:
                        err_c += 1
                    time.sleep(0.05)
                for u in max_ids:
                    try:
                        sync_max_send(u, st.get('text') or '')
                        ok_c += 1
                    except Exception:
                        err_c += 1
                    time.sleep(0.05)
                bot.send_message(
                    c.message.chat.id,
                    f"✅ <b>Рассылка завершена!</b>\n\n"
                    f"• Доставлено: <b>{ok_c}</b>\n"
                    f"• Не доставлено (бот заблокирован): <b>{err_c}</b>",
                    parse_mode="HTML"
                )
            threading.Thread(target=_worker, daemon=True).start()
