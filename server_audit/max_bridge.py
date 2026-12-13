import asyncio, json, re, threading
import aiomax
from aiomax import buttons

MAX_BOT = None
MAX_LOOP = None

def clean_ph(p):
    d = "".join(ch for ch in str(p or "") if ch.isdigit())
    return d[-10:] if len(d) >= 10 else ""

def get_global_active(dbc, orders, uid, msgr):
    c = dbc()
    row = c.execute("SELECT phone FROM passengers WHERE uid=? AND msgr=?", (uid, msgr)).fetchone()
    ph = clean_ph(row[0]) if row else ""
    linked_uids = {uid}
    if ph:
        for r in c.execute("SELECT uid, phone FROM passengers WHERE phone != ''").fetchall():
            if clean_ph(r[1]) == ph: linked_uids.add(r[0])
    c.close()
    return sum(1 for o in orders.values() if o.get('pid') in linked_uids and o.get('st') in ('search', 'acc'))

def extract_phone_from_msg(msg):
    atts = getattr(msg.body, 'attachments', None) or []
    for att in atts:
        if 'contact' in str(type(att)).lower() or getattr(att, 'type', '') == 'contact':
            raw = str(getattr(att, '__dict__', '')) + " " + str(getattr(getattr(att, 'payload', None), '__dict__', ''))
            digits = "".join(ch for ch in raw if ch.isdigit())
            m = re.search(r'[78]9\d{9}', digits)
            return m.group(0)[-10:] if m else ""
    return ""

def sync_max_edit(m_obj, new_text):
    if not MAX_BOT or not MAX_LOOP or not m_obj: return
    async def _edit():
        uid_m, msg_o = m_obj if isinstance(m_obj, tuple) else (None, m_obj)
        try: await msg_o.delete()
        except Exception:
            try: await msg_o.edit(text=new_text, keyboard=None)
            except Exception: pass
        if uid_m and new_text:
            try: await MAX_BOT.send_message(user_id=int(uid_m), text=new_text)
            except Exception: pass
    asyncio.run_coroutine_threadsafe(_edit(), MAX_LOOP)

def sync_max_send(user_id, text, kb=None, cancel_oid=None, **kwargs):
    if not MAX_BOT or not MAX_LOOP or not user_id: return
    async def _send():
        try:
            use_kb = kb
            if use_kb is None:
                m_id = re.search(r"#(\d+)", str(text))
                oid_m = cancel_oid or (int(m_id.group(1)) if m_id else None)
                if oid_m:
                    use_kb = buttons.KeyboardBuilder()
                    if "на месте" in str(text).lower():
                        use_kb.row(buttons.CallbackButton("🚶 Выхожу", f"mpout_{oid_m}"))
                    use_kb.row(buttons.CallbackButton("➕ Остановка", f"mpstop_{oid_m}"), buttons.CallbackButton("🏁 Сменить адрес", f"mpreq_{oid_m}"))
                    if cancel_oid:
                        use_kb.row(buttons.CallbackButton("❌ Отменить заказ", f"mpc_{cancel_oid}"))
            await MAX_BOT.send_message(user_id=int(user_id), text=text, keyboard=use_kb)
        except Exception: pass
    asyncio.run_coroutine_threadsafe(_send(), MAX_LOOP)

def sync_max_pub(oid, order_obj, max_uids):
    if not MAX_BOT or not MAX_LOOP or not max_uids: return
    async def _send_all():
        mkb = buttons.KeyboardBuilder()
        mkb.add(buttons.CallbackButton("✅ Принять заказ", f"mtake_{oid}"))
        order_obj['max_msgs'] = []
        import re as _re
        _mp = _re.search(r'(\d+)\s*₽', str(order_obj.get('tn', '')))
        _pv = float(_mp.group(1)) if _mp else 0
        _kv = float(order_obj.get('km') or 0)
        _pkm = f' · {round(_pv/_kv, 1)} ₽/км' if (_pv > 0 and _kv > 0) else ''
        km_s = f' ({_kv} км{_pkm})' if _kv > 0 else ''
        for du in set(max_uids):
            try:
                sent = await MAX_BOT.send_message(
                    user_id=int(du),
                    text=f"🔥 ЗАКАЗ #{oid} | {order_obj['tn']}{km_s}\n🟢 Откуда: {order_obj['fr']}\n🔴 Куда: {order_obj['to']}\n👤 Клиент: {order_obj['pn']}",
                    keyboard=mkb
                )
                if sent: order_obj['max_msgs'].append((int(du), sent))
            except Exception: pass
    asyncio.run_coroutine_threadsafe(_send_all(), MAX_LOOP)

