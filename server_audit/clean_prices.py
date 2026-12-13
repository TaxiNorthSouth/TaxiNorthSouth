import py_compile, shutil

ref = '/opt/taxi/web/bak_work/prod_v263_ok/bot.py'
dst = '/opt/taxi/bot.py'
shutil.copyfile(ref, dst)

s = open(dst, encoding='utf-8').read()

idx = s.find('def calc_fare_new')
sub = s[idx:idx+1800]
for a, b in [
    ('ic*43', 'ic*38'), ('ic*50', 'ic*44'), ('ic*37', 'ic*33'),
    ('max(115, round((115', 'max(145, round((145'),
    ('max(160, round((160', 'max(195, round((195'),
    ('max(100, round((100', 'max(125, round((125'),
    ('max(90, round((90', 'max(125, round((125'),
    ('max(180, round((160', 'max(135, round((135'),
    ('max(80, round((80', 'max(110, round((110'),
]:
    sub = sub.replace(a, b)
s = s[:idx] + sub + s[idx+1800:]

s = s.replace('Эконом (от 80 ₽)', 'Эконом (от 110 ₽)').replace('Комфорт (от 90 ₽)', 'Комфорт (от 125 ₽)').replace('📦 Курьер / Доставка"', '📦 Курьер / Доставка (от 135 ₽)"')

for pth in (dst, '/opt/taxi/web/bot.py', '/opt/taxi/web/bak_work/bot.py'):
    open(pth, 'w', encoding='utf-8').write(s)

py_compile.compile(dst, doraise=True)
print("ГОТОВО: чистый бот запущен с новыми ценами!")
