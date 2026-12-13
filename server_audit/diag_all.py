import os, urllib.request

print("1. Процессы:")
os.system('pgrep -af "bot.py|cloudflared" || echo "  НЕТ"')

print("\n2. Проверка локального кабинета и /feed:")
for path in ("/driver", "/feed"):
    try:
        u = "http://" + "127.0.0.1" + ":8081" + path
        r = urllib.request.urlopen(u, timeout=3).read().decode("utf-8", "ignore")
        print(f"  {path}: OK ({len(r)} байт) -> {r[:90].replace(chr(10),' ')}")
    except Exception as e:
        print(f"  {path}: ОШИБКА -> {e}")

print("\n3. Проверка туннеля /feed:")
try:
    tu = "https://" + "elder-mandate-qualifying-viewing" + "about:sanitized"
    tr = urllib.request.urlopen(tu, timeout=5).read().decode("utf-8", "ignore")
    print(f"  Туннель /feed: OK -> {tr[:90]}")
except Exception as e:
    print(f"  Туннель /feed: ОШИБКА -> {e}")

print("\n4. Последние ошибки из bot.log:")
os.system('tail -n 8 ~/bot.log')
