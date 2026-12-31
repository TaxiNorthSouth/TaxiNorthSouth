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
        st_map = {"done": "✅ Выполнен", "canc": "❌ Отменён", "taken": "🚖 В пути", "search": "🔍 Поиск"}
        for r in c.execute("SELECT * FROM trip_history ORDER BY rowid DESC LIMIT 20").fetchall():
            oid = r[1] if len(r) > 1 else r[0]
            raw = str(r[2] or "") if len(r) > 2 else ""
            dcode = html.escape(dm.get(raw) or raw or "—")
            af = html.escape(str(r[5] or "—")) if len(r) > 5 else "—"
            at = html.escape(str(r[6] or "—")) if len(r) > 6 else "—"
            pr = float(r[7] or 0) if len(r) > 7 else 0
            st = str(r[8] or "") if len(r) > 8 else ""
            dt = str(r[9] or "") if len(r) > 9 else ""
            st_txt = st_map.get(st, st)
            pr_txt = f"{int(pr)} ₽" if pr > 0 else "—"
            items.append((dt, f"<b>#{oid}</b> · {st_txt} · <b>{pr_txt}</b> ({html.escape(dt)})\n📍 {af} → {at}\n🚘 Водитель: <b>{dcode}</b>"))
        try:
            cols_s = [r[1] for r in c.execute("PRAGMA table_info(skipped_orders)").fetchall()]
            for row in c.execute("SELECT * FROM skipped_orders ORDER BY rowid DESC LIMIT 15").fetchall():
                d = dict(zip(cols_s, row))
                ts_v = d.get("ts") or 0
                dt_s = datetime.datetime.fromtimestamp(int(ts_v)).strftime("%Y-%m-%d %H:%M") if str(ts_v).isdigit() and int(ts_v) > 0 else str(d.get("created_at") or "")
                oid = d.get("order_id") or d.get("oid") or "—"
                af = html.escape(str(d.get("addr_from") or d.get("a") or "—"))
                at = html.escape(str(d.get("addr_to") or d.get("b") or "—"))
                pr = float(d.get("price") or d.get("p") or 0)
                ph = d.get("phone") or d.get("ph") or ""
                pr_txt = f"{int(pr)} ₽" if pr > 0 else "—"
                ph_txt = f" · 📱 <code>{html.escape(str(ph))}</code>" if ph else ""
                items.append((dt_s, f"<b>#{oid}</b> · ⚠️ Не забран · <b>{pr_txt}</b> ({html.escape(dt_s)}){ph_txt}\n📍 {af} → {at}"))
        except Exception: pass
        c.close()
        if not items:
            bot.send_message(ADMIN_ID, "📭 Заказов в базе пока нет.")
            return
        items.sort(key=lambda x: x[0], reverse=True)
        bot.send_message(ADMIN_ID, "📋 <b>Все заказы:</b>\n\n" + "\n\n".join(x[1] for x in items[:25]), parse_mode="HTML")
    except Exception as e:
        bot.send_message(ADMIN_ID, f"⚠️ Ошибка: {html.escape(str(e))}")
