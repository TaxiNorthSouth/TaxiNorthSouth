with open("/opt/taxi/bot.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

print("--- Обработчики кнопок и сервер ---")
for i, line in enumerate(lines):
    s = line.strip()
    # Ищем обработку нажатий и локальный сервер
    if "callback_query" in s or "8081" in s or "BaseHTTPRequestHandler" in s or "pub_order" in s:
        print(f"Стр {i+1}: {s}")
