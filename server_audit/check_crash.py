import subprocess

print("--- 1. Проверка синтаксиса Python (почему упал бот) ---")
try:
    # Проверяем, нет ли ошибок в bot.py и driver_ext.py
    subprocess.run(["python3", "-m", "py_compile", "/opt/taxi/bot.py", "/opt/taxi/driver_ext.py"], check=True)
    print("✅ Синтаксис Python в порядке.")
except subprocess.CalledProcessError as e:
    print("❌ Ошибка синтаксиса в Python! Файл driver_ext.py или bot.py поврежден.")

print("\n--- 2. Проверка порядка скриптов в index.html ---")
with open("/opt/taxi/web/index.html", "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if ".js" in line and "<script" in line:
            print(f"Стр {i+1}: {line.strip()}")
