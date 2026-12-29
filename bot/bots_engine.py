
def _clean_phrase(t):
    return re.sub(r'(\d)(до|на|в|во|к)\s+', r'\1 \2 ', str(t or '').strip(), flags=re.I)


WELCOME_GUIDE = (
    "🚘 «Север-Юг» · Заказ авто в Полевском\n\n"
    "📌 Как вызвать машину:\n"
    "Напишите или отправьте голосовым сообщением маршрут одной фразой — например:\n"
    "• «Ленина 10 на Коммунистическую 15»\n"
    "• «От Ленина 1 до ТЦ Палермо за 200»\n\n"
    "После расчёта выберите тариф (Эконом, Комфорт или Доставка) и нажмите «Вызвать»."
)

import asyncio, re, threading, time
from telebot import types
from aiomax import buttons
import smart_order_ext as soe
import bot_shared as sh

LEGAL_TEXT = (
    "📄 Правовая информация и документы «Север-Юг»\n\n"
    "1. Договор фрахтования (№ 259-ФЗ):\n"
    "Оформляя заказ авто в мессенджере, на сайте или в приложении, пассажир заключает публичный договор фрахтования легкового автомобиля.\n\n"
    "2. Политика ПДн (№ 152-ФЗ):\n"
    "Нажимая кнопку вызова, вы соглашаетесь на обработку номера телефона и маршрута для исполнения заказа и формирования Заказ-наряда.\n\n"
    "3. Перевозки и чеки (№ 580-ФЗ и № 54-ФЗ):\n"
    "Перевозки выполняются уполномоченными перевозчиками и самозанятыми водителями в соответствии с законодательством РФ.\n\n"
    "🌐 Полные тексты документов и Заказ-наряд: https://север-юг.online"
)

LAW_NOTE = "\n\n📜 Нажимая кнопку вызова, вы принимаете Договор фрахтования (259-ФЗ) и Политику ПДн (152-ФЗ)."
DRAFTS = {}

def tg_ctrl_kb(oid, can_cancel=True):
    kb = types.InlineKeyboardMarkup()
    if can_cancel:
        kb.row(types.InlineKeyboardButton("🚶 Выхожу к машине", callback_data=f"eng_out_{oid}"),
               types.InlineKeyboardButton("❌ Отменить заказ", callback_data=f"eng_can_{oid}"))
    else:
        kb.row(types.InlineKeyboardButton("🚶 Выхожу к машине", callback_data=f"eng_out_{oid}"))
    return kb

def max_ctrl_kb(oid, can_cancel=True):
    kb = buttons.KeyboardBuilder()
    if can_cancel:
        kb.row(buttons.CallbackButton("🚶 Выхожу к машине", f"meng_out_{oid}"),
               buttons.CallbackButton("❌ Отменить заказ", f"meng_can_{oid}"))
    else:
        kb.row(buttons.CallbackButton("🚶 Выхожу к машине", f"meng_out_{oid}"))
    return kb

def find_active(B, uid, plat):
    for k, o in list(B.orders.items()):
        if str(o.get("cid") or o.get("pid")) == str(uid) and str(o.get("p_plat") or o.get("src") or "").lower() == plat:
            if o.get("st") in ("open", "search", "taken", "arrived", "arr", "riding"):
                return k, o
    return None, None

