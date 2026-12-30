import events_ext
import apk_links
import support_ext
import asyncio, json, re, sqlite3, sys, threading, traceback
import aiomax
from aiomax import buttons
import bot_shared as _bsh
import smart_order_ext as _soe

DB = "/opt/taxi/web/taxi.db"
PUNY = "".join(["https://", "xn----ctbefb0ed3i", ".", "online"])
PAX_URL, DRV_URL = PUNY + "/", PUNY + "/driver.html"
DOM = "север-юг" + "." + "online"

WELCOME_MAX = (
    "👋 Добро пожаловать в сервис заказа авто «Север-Юг» (Полевской и область)!\n\n"
    "🚖 Как вызвать машину прямо здесь:\n"
    "Напишите маршрут одной фразой:\n"
    "• «Ленина 10 на Коммунистическую 15»\n"
    "• «От Ленина 1 до ТЦ Палермо за 200»\n\n"
    "📱 Приложения и сайт:\n"
    f"• Заказ авто на карте: https://{DOM}\n"
    f"• Подключение водителей: https://{DOM}/driver.html\n"
    f"• Документы и правила: https://{DOM}/legal.html"
)

LEGAL_MAX = (
    "📜 Правовая информация и документы «Север-Юг»\n\n"
    "1. Договор фрахтования (№ 259-ФЗ): публичный договор фрахтования легкового автомобиля.\n"
    "2. Политика ПДн (№ 152-ФЗ): согласие на обработку телефона и маршрута для исполнения заказа.\n"
    "3. Перевозки и чеки (№ 580-ФЗ, № 54-ФЗ): выполняются уполномоченными перевозчиками.\n\n"
    f"🌐 Полные тексты документов: https://{DOM}/legal.html"
)

MAX_BOT = None
MAX_LOOP = None
_drafts = {}

def _get_max_ph(uid):
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS passengers (uid INTEGER PRIMARY KEY, name TEXT, phone TEXT)")
    r = c.execute("SELECT phone FROM passengers WHERE uid=? LIMIT 1", (int(uid),)).fetchone()
    c.close()
    return clean_ph(r[0]) if (r and r[0]) else ""

def _save_max_ph(uid, uname, ph):
    ph = clean_ph(ph)
    if len(ph) < 10: return ""
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS passengers (uid INTEGER PRIMARY KEY, name TEXT, phone TEXT)")
    c.execute("INSERT OR REPLACE INTO passengers (uid, name, phone, msgr) VALUES (?, ?, ?, 'max')", (int(uid), str(uname or "Пассажир"), ph))
    c.execute("CREATE TABLE IF NOT EXISTS tg_users (phone TEXT PRIMARY KEY, chat_id TEXT, source TEXT)")
    c.execute("INSERT OR REPLACE INTO tg_users (phone, chat_id, source) VALUES (?, ?, 'max')", (ph, str(uid)))
    c.commit(); c.close()
    return ph

def clean_ph(p):
    d = "".join(c for c in str(p or "") if c.isdigit())
    return ("7" + d[1:]) if (len(d) == 11 and d[0] in ("7", "8")) else (("7" + d) if (len(d) == 10 and d[0] == "9") else d)

def get_global_active(dbc_fn, orders_dict, uid, plat):
    return sum(1 for o in orders_dict.values() if o.get("st") in ("search", "open", "acc", "arr", "riding") and o.get("pid") == uid and o.get("p_plat") == plat)

def _main_kb(uid=None):
    kb = buttons.KeyboardBuilder()
    kb.row(buttons.CallbackButton("🔄 Начать работу", "m_start"))
    _cb = getattr(buttons, "ContactButton", None)
    if _cb and not (uid and len(_get_max_ph(uid)) >= 10): kb.row(_cb("📱 Подтвердить номер для сайта"))
    kb.row(buttons.CallbackButton("🆘 Поддержка", "m_sup"), buttons.CallbackButton("📜 Правила и документы", "m_legal")); kb.row(buttons.CallbackButton("📲 Скачать приложение", "m_apk"))
    kb.row(buttons.LinkButton("📱 Пассажиру", url=PAX_URL), buttons.LinkButton("🚖 Водителю", url=DRV_URL))
    return kb

