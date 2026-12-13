import re

# Ищем строки, связанные с приемом заказа
patterns = ["accept", "принять", "взять", "claim"]
with open("/opt/taxi/bot.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

print("--- Поиск функции приема ---")
for i, line in enumerate(lines):
    # Ищем определения функций или обработчики кнопок
    if "def " in line and any(p in line.lower() for p in patterns):
        print(f"Строка {i+1}: {line.strip()}")
    elif any(f"'{p}'" in line.lower() or f'"{p}"' in line.lower() for p in patterns):
        if "def " not in line: 
            print(f"Строка {i+1} (возможно вызов/кнопка): {line.strip()}")