def start_wait_notify(B, oid):
    def _run():
        o = B.orders.get(oid)
        if not o: return
        fm = 6 if o.get("tc") in ("comfort", "comfort_plus") else 3
        rt = 6 if o.get("tc") in ("comfort", "comfort_plus") else 5
        time.sleep(fm * 60)
        o2 = B.orders.get(oid)
        if not o2 or o2.get("st") not in ("arrived", "arr"): return
        src = str(o2.get("p_plat") or o2.get("src") or "").lower()
        cid = o2.get("cid") or o2.get("pid")
        msg_w = f"⏳ Бесплатное время ожидания ({fm} мин) по заказу #{oid} истекло — началось платное ожидание ({rt} ₽/мин)."
        try:
            if src == "tg" and cid: B.bot.send_message(int(cid), msg_w, reply_markup=tg_ctrl_kb(oid, True))
            elif src == "max" and cid:
                import max_bridge as mb
                asyncio.run_coroutine_threadsafe(mb.MAX_BOT.send_message(user_id=int(cid), text=msg_w, keyboard=max_ctrl_kb(oid, True)), mb.MAX_LOOP)
        except Exception: pass
    threading.Thread(target=_run, daemon=True).start()

def build_card_data(fr, to, c1, c2, km, mn, user_p):
    ts = sh.calc_tariffs(km, mn)
    p_ec = ts['econom']
    r_info = f"📏 Маршрут: {km} км (~{int(round(mn))} мин)\n" if km > 0 else ""
    is_ekb = any(w in f"{fr} {to}".lower() for w in ('екб', 'екатеринбург', 'кольцово', 'арамиль', 'пышма', 'березовск', 'берёзовск'))
    if user_p is not None:
        if int(user_p) >= p_ec:
            txt = f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to}\n{r_info}💰 Стоимость: {user_p} ₽{LAW_NOTE}"
            btns = [(f"✅ Вызвать за {user_p} ₽", "go_custom"), ("❌ Отмена", "go_no")]
        else:
            txt = (f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to}\n{r_info}"
                   f"💡 Указанная цена ({user_p} ₽) ниже минимальной расчётной стоимости по тарифу Эконом ({p_ec} ₽) — поиск машины может занять больше времени. Рекомендуем выбрать цену сервиса ({p_ec} ₽).{LAW_NOTE}")
            btns = [(f"✅ По тарифу Эконом · {p_ec} ₽", "go_econom"), (f"Вызвать за мою цену · {user_p} ₽", "go_custom"), ("❌ Отмена", "go_no")]
    else:
        txt = f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to}\n{r_info}💰 Тариф Эконом: {p_ec} ₽ (или выберите другой тариф):{LAW_NOTE}"
        btns = [(f"✅ Вызвать · Эконом {p_ec} ₽", "go_econom"), (f"Комфорт {ts['comfort']} ₽", "go_comfort")]
        if is_ekb:
            btns.append((f"Комфорт+ {ts['comfort_plus']} ₽", "go_comfort_plus"))
        btns.extend([(f"📦 Доставка {ts['delivery']} ₽", "go_delivery"), ("❌ Отмена", "go_no")])
    return txt, btns, ts

def send_tg_card(B, uid, dr):
    txt, btns, ts = build_card_data(dr['fr'], dr['to'], dr.get('c1'), dr.get('c2'), dr.get('km', 0), dr.get('mn', 0), dr.get('user_price'))
    dr['ts'] = ts
    kb = types.InlineKeyboardMarkup()
    if len(btns) == 5:
        kb.row(types.InlineKeyboardButton(btns[0][0], callback_data=f"eng_{btns[0][1]}"))
        kb.row(types.InlineKeyboardButton(btns[1][0], callback_data=f"eng_{btns[1][1]}"), types.InlineKeyboardButton(btns[2][0], callback_data=f"eng_{btns[2][1]}"))
        kb.row(types.InlineKeyboardButton(btns[3][0], callback_data=f"eng_{btns[3][1]}"), types.InlineKeyboardButton(btns[4][0], callback_data=f"eng_{btns[4][1]}"))
    elif len(btns) == 4:
        kb.row(types.InlineKeyboardButton(btns[0][0], callback_data=f"eng_{btns[0][1]}"))
        kb.row(types.InlineKeyboardButton(btns[1][0], callback_data=f"eng_{btns[1][1]}"), types.InlineKeyboardButton(btns[2][0], callback_data=f"eng_{btns[2][1]}"))
        kb.row(types.InlineKeyboardButton(btns[3][0], callback_data=f"eng_{btns[3][1]}"))
    else:
        for b_t, b_d in btns: kb.row(types.InlineKeyboardButton(b_t, callback_data=f"eng_{b_d}"))
    B.bot.send_message(uid, txt, reply_markup=kb)

