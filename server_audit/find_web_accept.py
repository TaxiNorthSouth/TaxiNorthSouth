# Ищем в файле драйвера, как отправляется заказ
path = "/opt/taxi/web/test/driver.html"
try:
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    print("--- Поиск кнопки 'Принять' в вебе ---")
    for i, line in enumerate(lines):
        s = line.strip()
        # Ищем вызовы функций или кнопки, связанные с приемом
        if "Принять" in s or "accept" in s.lower() or "take_" in s.lower() or "взять" in s.lower():
            print(f"Стр {i+1}: {s[:100]}...") # обрезаем длинные строки
except Exception as e:
    print("Ошибка:", e)
