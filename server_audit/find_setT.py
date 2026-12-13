import os

files = ["index.html", "map.js", "order.js", "sync.js"]
for fn in files:
    path = f"/opt/taxi/web/{fn}"
    if not os.path.exists(path): continue
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if "setT" in line:
                print(f"{fn} Стр {i+1}: {line.strip()[:120]}")