async def send_max_card(msg, uid, dr):
    txt, btns, ts = build_card_data(dr['fr'], dr['to'], dr.get('c1'), dr.get('c2'), dr.get('km', 0), dr.get('mn', 0), dr.get('user_price'))
    dr['ts'] = ts
    kb = buttons.KeyboardBuilder()
    if len(btns) == 5:
        kb.row(buttons.CallbackButton(btns[0][0], f"meng_{btns[0][1]}"))
        kb.row(buttons.CallbackButton(btns[1][0], f"meng_{btns[1][1]}"), buttons.CallbackButton(btns[2][0], f"meng_{btns[2][1]}"))
        kb.row(buttons.CallbackButton(btns[3][0], f"meng_{btns[3][1]}"), buttons.CallbackButton(btns[4][0], f"meng_{btns[4][1]}"))
    elif len(btns) == 4:
        kb.row(buttons.CallbackButton(btns[0][0], f"meng_{btns[0][1]}"))
        kb.row(buttons.CallbackButton(btns[1][0], f"meng_{btns[1][1]}"), buttons.CallbackButton(btns[2][0], f"meng_{btns[2][1]}"))
        kb.row(buttons.CallbackButton(btns[3][0], f"meng_{btns[3][1]}"))
    else:
        for b_t, b_d in btns: kb.row(buttons.CallbackButton(b_t, f"meng_{b_d}"))
    await msg.send(txt, keyboard=kb)

def handle_tg_text(B, m, raw_txt):
    uid = m.chat.id
    if raw_txt in ("🔄 Начать работу", "/start"):
        DRAFTS.pop(("tg", uid), None)
        B.bot.send_message(uid, WELCOME_GUIDE, reply_markup=B.main_kb(uid)); return True
    if raw_txt == "📄 Правила и документы":
        B.bot.send_message(uid, LEGAL_TEXT); return True
    oid_a, o_a = find_active(B, uid, "tg")
    if o_a and o_a.get("st") in ("taken", "arrived", "arr", "riding"):
        o_a.setdefault("chat", []).append({"from": "pax", "text": raw_txt, "ts": int(time.time())})
        try: B.push_drv_feed()
        except Exception: pass
        try: B.push_web(f"o{oid_a}", {"text": raw_txt, "from": "pax", "ts": int(time.time())})
        except Exception: pass
        if o_a.get("did"):
            try: B.bot.send_message(int(o_a["did"]), f"💬 Пассажир (#{oid_a}): {raw_txt}")
            except Exception: pass
        B.bot.send_message(uid, f"💬 Сообщение отправлено водителю по заказу #{oid_a}."); return True
    key = ("tg", uid)
    dr = DRAFTS.get(key)
    if dr and dr.get('wait_to'):
        p_full = soe.parse_trip_phrase(_clean_phrase(raw_txt))
        if p_full and not p_full.get('single') and p_full.get('fr') and p_full.get('to'):
            _, c1, c2, km, mn = sh.calc_route(p_full['fr'], p_full['to'])
            DRAFTS[key] = {'fr': p_full['fr'], 'to': p_full['to'], 'c1': c1, 'c2': c2, 'km': km, 'mn': mn, 'user_price': p_full.get('price') or dr.get('user_price')}
            send_tg_card(B, uid, DRAFTS[key]); return True
        pr_new, to_c = soe.extract_price(raw_txt)
        to_c = re.sub(r'^(?:до|на|в|во|к|по адресу)\s+', '', to_c, flags=re.I).strip(' ,.-')
        if len(to_c) < 2: return False
        _, c1, c2, km, mn = sh.calc_route(dr['fr'], to_c)
        DRAFTS[key] = {'fr': dr['fr'], 'to': to_c, 'c1': c1, 'c2': c2, 'km': km, 'mn': mn, 'user_price': pr_new if pr_new else dr.get('user_price')}
        send_tg_card(B, uid, DRAFTS[key]); return True
    p = soe.parse_trip_phrase(_clean_phrase(raw_txt))
    if not p: return False
    if p.get('single'):
        DRAFTS[key] = {'fr': p['fr'], 'user_price': p.get('price'), 'wait_to': True}
        B.bot.send_message(uid, f"🟢 Адрес подачи: {p['fr']}\n🔴 Куда поедем? (текстом или голосом, можно сразу с ценой)"); return True
    _, c1, c2, km, mn = sh.calc_route(p['fr'], p['to'])
    DRAFTS[key] = {'fr': p['fr'], 'to': p['to'], 'c1': c1, 'c2': c2, 'km': km, 'mn': mn, 'user_price': p.get('price')}
    send_tg_card(B, uid, DRAFTS[key]); return True

