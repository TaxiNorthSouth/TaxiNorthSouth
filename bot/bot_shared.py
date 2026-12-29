import json, math, re, sys, urllib.parse, urllib.request

def _prep_addr(addr):
    s = re.sub(r'\s+', ' ', str(addr or '')).strip(' ,.')
    s = re.sub(r'\bпалерм[а-я]*\b', 'микрорайон Зелёный Бор-1, 4А', s, flags=re.I)
    s = re.sub(r'\b(зел[её]нчик[а-я]*|забор[а-я]*)\b', 'микрорайон Зелёный Бор', s, flags=re.I)
    s = re.sub(r'\b(коммуналк[а-я]*|коммунк[а-я]*)\b', 'Коммунистическая', s, flags=re.I)
    s = re.sub(r'\bроз[аыуе]\s+(?=\d)', 'улица Розы Люксембург ', s, flags=re.I)
    if not any(w in s.lower() for w in ('полевск', 'екатеринбург', 'екб', 'сысерт', 'ревд')):
        s = 'Полевской, ' + s
    return s

def calc_all_tariffs_unified(fr, to):
    b = sys.modules.get('__main__')
    fq, tq = _prep_addr(fr), _prep_addr(to)
    km, mn, dl, c1, c2 = 0.0, 0, 0, None, None
    if b and hasattr(b, 'yandex_geocode'):
        try: c1, c2 = b.yandex_geocode(fq), b.yandex_geocode(tq)
        except Exception: pass
    if b and hasattr(b, 'calc_route_info'):
        try:
            ri = b.calc_route_info([fq, tq])
            if ri and len(ri) >= 2: km, mn, dl = round(float(ri[0]), 1), max(1, round(float(ri[1]))), (int(ri[2]) if len(ri)>=3 else 0)
        except Exception: pass
    if km <= 0 and c1 and c2:
        d = 6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(c2[0]-c1[0])/2)**2 + math.cos(math.radians(c1[0]))*math.cos(math.radians(c2[0]))*math.sin(math.radians(c2[1]-c1[1])/2)**2))
        km, mn = max(0.8, round(d * 1.25, 1)), max(2, round(d * 2.5))
    if km <= 0: km, mn = 2.0, 5
    pts = [[c1[0], c1[1]], [c2[0], c2[1]]] if (c1 and c2) else None
    if b and hasattr(b, 'calc_fare_new'):
        ec = int(b.calc_fare_new('econom', km, mn, dl, 0, fq, pts))
        cm = int(b.calc_fare_new('comfort', km, mn, dl, 0, fq, pts))
        dlv = int(b.calc_fare_new('courier', km, mn, dl, 0, fq, pts))
    else:
        from admin_ext import get_surge_mult as _g
        ec = int(round(max(110, round((110 + max(0.0, km-0.5)*11.5 + max(0.0, mn-1.5)*5.7)/5)*5) * _g() / 5.0) * 5)
        cm = int(round(max(125, round((125 + max(0.0, km-0.5)*13.0 + max(0.0, mn-1.5)*6.4)/5)*5) * _g() / 5.0) * 5)
        dlv = int(round((ec * 1.2) / 5) * 5)
    return {'ec': ec, 'cm': cm, 'dl': dlv, 'c1': c1, 'c2': c2, 'km': km, 'min': mn}

def calc_route(fr, to):
    tf = calc_all_tariffs_unified(fr, to)
    return tf['ec'], tf['c1'], tf['c2'], tf['km'], tf['min']