def sync_max_drv_req(*a, **k): return {}
def sync_max_finish(*a, **k): return {}

def start_max_loop(max_token, dbc, get_drv, orders, tg_bot, admin_id, next_oid, pub_order, notify_passenger=None, online_cars_count=None):
    global MAX_BOT, MAX_LOOP
    import sys
    B = sys.modules.get('__main__')
    MAX_BOT = aiomax.Bot(max_token, use_certificate=True)
    max_drafts = {}

    def main_kb(uid):
        kb = buttons.KeyboardBuilder()
        kb.row(buttons.CallbackButton("🔄 Начать работу", "m_restart"))
        if get_global_active(dbc, orders, uid, "max") < 2:
            kb.row(buttons.CallbackButton("🚕 Заказать такси (MAX)", "m_order"))
        kb.row(buttons.CallbackButton("💺 Кабинет пассажира", "m_pcab"))
        d, _ = get_drv(uid, "max")
        if d:
            kb.row(buttons.CallbackButton("🚘 Кабинет водителя", "m_dcab"))
            lbl = "🔴 Уйти с линии (MAX)" if d[5] == 1 else "🟢 Выйти на линию (MAX)"
            kb.row(buttons.CallbackButton(lbl, "m_line"))
        return kb

    def menu_text(uid):
        act = get_global_active(dbc, orders, uid, "max")
        cnt = online_cars_count() if online_cars_count else 0
        if act >= 2:
            return "⚠️ Вы уже вызвали две машины (достигнут лимит). Кнопка нового заказа появится после завершения или отмены поездки."
        return f"🚖 Свободных машин на линии: {cnt}\nВыберите действие (активных заказов: {act} из 2):"

    def pax_active_kb(oid, st="search"):
        kb = buttons.KeyboardBuilder()
        if st == "arrived":
            kb.row(buttons.CallbackButton("🚶 Выхожу", f"mpout_{oid}"))
        kb.row(buttons.CallbackButton("➕ Остановка", f"mpstop_{oid}"), buttons.CallbackButton("🏁 Сменить адрес", f"mpreq_{oid}"))
        kb.row(buttons.CallbackButton("✂️ Убрать точку", f"mpdel_{oid}"), buttons.CallbackButton("❌ Отменить заказ", f"mpc_{oid}"))
        return kb

    def drv_active_kb(oid, o):
        kb = buttons.KeyboardBuilder()
        if B and hasattr(B, 'build_ynavi_url'):
            kb.row(buttons.LinkButton("🧭 Яндекс.Навигатор", B.build_ynavi_url(o)))
        kb.row(buttons.CallbackButton("📍 На месте", f"mds_{oid}_arr"), buttons.CallbackButton("🚀 Поехали", f"mds_{oid}_go"))
        kb.row(buttons.CallbackButton("🏁 Завершить", f"mds_{oid}_end"), buttons.CallbackButton("❌ Отмена", f"mdc_{oid}"))
        return kb

    @MAX_BOT.on_bot_start()
    async def on_start(pd):
        uid = pd.user_id
        name = pd.user.name or "Клиент MAX"
        c = dbc(); c.execute("INSERT OR IGNORE INTO passengers (uid,msgr,name) VALUES (?,?,?)", (uid, 'max', name)); c.commit(); c.close()
        max_drafts.pop(uid, None)
        await pd.send(f"👋 Такси «Север-Юг» (MAX)\n{menu_text(uid)}", keyboard=main_kb(uid))

    def norm_pol(a):
        al = a.lower()
        cities = ("полевск", "екатеринбург", "екб", "сысерт", "ревд", "дегтяр", "мраморск", "косой брод", "полднев", "зюзельск", "курганов", "станционн")
        return a if any(c in al for c in cities) else f"Полевской, {a}"

    def calc_max_prices(pts):
        if B and hasattr(B, 'calc_route_info') and hasattr(B, 'calc_fare_new'):
            try:
                npts = [norm_pol(x) for x in pts]
                ri = B.calc_route_info(npts)
                if ri:
                    km_v, min_v, del_v = ri
                    st = max(0, len(npts) - 2)
                    p_ec = B.calc_fare_new("econom", km_v, min_v, del_v, st, npts[0])
                    p_cm = B.calc_fare_new("comfort", km_v, min_v, del_v, st, npts[0])
                    return round(km_v, 1), round(min_v), min_v, p_ec, p_cm
            except Exception as e:
                print("MAX_PRICE_ERR:", e)
        return 0, 0, 0, 150, 225

    @MAX_BOT.on_message()
    async def on_msg(msg):
        uid = msg.sender.user_id
        name = msg.sender.name or "Клиент MAX"
        txt = (msg.body.text or "").strip()
        c = dbc(); c.execute("INSERT OR IGNORE INTO passengers (uid,msgr,name) VALUES (?,?,?)", (uid, 'max', name)); c.commit(); c.close()

        ph_att = extract_phone_from_msg(msg)
        if ph_att:
            c = dbc(); c.execute("UPDATE passengers SET phone=? WHERE uid=? AND msgr='max'", (ph_att, uid)); c.commit(); c.close()
            if get_global_active(dbc, orders, uid, "max") >= 2:
                max_drafts.pop(uid, None)
                return await msg.send(menu_text(uid), keyboard=main_kb(uid))
            max_drafts[uid] = {}
            return await msg.send("✅ Телефон сохранён!\nℹ️ Одновременно можно оформить не более 2 заказов.\n\n📍 Напишите адрес подачи (Откуда):")

        if not txt: return
        if txt == "/id": return await msg.send(f"Ваш MAX ID: {uid}")
        if txt == "/start":
            max_drafts.pop(uid, None)
            return await msg.send(f"👋 Такси «Север-Юг» (MAX)\n{menu_text(uid)}", keyboard=main_kb(uid))

        dr = max_drafts.get(uid)
        if dr and dr.get("wait_phone"):
            if len(clean_ph(txt)) >= 10:
                c = dbc(); c.execute("UPDATE passengers SET phone=? WHERE uid=? AND msgr='max'", (txt, uid)); c.commit(); c.close()
                if get_global_active(dbc, orders, uid, "max") >= 2:
                    max_drafts.pop(uid, None)
                    return await msg.send(menu_text(uid), keyboard=main_kb(uid))
                max_drafts[uid] = {}
                return await msg.send("✅ Телефон сохранён!\n📍 Напишите адрес подачи (Откуда):")
            return await msg.send("⚠️ Введите номер телефона цифрами (например: 89001234567) или нажмите кнопку «Поделиться телефоном»:")

        if dr and dr.get("edit_oid"):
            oid = dr["edit_oid"]; mode = dr.get("edit_mode", "chg")
            max_drafts.pop(uid, None)
            o = orders.get(oid)
            if not o or o.get("st") in ("canc", "done"):
                return await msg.send("⚠️ Заказ уже завершён или отменён.", keyboard=main_kb(uid))
            if B and hasattr(B, 'tg_pax_req_step'):
                B.tg_pax_req_step(txt, oid, is_stop=(mode == "stop"))
                return await msg.send("⏳ Запрос на изменение маршрута отправлен водителю.", keyboard=pax_active_kb(oid, o.get("st", "search")))
            return

        if uid in max_drafts and "fr" not in max_drafts[uid]:
            max_drafts[uid]["fr"] = txt
            return await msg.send("🏁 Куда едем? Напишите конечный адрес:")

        if uid in max_drafts and ("to" not in max_drafts[uid] or max_drafts[uid].get("add_more")):
            pts = max_drafts[uid].setdefault("pts", [])
            pts.append(txt)
            max_drafts[uid]["to"] = " -> ".join(pts)
            max_drafts[uid]["add_more"] = False
            all_pts = [max_drafts[uid]["fr"]] + pts
            km, mn, mv, p_ec, p_cm = calc_max_prices(all_pts)
            max_drafts[uid].update({"km": km, "min": mn, "min_v": mv, "p_ec": p_ec, "p_cm": p_cm})
            km_s = f" (~{km} км)" if km else ""
            tkb = buttons.KeyboardBuilder()
            tkb.row(buttons.CallbackButton("➕ Добавить ещё адрес", "m_add_pt"))
            tkb.row(buttons.CallbackButton(f"Эконом ({p_ec} ₽)", "mtar_econom"), buttons.CallbackButton(f"Комфорт ({p_cm} ₽)", "mtar_comfort"))
            tkb.row(buttons.CallbackButton("📦 Курьер / Доставка", "mtar_courier"))
            return await msg.send(f"📍 Маршрут: {max_drafts[uid]['fr']} -> {max_drafts[uid]['to']}{km_s}\nДобавьте адрес или выберите тариф:", keyboard=tkb)

        await msg.send(f"👋 Такси «Север-Юг» (MAX)\n{menu_text(uid)}", keyboard=main_kb(uid))

    @MAX_BOT.on_button_callback()
    async def on_cb(cb):
        pl = cb.payload or ""; uid = cb.user.user_id
        if pl == "m_restart":
            max_drafts.pop(uid, None)
            return await cb.send(f"👋 Такси «Север-Юг» (MAX)\n{menu_text(uid)}", keyboard=main_kb(uid))
        elif pl == "m_pcab":
            txt = B.get_pax_cabinet_text(uid, "max").replace("*", "").replace("`", "") if (B and hasattr(B, "get_pax_cabinet_text")) else "Нет данных"
            return await cb.send(txt, keyboard=main_kb(uid))
        elif pl == "m_dcab":
            txt = B.get_driver_cabinet_text(uid, "max").replace("*", "").replace("`", "") if (B and hasattr(B, "get_driver_cabinet_text")) else "Нет данных"
            return await cb.send(txt, keyboard=main_kb(uid))
        elif pl == "m_order":
            c = dbc(); p = c.execute("SELECT blocked,reason,phone FROM passengers WHERE uid=? AND msgr='max'", (uid,)).fetchone(); c.close()
            if p and str(p[0]).lower() == "да": return await cb.send(f"⛔ Доступ ограничен: {p[1]}")
            if get_global_active(dbc, orders, uid, "max") >= 2: return await cb.send(menu_text(uid), keyboard=main_kb(uid))
            if not (p and clean_ph(p[2])):
                max_drafts[uid] = {"wait_phone": True}
                pkb = buttons.KeyboardBuilder(); pkb.add(buttons.ContactButton("📱 Поделиться телефоном"))
                return await cb.send("📱 Нажмите «Поделиться телефоном» или напишите номер цифрами:", keyboard=pkb)
            max_drafts[uid] = {}
            cnt = online_cars_count() if online_cars_count else 0
            return await cb.send(f"🟢 Свободных машин на линии: {cnt}\nℹ️ Одновременно можно оформить не более 2 заказов.\n\n📍 Напишите адрес подачи (Откуда):")
        elif pl == "m_add_pt":
            if uid not in max_drafts: return await cb.send("Сначала нажмите «Заказать такси».", keyboard=main_kb(uid))
            max_drafts[uid]["add_more"] = True
            return await cb.send("📍 Напишите следующий адрес маршрута:")
        elif pl.startswith("mtar_"):
            tc = pl.split("_", 1)[1]; dt = max_drafts.pop(uid, None)
            if not dt or "to" not in dt: return await cb.send("Сначала укажите адреса.", keyboard=main_kb(uid))
            p_ec, p_cm, km = dt.get("p_ec", 150), dt.get("p_cm", 225), dt.get("km", 0)
            tn = f"Комфорт ({p_cm} ₽)" if tc == "comfort" else ("Курьер / Доставка" if tc == "courier" else f"Эконом ({p_ec} ₽)")
            oid = next_oid()
            pr = p_cm if tc == "comfort" else p_ec
            pkm = pr
            orders[oid] = {"pid": uid, "p_plat": "max", "pn": f"{cb.user.name or 'Клиент'} (MAX)", "pm": None, "fr": dt["fr"], "to": dt["to"], "tn": tn, "tc": tc, "km": km, "min": dt.get("min", 0), "min_v": dt.get("min_v", 0), "pkm": pkm, "st": "search", "did": None, "msgs": [], "max_msgs": []}
            await cb.send(f"✅ Заказ #{oid} оформлен!\n🟢 {dt['fr']} ➡️ 🔴 {dt['to']}\n🚘 {tn}\n⏳ Ищем машину...", keyboard=pax_active_kb(oid, "search"))
            await cb.send(menu_text(uid), keyboard=main_kb(uid))
            pub_order(oid)
        elif pl == "m_line":
            d, _ = get_drv(uid, "max")
            if not d or d[4] != 1: return await cb.send("⏳ Профиль водителя не одобрен.")
            nst = 0 if d[5] == 1 else 1
            c = dbc(); c.execute("UPDATE drivers SET on_line=? WHERE code=?", (nst, d[0])); c.commit(); c.close()
            await cb.send("🟢 Вы на линии!" if nst == 1 else "🔴 Вы ушли с линии.", keyboard=main_kb(uid))

        elif pl.startswith("mtake_"):
            oid = int(pl.split("_")[1]); o = orders.get(oid)
            if not o or o["st"] != "search": return await cb.answer(notification="Уже забрали!")
            d, car = get_drv(uid, "max")
            if not d or d[4] != 1: return await cb.answer(notification="⛔ Нет доступа!")
            if any(x.get("did") == uid and x.get("st") == "acc" for x in orders.values()):
                return await cb.answer(notification="⛔ Сначала завершите текущий заказ!")
            o["st"], o["did"], o["d_plat"] = "acc", uid, "max"
            dn = str(d[1]).split()[0]; dp = d[2]
            cs = f"{car[1]} {car[0]} • {car[2]}" if car else "Авто уточняется"
            for mo in o.get("max_msgs", ()): sync_max_edit(mo, f"🤝 Заказ #{oid} забрал {dn} (MAX)")
            for cid, mid in o.get("msgs", ()):
                try: tg_bot.edit_message_text(f"🤝 **Заказ #{oid} забрал {dn} (MAX)**", chat_id=cid, message_id=mid, parse_mode="Markdown")
                except Exception: pass
            if o.get("p_plat") == "max":
                await MAX_BOT.send_message(user_id=int(o["pid"]), text=f"🚕 Машина назначена! (#{oid})\n🚘 {cs}\n👤 {dn} ({dp})\n📍 Едет на: {o['fr']}", keyboard=pax_active_kb(oid, "acc"))
            elif o.get("p_plat") == "tg" and o.get("pm"):
                from telebot import types
                kb = types.InlineKeyboardMarkup(); kb.add(types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"pc_{oid}"))
                tg_bot.edit_message_text(f"🚕 **Машина назначена! (#{oid})**\n🚘 **{cs}**\n👤 {dn} ({dp})\n📍 Едет на: `{o['fr']}`", chat_id=o["pid"], message_id=o["pm"], reply_markup=kb, parse_mode="Markdown")
            await cb.send(f"🚘 Заказ #{oid}\n🟢 {o['fr']} ➡️ 🔴 {o['to']}\n💰 {o['tn']}", keyboard=drv_active_kb(oid, o))
        elif pl.startswith("mpout_"):
            oid = int(pl.split("_")[1]); o = orders.get(oid)
            if o and o.get("st") == "arrived" and o.get("did") and B and hasattr(B, "notify_driver_text"):
                B.notify_driver_text(o, f"🚶 Пассажир выходит по заказу #{oid}!")
                await cb.answer(notification="Водитель уведомлён!")
        elif pl.startswith("mpstop_") or pl.startswith("mpreq_"):
            oid = int(pl.split("_")[1]); o = orders.get(oid)
            if o and o.get("st") not in ("canc", "done"):
                mode = "stop" if pl.startswith("mpstop_") else "chg"
                max_drafts[uid] = {"edit_oid": oid, "edit_mode": mode}
                await cb.send("📍 Напишите адрес остановки:" if mode == "stop" else "🏁 Напишите новый конечный адрес:")
        elif pl.startswith("mpdel_"):
            oid = int(pl.split("_")[1]); o = orders.get(oid)
            if o and o.get("st") not in ("canc", "done") and B and hasattr(B, "apply_instant_pax_del"):
                pts = [x.strip() for x in str(o.get("to", "")).split("->") if x.strip()]
                if len(pts) < 2: return await cb.answer(notification="Нет лишних точек!")
                rem = pts.pop(-2)
                B.apply_instant_pax_del(o, " -> ".join(pts), rem)
                await cb.send(f"✂️ Точка «{rem}» удалена. Включён таксометр.", keyboard=pax_active_kb(oid, o.get("st", "search")))

        elif pl.startswith("mds_"):
            pts = pl.split("_"); act, oid = pts[-1], int(pts[-2]); o = orders.get(oid)
            if not o or o["st"] in ("canc", "done"): return await cb.answer(notification="Неактивен!")
            if act == "arr":
                o["st"] = "arrived"
                if o.get("p_plat") == "max": await MAX_BOT.send_message(user_id=int(o["pid"]), text=f"📍 Водитель на месте! (#{oid})", keyboard=pax_active_kb(oid, "arrived"))
                elif o.get("p_plat") == "tg": tg_bot.send_message(o["pid"], f"📍 **Водитель на месте!** (#{oid})", parse_mode="Markdown")
            elif act == "go":
                o["st"] = "riding"
                if o.get("p_plat") == "max": await MAX_BOT.send_message(user_id=int(o["pid"]), text=f"▶️ Поехали! Едем на: {o['to']}\n{menu_text(o['pid'])}", keyboard=pax_active_kb(oid, "riding"))
                elif o.get("p_plat") == "tg": tg_bot.send_message(o["pid"], f"▶️ **Поехали!** Едем на `{o['to']}`.", parse_mode="Markdown")
            elif act == "end":
                o["st"] = "done"; orders.pop(oid, None)
                if B and hasattr(B, "log_driver_trip") and o.get("did"): B.log_driver_trip(o, o["did"], "max", "done")
                await cb.send(f"🏁 Заказ #{oid} завершён!", keyboard=main_kb(uid))
                if o.get("p_plat") == "max": await MAX_BOT.send_message(user_id=int(o["pid"]), text=f"🏁 Вы приехали! (#{oid}) Спасибо!\n{menu_text(o['pid'])}", keyboard=main_kb(o["pid"]))
                elif o.get("p_plat") == "tg" and o.get("pm"): tg_bot.edit_message_text(f"🏁 **Вы приехали! (#{oid})** Спасибо!", chat_id=o["pid"], message_id=o["pm"], parse_mode="Markdown")
        elif pl.startswith("mdc_"):
            oid = int(pl.split("_")[1]); o = orders.get(oid)
            if o and o["st"] in ("acc", "arrived", "riding"):
                o["st"], o["did"] = "search", None
                await cb.send(f"❌ Заказ #{oid} возвращён в эфир.", keyboard=main_kb(uid))
                if o.get("p_plat") == "max": await MAX_BOT.send_message(user_id=int(o["pid"]), text=f"⚠️ Водитель отменил заказ #{oid}. Ищем другую машину...")
                pub_order(oid)
        elif pl.startswith("mpc_"):
            oid = int(pl.split("_")[1]); o = orders.get(oid)
            if o and o["st"] not in ("canc", "done"):
                o["st"] = "canc"; orders.pop(oid, None)
                await cb.send(f"🚫 Заказ #{oid} отменён.\n{menu_text(uid)}", keyboard=main_kb(uid))
                for mo in o.get("max_msgs", ()): sync_max_edit(mo, f"🚫 ЗАКАЗ #{oid} ОТМЕНЁН ПАССАЖИРОМ")
                for cid, mid in o.get("msgs", ()):
                    try: tg_bot.edit_message_text(f"🚫 **ЗАКАЗ #{oid} ОТМЕНЁН ПАССАЖИРОМ**", chat_id=cid, message_id=mid, parse_mode="Markdown")
                    except Exception: pass

    def run_bg():
        global MAX_LOOP
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        MAX_LOOP = loop
        print("МАХ-близнец (aiomax) запущен...")
        loop.run_until_complete(MAX_BOT.start_polling())

    threading.Thread(target=run_bg, daemon=True).start()