def handle_tg_cb(B, c):
    data = str(getattr(c, 'data', ''))
    if not data.startswith('eng_'): return False
    try: B.bot.answer_callback_query(c.id)
    except Exception: pass
    uid = c.message.chat.id
    if data.startswith('eng_out_'):
        oid = int(data.split('_')[-1]); o = B.orders.get(oid)
        if o:
            o['pax_out'] = 1
            try: B.push_drv_feed()
            except Exception: pass
            if o.get('did'):
                try: B.bot.send_message(int(o['did']), f"🚶 Пассажир по заказу #{oid} ({o.get('fr','')}) выходит к машине!")
                except Exception: pass
        B.bot.send_message(uid, f"🚶 Вы сообщили водителю по заказу #{oid}, что выходите."); return True
    if data.startswith('eng_can_'):
        oid = int(data.split('_')[-1]); o = B.orders.get(oid)
        if not o or o.get('st') in ('riding', 'done', 'canc'):
            B.bot.send_message(uid, "Заказ уже выполняется или завершён."); return True
        try: B.bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=None)
        except Exception: pass
        B.orders.pop(oid, None)
        try: B.push_drv_feed()
        except Exception: pass
        if o.get('did'):
            try: B.bot.send_message(int(o['did']), f"❌ Заказ #{oid} ({o.get('fr','')}) отменён пассажиром.")
            except Exception: pass
        B.bot.send_message(uid, f"❌ Заказ #{oid} отменён.", reply_markup=B.main_kb(uid)); return True
    try: B.bot.edit_message_reply_markup(uid, c.message.message_id, reply_markup=None)
    except Exception: pass
    key = ('tg', uid)
    if data == 'eng_go_no':
        DRAFTS.pop(key, None); B.bot.send_message(uid, "❌ Заявка отменена."); return True
    dr = DRAFTS.pop(key, None)
    if not dr or not dr.get('fr') or not dr.get('to'):
        B.bot.send_message(uid, "Черновик устарел, введите маршрут заново."); return True
    t_map = {'eng_go_econom': ('econom', 'Эконом', dr['ts']['econom']), 'eng_go_comfort': ('comfort', 'Комфорт', dr['ts']['comfort']),
             'eng_go_comfort_plus': ('comfort_plus', 'Комфорт+', dr['ts']['comfort_plus']), 'eng_go_delivery': ('delivery', 'Доставка', dr['ts']['delivery']),
             'eng_go_custom': ('econom', 'Своя цена', int(dr.get('user_price') or dr['ts']['econom']))}
    tc, tname, pr = t_map.get(data, ('econom', 'Эконом', dr['ts']['econom']))
    ph = ""
    try:
        con = B.dbc(); r = con.execute("SELECT phone FROM passengers WHERE uid=? AND msgr='tg'", (uid,)).fetchone() or con.execute("SELECT phone FROM tg_users WHERE chat_id=?", (str(uid),)).fetchone(); con.close()
        if r and r[0]: ph = r[0]
    except Exception: pass
    oid = B.create_unified_order("tg", uid, getattr(c.from_user, 'first_name', None) or "Пассажир", ph, dr['fr'], dr['to'], pr, dr.get('c1'), dr.get('c2'), dr.get('km', 0))
    B.orders[oid]['tc'], B.orders[oid]['tn'] = tc, f"{tname} {pr} ₽"
    try: B.push_drv_feed()
    except Exception: pass
    B.bot.send_message(uid, f"✅ Заказ #{oid} ({tname}) отправлен в приложение водителей!\n🟢 {dr['fr']} → 🔴 {dr['to']} ({pr} ₽)\n⏳ Ожидайте назначения машины.", reply_markup=tg_ctrl_kb(oid, True))
    return True

