import json, os, random, re, shutil, sqlite3, threading, time
from telebot import types

DB = '/opt/taxi/web/taxi.db'
SURGE_FILE = '/opt/taxi/surge_cfg.json'
SHIFT_SEC = 12 * 3600
_adm_state = {}

def get_surge_mult():
    try: return max(1.0, float(json.load(open(SURGE_FILE)).get('mult', 1.0)))
    except Exception: return 1.0

def set_surge_mult(val):
    json.dump({'mult': round(float(val), 2)}, open(SURGE_FILE, 'w'))

def _hm(sec):
    sec = max(0, int(sec))
    return f"{sec // 3600} ч {(sec % 3600) // 60} мин"

def check_driver_shift_allowed(code):
    if str(code) in ("D81994820", "D69076846"): return True, ""
    c = sqlite3.connect(DB)
    row = c.execute("SELECT COALESCE(shift_end_ts,0) FROM drivers WHERE code=?", (str(code),)).fetchone()
    c.close()
    if row and int(row[0] or 0) > 0:
        rem = (int(row[0]) + SHIFT_SEC) - int(time.time())
        if rem > 0: return False, f"Обязательный отдых после смены: осталось {_hm(rem)}"
    return True, ""

def mark_driver_online(code, on=True):
    now = int(time.time()); c = sqlite3.connect(DB)
    if on: c.execute("UPDATE drivers SET on_line=1, shift_start_ts=?, shift_end_ts=0 WHERE code=?", (now, str(code)))
    else: c.execute("UPDATE drivers SET on_line=0, shift_end_ts=? WHERE code=?", (now, str(code)))
    c.commit(); c.close()

