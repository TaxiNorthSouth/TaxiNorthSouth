import os, re, shutil

ref = '/opt/taxi/web/bak_work/prod_v263_ok/'
prod = '/opt/taxi/web/'
test = '/opt/taxi/web/test/'
os.makedirs(test, exist_ok=True)

files = ('index.html', 'map.js', 'order.js', 'sync.js')

# 1. Возвращаем чистый эталон v2.63 в основу
for fn in files:
    shutil.copyfile(ref + fn, prod + fn)
    shutil.copyfile(ref + fn, test + fn)

# 2. Меняем ТОЛЬКО цены в тестовой папке
op = open(test + 'order.js', encoding='utf-8').read()
idx = op.find('var v1=')
assert idx != -1, 'var v1 not found'
sub = op[idx:idx+900]
for a, b in [
    ('Math.max(100,(r5(100+', 'Math.max(125,(r5(125+'),
    ('Math.max(100,r5(100+', 'Math.max(125,r5(125+'),
    ('Math.max(80,r5(80+', 'Math.max(110,r5(110+'),
    ('Math.max(115,(r5(115+', 'Math.max(145,(r5(145+'),
    ('Math.max(115,r5(115+', 'Math.max(145,r5(145+'),
    ('Math.max(90,r5(90+', 'Math.max(125,r5(125+'),
    ('Math.max(160,r5(160+', 'Math.max(195,r5(195+'),
    ('ic*37', 'ic*33'), ('ic*43', 'ic*38'), ('ic*50', 'ic*44'),
    ('v4=r5(v1*1.2)', 'v4=Math.max(135,r5(v1*1.2))'),
]:
    sub = sub.replace(a, b)
op = op[:idx] + sub + op[idx+900:]
open(test + 'order.js', 'w', encoding='utf-8').write(op)

hp = open(test + 'index.html', encoding='utf-8').read()
for a, b in [('100', '110'), ('115', '125'), ('160', '195'), ('105', '135')]:
    hp = re.sub(r'>' + a + r'\s*₽<', '>' + b + ' ₽<', hp)
open(test + 'index.html', 'w', encoding='utf-8').write(hp)

for fn in files:
    s = open(test + fn, encoding='utf-8').read()
    s = re.sub(r'v2\.\d+', 'v2.68', s)
    s = re.sub(r'\?v=\d+', '?v=268', s)
    open(test + fn, 'w', encoding='utf-8').write(s)

gp = '/opt/taxi/geo_ext.py'
gs = re.sub(r"BASE_TEST\s*=\s*[^\n]+", "BASE_TEST = 'https://taxi' + chr(46) + 'magasin' + chr(46) + 'su/test/?v=268'", open(gp, encoding='utf-8').read(), count=1)
open(gp, 'w', encoding='utf-8').write(gs)
print("Основа откатана на v2.63, новые цены v2.68 готовы в /test/!")