async def handle_max_text(B, msg, uid, raw_txt, main_kb):
    if raw_txt in ("🔄 Начать работу", "/start"):
        DRAFTS.pop(("max", uid), None)
        await msg.send(WELCOME_GUIDE, keyboard=main_kb(uid)); return True
    if raw_txt == "📄 Правила и документы":
        await msg.send(LEGAL_TEXT, keyboard=main_kb(uid)); return True
    oid_a, o_a = find_active(B, uid, "max")
    if o_a and o_a.get("st") in ("taken", "arrived", "arr", "riding"):
        o_a.setdefault("chat", []).append({"from": "pax", "text": raw_txt, "ts": int(time.time())})
        try: B.push_drv_feed()
        except Exception: pass
        try: B.push_web(f"o{oid_a}", {"text": raw_txt, "from": "pax", "ts": int(time.time())})
        except Exception: pass
        if o_a.get("did"):
            try: B.bot.send_message(int(o_a["did"]), f"💬 Пассажир из MAX (#{oid_a}): {raw_txt}")
            except Exception: pass
        await msg.send(f"💬 Сообщение отправлено водителю по заказу #{oid_a}."); return True
    key = ("max", uid)
    dr = DRAFTS.get(key)
    if dr and dr.get('wait_to'):
        p_full = soe.parse_trip_phrase(_clean_phrase(raw_txt))
        if p_full and not p_full.get('single') and p_full.get('fr') and p_full.get('to'):
            _, c1, c2, km, mn = sh.calc_route(p_full['fr'], p_full['to'])
            DRAFTS[key] = {'fr': p_full['fr'], 'to': p_full['to'], 'c1': c1, 'c2': c2, 'km': km, 'mn': mn, 'user_price': p_full.get('price') or dr.get('user_price')}
            await send_max_card(msg, uid, DRAFTS[key]); return True
        pr_new, to_c = soe.extract_price(raw_txt)
        to_c = re.sub(r'^(?:до|на|в|во|к|по адресу)\s+', '', to_c, flags=re.I).strip(' ,.-')
        if len(to_c) < 2: return False
        _, c1, c2, km, mn = sh.calc_route(dr['fr'], to_c)
        DRAFTS[key] = {'fr': dr['fr'], 'to': to_c, 'c1': c1, 'c2': c2, 'km': km, 'mn': mn, 'user_price': pr_new if pr_new else dr.get('user_price')}
        await send_max_card(msg, uid, DRAFTS[key]); return True
    p = soe.parse_trip_phrase(_clean_phrase(raw_txt))
    if not p: return False
    if p.get('single'):
        DRAFTS[key] = {'fr': p['fr'], 'user_price': p.get('price'), 'wait_to': True}
        await msg.send(f"🟢 Адрес подачи: {p['fr']}\n🔴 Куда поедем? (текстом или голосом, можно сразу с ценой)"); return True
    _, c1, c2, km, mn = sh.calc_route(p['fr'], p['to'])
    DRAFTS[key] = {'fr': p['fr'], 'to': p['to'], 'c1': c1, 'c2': c2, 'km': km, 'mn': mn, 'user_price': p.get('price')}
    await send_max_card(msg, uid, DRAFTS[key]); return True