def pax_active_kb(oid, st="search"):
    kb = buttons.KeyboardBuilder()
    if st == "arrived":
        kb.row(buttons.CallbackButton("🚶 Выхожу к машине", f"mpout_{oid}"))
    if st in ("acc", "arrived", "riding"):
        kb.row(buttons.CallbackButton("💬 Написать водителю", f"mpchat_{oid}"))
        kb.row(buttons.CallbackButton("📄 Заказ-наряд (259-ФЗ)", f"mpwb_{oid}"))
    if st not in ("riding", "done", "canc"):
        kb.row(buttons.CallbackButton("❌ Отменить заказ", f"mpc_{oid}"))
    return kb

def sync_max_send_chat(uid, oid, text):
    if not MAX_BOT or not MAX_LOOP: return
    kb = buttons.KeyboardBuilder()
    kb.row(buttons.CallbackButton("💬 Ответить водителю", f"mpchat_{oid}"))
    try: asyncio.run_coroutine_threadsafe(MAX_BOT.send_message(text=str(text), user_id=int(uid), keyboard=kb), MAX_LOOP)
    except Exception: pass

def sync_max_send(uid, text, cancel_oid=None, chat_oid=None, **kwargs):
    if not MAX_BOT or not MAX_LOOP: return
    _oid_k = chat_oid or cancel_oid
    _st_k = "acc" if chat_oid else "search"
    try: asyncio.run_coroutine_threadsafe(MAX_BOT.send_message(text=str(text), user_id=int(uid), keyboard=pax_active_kb(_oid_k, _st_k) if _oid_k else None), MAX_LOOP)
    except Exception: pass

def sync_max_finish(uid, text, **kwargs): sync_max_send(uid, text)
def sync_max_edit(*a, **k): pass
def sync_max_pub(*a, **k): pass
def sync_max_drv_req(*a, **k): pass
def sync_max_upd(*a, **k): pass

