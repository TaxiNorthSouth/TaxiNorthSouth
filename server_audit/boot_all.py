import os, py_compile, subprocess, time

# 1. Проверяем синтаксис всех 3 модулей
for f in ("~/bot.py", "~/driver_ext.py", "~/max_bridge.py"):
    py_compile.compile(os.path.expanduser(f), doraise=True)
print("✅ 1. Синтаксис bot.py, driver_ext.py и max_bridge.py — чистый!")

# 2. Создаём скрипт вечного сторожа (bot.py + постоянный туннель api.magasin.su)
wd = """#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock 2>/dev/null
pkill -9 -f "bot.py" 2>/dev/null
pkill -9 -f "cloudflared" 2>/dev/null
sleep 1

(while true; do
  python3 -u ~/bot.py >> ~/bot.log 2>&1
  sleep 2
done) &

(while true; do
  cloudflared tunnel --protocol http2 run --token $(cat ~/.cf_tok) >> ~/cf.log 2>&1
  sleep 3
done) &
"""
wp = os.path.expanduser("~/start_taxi.sh")
open(wp, "w").write(wd)
os.chmod(wp, 0o755)
print("✅ 2. Единый запускатор ~/start_taxi.sh создан!")

# 3. Запускаем всю систему и ждём 5 секунд
subprocess.Popen(["bash", wp], start_new_session=True)
print("⏳ 3. Поднимаем бота и постоянный туннель api.magasin.su (5 сек)...")
time.sleep(5)

# 4. Сквозной боевой тест всей цепочки заказа
subprocess.run(["python3", os.path.expanduser("~/finish_all.py")])
