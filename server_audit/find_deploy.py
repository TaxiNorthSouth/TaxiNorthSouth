import os

home = os.path.expanduser("~")
# 1. Ищем папку, где лежит скрытая папка .git (это и есть репозиторий)
print("--- Поиск папки репозитория ---")
for root, dirs, files in os.walk(home):
    if ".git" in dirs:
        print(f"Найдено: {root}")
        break

# 2. Смотрим первые строки скрипта деплоя (по списку на скрине)
print("\n--- Первые строки push_site.py ---")
try:
    with open(os.path.join(home, "push_site.py"), "r", encoding="utf-8") as f:
        for _ in range(15):
            print(f.readline().rstrip())
except Exception as e:
    print("Не удалось прочитать push_site.py:", e)