def init_admin(bot, admin_id, orders, sync_fleet):
    def _watchdog():
        while True:
            try:
                now = int(time.time()); c = sqlite3.connect(DB); chg = False
                for code, uid, plat, st in c.execute("SELECT code, uid, COALESCE(plat,'tg'), COALESCE(shift_start_ts,0) FROM drivers WHERE on_line=1").fetchall():
                    if str(code) in ("D81994820", "D69076846"): continue
                    if int(st or 0) <= 0:
                        c.execute("UPDATE drivers SET shift_start_ts=? WHERE code=?", (now, code)); chg = True
                    elif now - int(st) >= SHIFT_SEC:
                        c.execute("UPDATE drivers SET on_line=0, shift_end_ts=? WHERE code=?", (now, code)); chg = True
                        if str(plat).lower() == 'tg' and str(uid).isdigit():
                            try: bot.send_message(int(uid), "⏱ 12-часовая смена завершена. Вы сняты с линии на 12 часов отдыха.")
                            except Exception: pass
                if chg:
                    c.commit()
                    try: sync_fleet()
                    except Exception: pass
                c.close()
            except Exception: pass
            time.sleep(60)
    threading.Thread(target=_watchdog, daemon=True).start()

    def _panel():
        c = sqlite3.connect(DB)
        on_c = c.execute("SELECT COUNT(*) FROM drivers WHERE on_line=1").fetchone()[0]
        tot_d = c.execute("SELECT COUNT(*) FROM drivers").fetchone()[0]
        tot_p = c.execute("SELECT COUNT(*) FROM passengers").fetchone()[0]; c.close()
        act_c = sum(1 for o in orders.values() if o.get('st') not in ('done', 'canc'))
        m = get_surge_mult()
        kb = types.InlineKeyboardMarkup(row_width=1)
        kb.add(
            types.InlineKeyboardButton(f"🟢 Водители и смены ({on_c} из {tot_d})", callback_data="adm_drv"),
            types.InlineKeyboardButton(f"📈 Коэффициент тарифа: {m:.1f}x", callback_data="adm_surge"),
            types.InlineKeyboardButton(f"📋 Активные заказы: {act_c}", callback_data="adm_ords"),
            types.InlineKeyboardButton("📊 Выручка (24ч / 30д)", callback_data="adm_stat"),
            types.InlineKeyboardButton("💾 Сохранить бэкап", callback_data="adm_bak")
        )
        return f"⚙️ <b>Панель управления</b>\nВодителей: <b>{tot_d}</b> (на линии: <b>{on_c}</b>) | Коэфф.: <b>{m:.1f}x</b>\nПассажиров: <b>{tot_p}</b> | Активных заказов: <b>{act_c}</b>", kb

    def _drv_view():
        c = sqlite3.connect(DB)
        rows = c.execute("SELECT d.code, d.name, COALESCE(d.on_line,0), COALESCE(d.shift_start_ts,0), COALESCE(d.shift_end_ts,0), c.brand, c.plate FROM drivers d LEFT JOIN cars c ON c.d_code=d.code AND c.active=1 ORDER BY d.on_line DESC, d.name").fetchall()
        c.close(); now = int(time.time()); kb = types.InlineKeyboardMarkup(row_width=1); lines = [f"🚖 <b>Водители ({len(rows)}):</b>"]
        for code, name, on_l, st_s, st_e, br, pl in rows:
            cs = f" ({br or ''} {pl or ''})".strip() if (br or pl) else ""
            if int(on_l) == 1:
                lines.append(f"🟢 <b>{name}</b>{cs} — смена {_hm(now - int(st_s)) if int(st_s)>0 else '0 мин'}")
                kb.add(types.InlineKeyboardButton(f"🔴 Снять с линии: {name}", callback_data=f"adm_off:{code}"))
            else:
                rem = (int(st_e) + SHIFT_SEC) - now if int(st_e) > 0 else 0
                lines.append(f"⚪️ <b>{name}</b>{cs} — {'отдых ' + _hm(rem) if rem>0 else 'готов'}")
                kb.add(types.InlineKeyboardButton(f"🟢 Вывести на линию: {name}", callback_data=f"adm_on:{code}"))
        kb.row(types.InlineKeyboardButton("➕ Добавить", callback_data="adm_add"), types.InlineKeyboardButton("🗑 Удалить", callback_data="adm_del"))
        kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
        return "\n".join(lines), kb

    @bot.message_handler(func=lambda m: m.from_user and m.from_user.id == admin_id and m.text == "⚙️ Управление")
    def adm_open(m):
        _adm_state.pop(admin_id, None); txt, kb = _panel()
        bot.send_message(m.chat.id, txt, parse_mode="HTML", reply_markup=kb)

    @bot.message_handler(func=lambda m: m.from_user and m.from_user.id == admin_id and _adm_state.get(admin_id) == "add")
    def adm_add_in(m):
        parts = str(m.text or "").strip().split(maxsplit=1)
        if len(parts) < 2: return bot.send_message(m.chat.id, "Укажите: <b>Телефон Имя</b>\nПример: <code>+79001234567 Иван</code>", parse_mode="HTML")
        ph = re.sub(r"[^\d+]", "", parts[0]); code = str(random.randint(100000, 999999)); c = sqlite3.connect(DB)
        c.execute("INSERT INTO drivers(code, name, phone, approved, on_line, plat) VALUES(?,?,?,1,0,'web')", (code, parts[1].strip(), ph))
        c.commit(); c.close(); _adm_state.pop(admin_id, None); txt, kb = _drv_view()
        bot.send_message(m.chat.id, f"✅ Добавлен <b>{parts[1]}</b> (код <code>{code}</code>)\n\n" + txt, parse_mode="HTML", reply_markup=kb)

    @bot.callback_query_handler(func=lambda c: c.from_user and c.from_user.id == admin_id and c.data.startswith("adm_"))
    def adm_cb(c):
        d = c.data
        if d == "adm_home":
            _adm_state.pop(admin_id, None); txt, kb = _panel()
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d == "adm_drv":
            txt, kb = _drv_view()
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d.startswith("adm_off:"):
            mark_driver_online(d.split(":", 1)[1], False)
            try: sync_fleet()
            except Exception: pass
            bot.answer_callback_query(c.id, "Снят с линии (отдых 12ч)"); txt, kb = _drv_view()
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d.startswith("adm_on:"):
            mark_driver_online(d.split(":", 1)[1], True)
            try: sync_fleet()
            except Exception: pass
            bot.answer_callback_query(c.id, "Выведен на линию (смена 12ч)"); txt, kb = _drv_view()
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d == "adm_add":
            _adm_state[admin_id] = "add"
            return bot.edit_message_text("➕ Отправьте: <b>Телефон Имя</b>\nПример: <code>+79001234567 Иван</code>", c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Отмена", callback_data="adm_drv")))
        if d == "adm_del":
            c2 = sqlite3.connect(DB); rows = c2.execute("SELECT code, name, COALESCE(phone,'') FROM drivers ORDER BY name").fetchall(); c2.close()
            kb = types.InlineKeyboardMarkup(row_width=1)
            for code, name, ph in rows: kb.add(types.InlineKeyboardButton(f"❌ {name} ({ph})", callback_data=f"adm_delok:{code}"))
            kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_drv"))
            return bot.edit_message_text("🗑 <b>Удалить водителя:</b>", c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d.startswith("adm_delok:"):
            code = d.split(":", 1)[1]; c2 = sqlite3.connect(DB)
            c2.execute("DELETE FROM cars WHERE d_code=?", (code,)); c2.execute("DELETE FROM drivers WHERE code=?", (code,)); c2.commit(); c2.close()
            try: sync_fleet()
            except Exception: pass
            bot.answer_callback_query(c.id, "Удалён"); txt, kb = _drv_view()
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d == "adm_surge" or d.startswith("adm_set_s:"):
            if d.startswith("adm_set_s:"): set_surge_mult(float(d.split(":", 1)[1])); bot.answer_callback_query(c.id, "Коэффициент обновлён!")
            cur = get_surge_mult(); kb = types.InlineKeyboardMarkup(row_width=3)
            kb.add(*[types.InlineKeyboardButton(f"{'✅ ' if abs(cur-m)<0.01 else ''}{m:.1f}x", callback_data=f"adm_set_s:{m}") for m in (1.0, 1.1, 1.2, 1.3, 1.5, 2.0)])
            kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
            return bot.edit_message_text(f"📈 <b>Коэффициент тарифа: {cur:.1f}x</b>", c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d == "adm_ords" or d.startswith("adm_kill:"):
            if d.startswith("adm_kill:"):
                oid = int(d.split(":", 1)[1])
                if oid in orders: orders[oid]['st'] = 'canc'; orders.pop(oid, None)
            act = [(k, v) for k, v in orders.items() if v.get('st') not in ('done', 'canc')]
            kb = types.InlineKeyboardMarkup(row_width=1); lines = [f"📋 <b>Активные заказы ({len(act)}):</b>"]
            for k, v in act: lines.append(f"• #{k}: {v.get('fr','?')} → {v.get('to','?')} ({v.get('fare','?')} ₽)"); kb.add(types.InlineKeyboardButton(f"❌ Снять #{k}", callback_data=f"adm_kill:{k}"))
            kb.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home"))
            return bot.edit_message_text("\n".join(lines), c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=kb)
        if d == "adm_stat":
            now = int(time.time()); c2 = sqlite3.connect(DB)
            d1 = c2.execute("SELECT COUNT(*), COALESCE(SUM(fare),0), COALESCE(SUM(km),0) FROM trip_history WHERE st='done' AND ts>=?", (now - 86400,)).fetchone()
            d30 = c2.execute("SELECT COUNT(*), COALESCE(SUM(fare),0), COALESCE(SUM(km),0) FROM trip_history WHERE st='done' AND ts>=?", (now - 2592000,)).fetchone(); c2.close()
            txt = f"📊 <b>Выручка:</b>\n• 24ч: {d1[0]} зак. | {round(d1[1])} ₽ | {round(d1[2],1)} км\n• 30д: {d30[0]} зак. | {round(d30[1])} ₽ | {round(d30[2],1)} км"
            return bot.edit_message_text(txt, c.message.chat.id, c.message.message_id, parse_mode="HTML", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("⬅️ Назад", callback_data="adm_home")))
        if d == "adm_bak":
            os.makedirs("/opt/taxi/web/bak_work", exist_ok=True); ts = time.strftime("%Y%m%d_%H%M")
            shutil.copyfile(DB, f"/opt/taxi/web/bak_work/taxi_{ts}.db")
            return bot.answer_callback_query(c.id, f"Бэкап {ts} сохранён!", show_alert=True)
