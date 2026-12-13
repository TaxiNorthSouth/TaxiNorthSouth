path = "/opt/taxi/push_site.py"
with open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

# Ищем, где упоминается map.js (он точно был в списке загрузки)
for i, line in enumerate(lines):
    if "map.js" in line:
        print(f"--- Найдено на строке {i+1} ---")
        # Показываем 5 строк до и 5 строк после
        for j in range(max(0, i-5), min(len(lines), i+6)):
            print(f"{j+1}: {lines[j].rstrip()}")
        break
