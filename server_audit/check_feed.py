import os

# 1. Проверяем, на месте ли наш тестовый driver.html
test_file = "/opt/taxi/web/test/driver.html"
print(f"Файл {test_file} существует: {os.path.exists(test_file)}")

# 2. Смотрим, как сервер обрабатывает запрос /feed
try:
    with open('/opt/taxi/driver_ext.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    print("\n--- driver_ext.py (обработка /feed) ---")
    for i, line in enumerate(lines):
        if '/feed' in line:
            for j in range(max(0, i-2), min(len(lines), i+12)):
                print(f"{j+1}: {lines[j].rstrip()}")
            break
except Exception as e:
    print("Ошибка чтения:", e)