def start_max_loop(*args, **kwargs):
    def _run():
        global MAX_BOT, MAX_LOOP
        try:
            tok = json.load(open("/opt/taxi/prod_tokens.json", encoding="utf-8"))["mx"]
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            MAX_LOOP = loop
            bot = aiomax.Bot(tok, use_certificate=True)
            MAX_BOT = bot

            @bot.on_bot_start()
            async def on_start(pd):
                uid = pd.user.user_id
                _drafts.pop(uid, None)
                await pd.send(WELCOME_MAX, keyboard=_main_kb(uid))

            @bot.on_message()
            async def on_msg(msg):
                if not msg.sender or getattr(msg.sender, "is_bot", False): return
                uid = msg.sender.user_id
                uname = getattr(msg.sender, "first_name", None) or "Пассажир"
                att = getattr(msg, "attachments", None) or getattr(getattr(msg, "body", None), "attachments", None) or []
                c_ph = ""
                for a in att:
                    p_obj = getattr(a, "payload", a)
                    c_ph = getattr(p_obj, "vcf_info", None) or getattr(p_obj, "phone", None) or (p_obj.get("phone") if isinstance(p_obj, dict) else "") or ""
                    if "TEL" in str(c_ph):
                        mm = re.search(r"TEL[^:]*:([+\d\s()-]+)", str(c_ph))
                        if mm: c_ph = mm.group(1)
                    if clean_ph(c_ph): break
                if clean_ph(c_ph):
                    saved = _save_max_ph(uid, uname, c_ph)
                    if saved:
                        import time as _tm; _cc = sqlite3.connect(DB); _cr = _cc.execute("SELECT code, exp FROM auth_codes WHERE phone=?", (saved,)).fetchone(); _cc.close(); _ex = f"\n🔐 Код входа на сайт: {_cr[0]}" if (_cr and int(_tm.time()) <= int(_cr[1])) else ""; await msg.send(f"✅ Номер +{saved} подтверждён!{_ex}\nТеперь можно входить на сайт или вызвать авто здесь.", keyboard=_main_kb(uid))
                        return
                raw = str(getattr(msg, "content", None) or getattr(getattr(msg, "body", None), "text", None) or "").strip()
                if not raw: return
                _bm = sys.modules.get("__main__"); _sup_ans = support_ext.handle_max_text(getattr(_bm, "bot", None), uid, uname, raw)
                if _sup_ans: return await msg.send(_sup_ans, keyboard=_main_kb(uid))
                low = raw.lower()
                if low in ("/start", "start", "начать", "🔄 начать работу", "меню"):
                    _drafts.pop(uid, None)
                    return await msg.send(WELCOME_MAX, keyboard=_main_kb(uid))
                if "правила" in low or "документ" in low:
                    return await msg.send(LEGAL_MAX, keyboard=_main_kb(uid))
                dr = _drafts.get(uid)
                if dr and dr.get("chat_oid"):
                    c_oid = dr.pop("chat_oid")
                    _drafts.pop(uid, None)
                    import chat_ext as _ce
                    _ce.add_chat_msg(c_oid, "pax", raw)
                    return await msg.send("✅ Сообщение отправлено водителю в приложение.", keyboard=pax_active_kb(c_oid, "acc"))
                if dr and dr.get("wait_to"):
                    pr_new, to_c = _soe.extract_price(raw)
                    to_c = re.sub(r"^(?:до|на|в|во|к|по адресу)\s+", "", to_c, flags=re.I).strip(" ,.-")
                    if len(to_c) < 2: return await msg.send("Укажите адрес назначения:")
                    fr, cpr = dr["fr"], (pr_new or dr.get("cpr"))
                else:
                    p = _soe.parse_trip_phrase(raw)
                    if not p:
                        b_main = sys.modules.get("__main__")
                        for _oid, _o in list(getattr(b_main, "orders", {}).items()):
                            if _o.get("pid") == uid and _o.get("p_plat") == "max" and _o.get("st") in ("acc", "taken", "arr", "riding"):
                                import chat_ext as _ce
                                _ce.add_chat_msg(_oid, "pax", raw)
                                return await msg.send("💬 Сообщение передано водителю.")
                        return await msg.send("✍️ Напишите маршрут одной фразой, например:\n«Ленина 10 на Коммунистическую 15»", keyboard=_main_kb(uid))
                    if p.get("single"):
                        _drafts[uid] = {"fr": p["fr"], "cpr": p.get("price"), "wait_to": True}
                        return await msg.send(f"🟢 Адрес подачи: {p['fr']}\n🔴 Куда поедем?")
                    fr, to_c, cpr = p["fr"], p["to"], p.get("price")

                tf = await loop.run_in_executor(None, _bsh.calc_all_tariffs_unified, fr, to_c)
                _drafts[uid] = {"fr": fr, "to": to_c, "tf": tf, "cpr": cpr}
                kb = buttons.KeyboardBuilder()
                if cpr:
                    kb.row(buttons.CallbackButton(f"✅ Вызвать за {cpr} ₽", "mgo_custom"))
                    kb.row(buttons.CallbackButton(f"🚖 По тарифу · {tf['ec']} ₽", "mgo_ec"))
                    kb.row(buttons.CallbackButton("❌ Отмена", "mgo_no"))
                    warn = f"\n⚠️ Цена ниже расчётного Эконома ({tf['ec']} ₽) — поиск может занять больше времени." if int(cpr) < int(tf["ec"]) else ""
                    txt = f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to_c}\n📏 ~{tf['km']} км (~{tf['min']} мин)\n💰 Ваша цена: {cpr} ₽{warn}"
                else:
                    kb.row(buttons.CallbackButton(f"🚖 Эконом · {tf['ec']} ₽", "mgo_ec"))
                    kb.row(buttons.CallbackButton(f"🚘 Комфорт · {tf['cm']} ₽", "mgo_cm"))
                    kb.row(buttons.CallbackButton(f"📦 Доставка · {tf['dl']} ₽", "mgo_dl"))
                    kb.row(buttons.CallbackButton("❌ Отмена", "mgo_no"))
                    txt = f"🚘 Проверьте заявку:\n🟢 Откуда: {fr}\n🔴 Куда: {to_c}\n📏 ~{tf['km']} км (~{tf['min']} мин)\n\n💰 Выберите тариф:"
                await msg.send(txt, keyboard=kb)

            @bot.on_button_callback()
            async def on_cb(cb):
                uid = cb.user.user_id
                uname = getattr(cb.user, "first_name", None) or "Пассажир"
                pl = str(getattr(cb, "payload", "") or "")
                b_main = sys.modules.get("__main__")
                if pl == "m_start": _drafts.pop(uid, None); return await cb.send(WELCOME_MAX, keyboard=_main_kb(uid))
                if pl == "m_sup":
                    support_ext._sup_wait.add(("max", int(uid)))
                    return await cb.send("🆘 Служба поддержки «Север-Юг»\n\nНапишите ваш вопрос следующим сообщением — оператор ответит вам прямо сюда в чат:")
                events_ext.log_event("max", uid, uname, f"Кнопка MAX: {pl}")
                if pl == "m_apk": return await cb.send(apk_links.MAX_MSG, keyboard=_main_kb(uid))
                if pl == "m_legal": return await cb.send(LEGAL_MAX, keyboard=_main_kb(uid))
                if pl == "mgo_no": _drafts.pop(uid, None); return await cb.send("❌ Заявка отменена.", keyboard=_main_kb(uid))
                if pl in ("mgo_ec", "mgo_cm", "mgo_dl", "mgo_custom"):
                    dr = _drafts.pop(uid, None)
                    if not dr or not dr.get("fr") or not dr.get("to"): return await cb.send("Черновик устарел, введите маршрут заново.", keyboard=_main_kb(uid))
                    tf = dr.get("tf") or {}
                    if pl == "mgo_cm": tc, tn, pr = "comfort", "Комфорт", int(tf.get("cm") or 150)
                    elif pl == "mgo_dl": tc, tn, pr = "courier", "Доставка", int(tf.get("dl") or 180)
                    elif pl == "mgo_custom" and dr.get("cpr"): tc, tn, pr = "econom", "Эконом", int(dr["cpr"])
                    else: tc, tn, pr = "econom", "Эконом", int(tf.get("ec") or 150)
                    ph = _get_max_ph(uid)
                    if len(ph) < 10:
                        _drafts[uid] = dr
                        ckb = buttons.KeyboardBuilder()
                        _cb2 = getattr(buttons, "ContactButton", None)
                        if _cb2: ckb.row(_cb2("📱 Подтвердить номер телефона"))
                        return await cb.send("🔒 Для оформления заказа подтвердите номер телефона кнопкой ниже:", keyboard=ckb)
                    oid = b_main.create_unified_order("max", uid, uname, ph, dr["fr"], dr["to"], pr, tf.get("c1"), tf.get("c2"), tf.get("km", 0), tc=tc, tname=tn)
                    return await cb.send(f"✅ Заказ #{oid} ({tn}) отправлен водителям!\n🟢 {dr['fr']} → 🔴 {dr['to']} ({pr} ₽)\n⏳ Ожидайте назначения машины.", keyboard=pax_active_kb(oid, "search"))
                if pl.startswith("mpwb_"):
                    w_oid = int(pl.split("_")[-1])
                    import chat_ext as _ce, re as _re
                    w_txt = _re.sub(r"<[^>]+>", "", _ce.build_waybill_text(w_oid))
                    return await cb.send(w_txt)
                if pl.startswith("mpchat_"):
                    c_oid = int(pl.split("_")[-1])
                    _drafts[uid] = {"chat_oid": c_oid}
                    return await cb.send(f"✍️ Напишите сообщение для водителя по заказу #{c_oid}:")
                if pl.startswith("mpout_"):
                    oid = int(pl.split("_")[-1]); o = getattr(b_main, "orders", {}).get(oid)
                    if o:
                        o["pax_out"] = 1
                        try: b_main.push_drv_feed()
                        except Exception: pass
                    return await cb.send(f"🚶 Вы сообщили водителю по заказу #{oid}, что выходите.")
                if pl.startswith("mpc_"):
                    oid = int(pl.split("_")[-1]); ords = getattr(b_main, "orders", {})
                    _chk = ords.get(oid) or ords.get(str(oid))
                    if _chk and _chk.get("st") in ("riding", "done", "canc"):
                        return await cb.send(f"🚫 Поездка по заказу #{oid} уже началась — отменить заказ нельзя.", keyboard=pax_active_kb(oid, "riding"))
                    o = ords.pop(oid, None) or ords.pop(str(oid), None)
                    if o:
                        o["st"] = "canc"
                        try: b_main.push_drv_feed()
                        except Exception: pass
                        if o.get("did") and o.get("d_plat") != "max":
                            try: b_main.bot.send_message(o["did"], f"⚠️ Пассажир отменил заказ #{oid}!")
                            except Exception: pass
                    return await cb.send(f"🚫 Заказ #{oid} отменён.", keyboard=_main_kb(uid))

            loop.run_until_complete(bot.start_polling())
        except Exception:
            traceback.print_exc()

    threading.Thread(target=_run, daemon=True).start()
