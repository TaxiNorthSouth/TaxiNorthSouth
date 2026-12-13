import re
for sub in ('', 'test/', 'go/'):
    hp = '/opt/taxi/web/' + sub + 'index.html'
    h = open(hp, encoding='utf-8').read()
    h = re.sub(r'\?v=\d+', '?v=222', h)
    h = re.sub(r'\.go\{[^}]*\}', '.go{width:100%;min-height:60px;padding:16px;border:none;border-radius:14px;background:#facc15;color:#111827;font-size:20px;font-weight:800;cursor:pointer;margin-top:8px;box-shadow:0 4px 12px rgba(250,204,21,.35);}', h, count=1)
    h = re.sub(r'\.t\{[^}]*\}', '.t{min-width:112px;min-height:66px;padding:12px 10px;border:2px solid #e5e7eb;border-radius:14px;background:#fff;cursor:pointer;flex-shrink:0;font-size:14px;}', h, count=1)
    h = h.replace("font-size:16px'>100", "font-size:19px'>100").replace("font-size:16px'>115", "font-size:19px'>115").replace("font-size:16px'>160", "font-size:19px'>160").replace("font-size:16px'>200", "font-size:19px'>200")
    open(hp, 'w', encoding='utf-8').write(h)
print("Кнопки заказа и тарифов увеличены до v2.22!")
