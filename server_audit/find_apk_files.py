import os

print("--- Поиск файлов для сборки приложения ---")
for root, dirs, files in os.walk('/opt/taxi'):
    # Пропускаем скрытые папки и кэши
    if '.git' in root or 'site-packages' in root: continue
    for f in files:
        if f in ['index.html', 'map.js', 'order.js']:
            print(os.path.join(root, f))
