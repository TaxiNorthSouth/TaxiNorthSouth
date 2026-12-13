import re

print("=== 1. DRIVER_EXT.PY ===")
de = open("/opt/taxi/driver_ext.py", encoding="utf-8").read()
for i, l in enumerate(de.splitlines(), 1):
    if any(k in l for k in ("def ", "if act", "elif act", "do_GET", "do_POST", "build_feed", "notify_passenger", "sync_fleet")):
        print(f"{i}: {l.strip()}")

print("\n=== 2. TEST/DRIVER.HTML ===")
dh = open("/opt/taxi/web/test/driver.html", encoding="utf-8").read()
for i, l in enumerate(dh.splitlines(), 1):
    if any(k in l for k in ("var L", "sendCh", "pollFeed", "renderFeed", "renderCab", "openNavi", "setSt", "takeOrd", "drv_snd")):
        print(f"{i}: {l.strip()[:90]}")

print("\n=== 3. ПРОВЕРКА СВЯЗЕЙ В BOT.PY ===")
bp = open("/opt/taxi/bot.py", encoding="utf-8").read()
print("setup_driver_ext:", "ЕСТЬ" if "setup_driver_ext" in bp else "НЕТ")
print("_handle_site_ev:", "ЕСТЬ" if "_handle_site_ev" in bp else "НЕТ")
print("drv_rate_line:", [l.strip() for l in bp.splitlines() if "₽/км" in l][:2])
