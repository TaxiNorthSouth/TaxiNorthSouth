import shutil, sqlite3, time
from telebot import types

DB = '/opt/taxi/web/taxi.db'

def init_admin(bot, admin_id, orders, sync_fleet):
    def _panel():
        c = sqlite3.connect(DB)
        on_cnt = c.execute("SELECT COUNT(*) FROM drivers WHERE on_line=1").fetchone()[0]
        tot_d = c.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
        tot_p = c.execute("SELECT COUNT(*) FROM passengers").fetchone()[0]
        c.close()
        act_cnt = sum(1 for o in orders.values() if o.get('st') not in ('done', 'canc'))
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton(f"🟢 На линии: {on_cnt} из {tot_d} (управление)", callback_data="adm_on"),
            types.InlineKeyboardButton(f"📋 Активные заказы: {act_cnt}", callback_data="adm_ords"),
            types.InlineKeyboardButton("📊 Сводка выручки (24ч / 30д)", callback_data="adm_stat"),
            types.InlineKeyboardButton("💾 Сохранить бэкап базы и бота", callback_data="adm_bak")
        )
        txt = f"⚙️ <b>Панель управления</b>\nВодителей: {tot_d} (на линии: {on_cnt})\nПассажиров: {tot_p} | Активных заказов: {act_cnt}"
        return txt, kb

    @bot.message_handler(func=lambda m: m.from_user and m.from_user.id == admin_id and m.text == "⚙️ Управление")
    def adm_open(m):
        txt, kb = _panel()
        bot.send_message(m.chat.id, txt, parse_mode="HTML", reply_markup=kb)

    @bot.callback_query_handler(func=lambda c: c.from_user and c.from_user.id == admin_id and c.data.startswith("adm_"))
    def adm_cb(c):
        d = c.data
        if d == "adm_home":
            txt, kb = _panel()
            bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
            return
        if d == "adm_on" or d.startswith("adm_off:"):
            conn = sqlite3.connect(DB)
            if d.startswith("adm_off:"):
                code = d.split(":", 1)[1]
                conn.execute("UPDATE drivers SET on_line=0 WHERE code=?", (code,))
                conn.commit()
                try: sync_fleet()
                except Exception: pass
            rows = conn.execute(
                "SELECT d.code, d.name, d.plat, c.brand, c.plate FROM drivers d "
                "LEFT JOIN cars c ON c.d_code=d.code AND c.active=1 WHERE d.on_line=1"
            ).fetchall()
            conn.close()
            kb = types.InlineKeyboardMarkup(row_width=1)
            for code, name, plat, br, pl in rows:
                lbl = f"❌ Снять: {name} ({plat}) {br or ''} {pl or ''}".strip()
                kb.add(types.InlineKeyboardButton(lbl, callback_data=f"adm_off:{code}"))
            kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
            msg = f"🟢 <b>Водители на линии ({len(rows)}):</b>" if rows else "Сейчас на линии никого нет."
            bot.edit_message_text(msg, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
            return
        if d == "adm_ords" or d.startswith("adm_kill:"):
            if d.startswith("adm_kill:"):
                oid = d.split(":", 1)[1]
                if oid in orders:
                    orders[oid]['st'] = 'canc'
                    orders.pop(oid, None)
                    try: sync_fleet()
                    except Exception: pass
            act = [(k, v) for k, v in orders.items() if v.get('st') not in ('done', 'canc')]
            kb = types.InlineKeyboardMarkup(row_width=1)
            lines = [f"📋 <b>Активные заказы ({len(act)}):</b>"]
            for k, v in act:
                lines.append(f"• #{k} [{v.get('st')}]: {v.get('fr','?')} → {v.get('to','?')} ({v.get('fare','?')} ₽)")
                kb.add(types.InlineKeyboardButton(f"❌ Снять заказ #{k}", callback_data=f"adm_kill:{k}"))
            kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
            bot.edit_message_text("\n".join(lines), c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
            return
        if d == "adm_stat":
            now = int(time.time())
            conn = sqlite3.connect(DB)
            d1 = conn.execute("SELECT COUNT(*), COALESCE(SUM(fare),0), COALESCE(SUM(km),0) FROM trip_history WHERE st='done' AND ts>=?", (now - 86400,)).fetchone()
            d30 = conn.execute("SELECT COUNT(*), COALESCE(SUM(fare),0), COALESCE(SUM(km),0) FROM trip_history WHERE st='done' AND ts>=?", (now - 2592000,)).fetchone()
            conn.close()
            txt = (
                "📊 <b>Сводка выполненных поездок</b>\n\n"
                f"<b>За 24 часа:</b> {d1[0]} поездок | {round(d1[1])} ₽ | {round(d1[2],1)} км\n"
                f"<b>За 30 дней:</b> {d30[0]} поездок | {round(d30[1])} ₽ | {round(d30[2],1)} км"
            )
            kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
            bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
            return
        if d == "adm_bak":
            ts = time.strftime("%Y%m%d_%H%M")
            shutil.copyfile(DB, f"/opt/taxi/web/bak_work/taxi_{ts}.db")
            shutil.copyfile("/opt/taxi/bot.py", f"/opt/taxi/web/bak_work/bot_{ts}.py")
            bot.answer_callback_query(c.id, f"Бэкап сохранён ({ts})!", show_alert=True)
