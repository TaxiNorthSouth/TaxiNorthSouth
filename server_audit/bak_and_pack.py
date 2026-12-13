import os, shutil

test = '/opt/taxi/web/test/'
bak = '/opt/taxi/web/bak_work/test_v271_bak/'
os.makedirs(bak, exist_ok=True)

files = ('index.html', 'map.js', 'order.js', 'sync.js')
out = []

for fn in files:
    shutil.copyfile(test + fn, bak + fn)
    txt = open(test + fn, encoding='utf-8').read()
    out.append(f"===== {fn} ({len(txt)} chars) =====\n{txt}\n")

open('/opt/taxi/web/test_bundle.txt', 'w', encoding='utf-8').write('\n'.join(out))
print("Бэкап сохранён в:", bak)
print("Файл для проверки создан: /opt/taxi/web/test_bundle.txt")
