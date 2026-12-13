import os, py_compile, re

test = '/opt/taxi/web/test/'
files = ('index.html', 'map.js', 'order.js', 'sync.js')
errs = []

for fn in files:
    p = test + fn
    if not os.path.exists(p):
        errs.append(f"Нет файла: {fn}")
        continue
    s = open(p, encoding='utf-8').read()
    for a, b in (('(', ')'), ('{', '}'), ('[', ']')):
        if s.count(a) != s.count(b):
            errs.append(f"{fn}: несоответствие {a}({s.count(a)}) и {b}({s.count(b)})")

hp = open(test + 'index.html', encoding='utf-8').read()
m_pos, o_pos, s_pos = hp.find('map.js'), hp.find('order.js'), hp.find('sync.js')
if not (0 < m_pos < o_pos < s_pos):
    errs.append("index.html: нарушен порядок загрузки map.js -> order.js -> sync.js")

mp = open(test + 'map.js', encoding='utf-8').read()
if 'if(!actId&&' in mp:
    errs.append("map.js: осталась незащищённая проверка !actId до загрузки order.js")

op = open(test + 'order.js', encoding='utf-8').read()
if 'lastP=800' in op or 'if(Number(k)===tar)lastP=v;' in op:
    errs.append("order.js: осталась старая заглушка 800 ₽ для lastP")

for pyf in ('bot.py', 'geo_ext.py', 'broadcast_ext.py', 'admin_ext.py'):
    pp = '/opt/taxi/' + pyf
    if os.path.exists(pp):
        try:
            py_compile.compile(pp, doraise=True)
        except Exception as e:
            errs.append(f"{pyf}: ошибка синтаксиса -> {e}")

print("АУДИТ ЗАВЕРШЁН. Ошибок:", len(errs))
for e in errs:
    print(" -", e)
