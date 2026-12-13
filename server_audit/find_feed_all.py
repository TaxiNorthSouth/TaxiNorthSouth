import os, glob

print("--- Поиск обработчика /feed во всех .py файлах ---")
for file in glob.glob('/opt/taxi/*.py'):
    try:
        with open(file, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                if "/feed" in line:
                    print(f"{os.path.basename(file)} Стр {i+1}: {line.strip()}")
    except: pass