async def handle_max_cb(B, cb, uid, pl, main_kb):
    if pl == "m_legal":
        await cb.send(LEGAL_TEXT, keyboard=main_kb(uid)); return True
    if not pl.startswith('meng_'): return False
    if pl.startswith('meng_out_'):
        oid = int(pl.split('_')[-1]); o = B.orders.get(oid)
        if o:
            o['pax_out'] = 1
            try: B.push_drv_feed()
            except Exception: pass
            if o.get('did'):
                try: B.bot.send_message(int(o['did']), f"🚶 Пассажир по заказу #{oid} ({o.get('fr','')}) выходит к машине!")
                except Exception: pass
        await cb.send(f"🚶 Вы сообщили водителю по заказу #{oid}, что выходите.", keyboard=max_ctrl_kb(oid, True)); return True
    if pl.startswith('meng_can_'):
        oid = int(pl.split('_')[-1]); o = B.orders.get(oid)
        if not o or o.get('st') in ('riding', 'done', 'canc'):
            await cb.send("Заказ уже выполняется или завершён.", keyboard=main_kb(uid)); return True
        B.orders.pop(oid, None)
        try: B.push_drv_feed()
        except Exception: pass
        if o.get('did'):
            try: B.bot.send_message(int(o['did']), f"❌ Заказ #{oid} ({o.get('fr','')}) отменён пассажиром.")
            except Exception: pass
        await cb.send(f"❌ Заказ #{oid} отменён.", keyboard=main_kb(uid)); return True
    key = ('max', uid)
    if pl == 'meng_go_no':
        DRAFTS.pop(key, None); await cb.send("❌ Заявка отменена.", keyboard=main_kb(uid)); return True
    dr = DRAFTS.pop(key, None)
    if not dr or not dr.get('fr') or not dr.get('to'):
        await cb.send("Черновик устарел, введите маршрут заново.", keyboard=main_kb(uid)); return True
    t_map = {'meng_go_econom': ('econom', 'Эконом', dr['ts']['econom']), 'meng_go_comfort': ('comfort', 'Комфорт', dr['ts']['comfort']),
             'meng_go_comfort_plus': ('comfort_plus', 'Комфорт+', dr['ts']['comfort_plus']), 'meng_go_delivery': ('delivery', 'Доставка', dr['ts']['delivery']),
             'meng_go_custom': ('econom', 'Своя цена', int(dr.get('user_price') or dr['ts']['econom']))}
    tc, tname, pr = t_map.get(pl, ('econom', 'Эконом', dr['ts']['econom']))
    ph = ""
    try:
        con = B.dbc(); r = con.execute("SELECT phone FROM passengers WHERE uid=? AND msgr='max'", (uid,)).fetchone() or con.execute("SELECT phone FROM tg_users WHERE chat_id=?", (str(uid),)).fetchone(); con.close()
        if r and r[0]: ph = r[0]
    except Exception: pass
    oid = B.create_unified_order("max", uid, getattr(cb.user, 'name', None) or "Клиент (MAX)", ph, dr['fr'], dr['to'], pr, dr.get('c1'), dr.get('c2'), dr.get('km', 0))
    B.orders[oid]['tc'], B.orders[oid]['tn'] = tc, f"{tname} {pr} ₽"
    try: B.push_drv_feed()
    except Exception: pass
    await cb.send(f"✅ Заказ #{oid} ({tname}) отправлен в приложение водителей!\n🟢 {dr['fr']} → 🔴 {dr['to']} ({pr} ₽)\n⏳ Ожидайте назначения машины.", keyboard=max_ctrl_kb(oid, True))
    return True
