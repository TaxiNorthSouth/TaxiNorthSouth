import sqlite3, html, datetime

DB = "/opt/taxi/web/taxi.db"
ADMIN_ID = 1304496435

def send_trips_history(bot, cb_id=None):
    if cb_id:
        try: bot.answer_callback_query(cb_id)
        except Exception: pass
    try:
        c = sqlite3.connect(DB)
        dm = dict(c.execute("SELECT code, name FROM drivers").fetchall())
        items = []
        seen = set()
        cnt_done = cnt_canc = cnt_act = 0
        st_map = {"done": "✅ Выполнен", "canc": "❌ Отменён", "taken": "🚖 В пути", "search": "🔍 В поиске"}

        # 1. Все заказы из trip_history
        for oid, dcode, fr, to_addr, fare, st, ts in [(r[1], r[2], r[5], r[6], r[7], r[8], r[9]) for r in c.execute("SELECT * FROM trip_history ORDER BY rowid DESC LIMIT 30").fetchall()]:
            if oid: seen.add(str(oid))
            st_s = str(st or "")
            if st_s == "done": cnt_done += 1
            elif st_s in ("taken", "search"): cnt_act += 1
            else: cnt_canc += 1
            dt_s = datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M") if str(ts).isdigit() and int(ts) > 0 else str(ts or "")
            dname = html.escape(dm.get(str(dcode or "")) or str(dcode or "—"))
            af = html.escape(str(fr or "—"))
            at = html.escape(str(to_addr or "—"))
            pr = float(fare or 0)
            pr_txt = f"{int(pr)} ₽" if pr > 0 else "—"
            px = c.execute("SELECT p_phone FROM pax_history WHERE oid=? ORDER BY rowid DESC LIMIT 1", (oid,)).fetchone()
            ph_txt = f" · 📱 <code>{html.escape(str(px[0]))}</code>" if px and px[0] else ""
            items.append((dt_s, f"<b>#{oid}</b> · {st_map.get(st_s, st_s)} · <b>{pr_txt}</b> ({html.escape(dt_s)}){ph_txt}\n📍 {af} → {at}\n🚘 Водитель: <b>{dname}</b>"))

        # 2. Все заказы из pax_history (включая отменённые до принятия и пробники)
        for oid, fr, to_addr, tn, ph, st, ts in c.execute("SELECT oid, fr, to_addr, tn, p_phone, st, ts FROM pax_history ORDER BY rowid DESC LIMIT 30").fetchall():
            if oid and str(oid) in seen: continue
            if oid: seen.add(str(oid))
            st_s = str(st or "canc")
            if st_s in ("taken", "search", "new", "active"): cnt_act += 1
            else: cnt_canc += 1
            dt_s = datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M") if str(ts).isdigit() and int(ts) > 0 else str(ts or "")
            af = html.escape(str(fr or "—"))
            at = html.escape(str(to_addr or "—"))
            tn_txt = f" · {html.escape(str(tn))}" if tn else ""
            ph_txt = f" · 📱 <code>{html.escape(str(ph))}</code>" if ph else ""
            lbl = st_map.get(st_s, "❌ Отменён" if "canc" in st_s else f"⚠️ {st_s}")
            items.append((dt_s, f"<b>#{oid or 0}</b> · {lbl}{tn_txt} ({html.escape(dt_s)}){ph_txt}\n📍 {af} → {at}"))

        c.close()
        if not items:
            bot.send_message(ADMIN_ID, "📭 Заказов в базе пока нет.")
            return
        items.sort(key=lambda x: x[0], reverse=True)
        head = f"📋 <b>Все заказы (единый журнал)</b>\n✅ Выполнено: <b>{cnt_done}</b> · ❌ Отменено/не забр.: <b>{cnt_canc}</b> · 🔍 Активных: <b>{cnt_act}</b>\n\n"
        bot.send_message(ADMIN_ID, (head + "\n\n".join(x[1] for x in items[:25]))[:4000], parse_mode="HTML")
    except Exception as e:
        bot.send_message(ADMIN_ID, f"⚠️ Ошибка: {html.escape(str(e))}")
