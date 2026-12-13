# 1. Показываем код вокруг ошибки в driver_ext.py
try:
    with open('/opt/taxi/driver_ext.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    print("--- driver_ext.py (строки 95-115) ---")
    for i in range(94, min(115, len(lines))):
        print(f"{i+1}: {lines[i].rstrip()}")
except Exception as e:
    print("Ошибка чтения:", e)

# 2. Ищем, кто должен создавать drv_feed.json
print("\n--- Поиск упоминаний drv_feed ---")
for file in ['/opt/taxi/driver_ext.py', '/opt/taxi/bot.py']:
    try:
        with open(file, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if 'drv_feed' in line:
                    print(f"{file.split('/')[-1]} Стр {i+1}: {line.strip()}")
    except: pass
