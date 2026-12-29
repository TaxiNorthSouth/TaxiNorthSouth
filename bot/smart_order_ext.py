import re

def extract_price(txt):
    s = str(txt or '').strip()
    m = re.search(r'(?:^|\s)(?:за|по|цена|тариф)\s*(\d{2,4})\s*(?:р|руб|рублей|₽)?\s*$', s, flags=re.I)
    if not m:
        m = re.search(r'(?:^|\s)(\d{2,4})\s*(?:р|руб|рублей|₽)\s*$', s, flags=re.I)
    if not m:
        return None, s
    return int(m.group(1)), (s[:m.start()] + ' ' + s[m.end():]).strip(' ,.-')

def parse_trip_phrase(raw):
    s = re.sub(r'\s+', ' ', str(raw or '')).strip()
    if len(s) < 3: return None
    s = re.sub(r'^\s*(?:уехать|поехать|доехать|ехать|забрать|подать|машину)\s+', '', s, flags=re.I)
    s = re.sub(r'(\d)(до|на|в|во|к)\s+', r'\1 \2 ', s, flags=re.I)
    pr, body = extract_price(s)
    m = re.match(r'^(?:от|с|со|из)\s+(.+?)\s+(?:до|на|в|во|к|по адресу|->|—|-)\s+(.+)$', body, flags=re.I)
    if not m: m = re.match(r'^(.+?)\s+(?:до|на|->|—|-)\s+(.+)$', body, flags=re.I)
    if m:
        fr = re.sub(r'^(?:от|с|со|из)\s+', '', m.group(1), flags=re.I).strip(' ,.-')
        to = re.sub(r'^(?:до|на|в|во|к|по адресу)\s+', '', m.group(2), flags=re.I).strip(' ,.-')
        if len(fr) >= 2 and len(to) >= 2: return {'fr': fr, 'to': to, 'price': pr}
    m1 = re.match(r'^(?:от|с|со|из)\s+(.+)$', body, flags=re.I)
    if m1 and len(m1.group(1).strip(' ,.-')) >= 2:
        return {'fr': m1.group(1).strip(' ,.-'), 'price': pr, 'single': True}
    return None
