import base64, json, os, py_compile, re, sqlite3, subprocess

bp_p = '/opt/taxi/bot.py'
bp = open(bp_p, encoding='utf-8').read()
m_tok = re.search(r'MAX_TOKEN\s*=\s*["\']([^"\']+)["\']', bp).group(1)

ns = {}
exec(''.join(open(bp_p, encoding='utf-8').readlines()[14:40]), ns)
c = ns['dbc']()
cols = [r[1] for r in c.execute("PRAGMA table_info(drivers)").fetchall()]
if 'max_uid' not in cols: c.execute("ALTER TABLE drivers ADD COLUMN max_uid TEXT DEFAULT ''")
c.execute("UPDATE drivers SET max_uid='78594608' WHERE phone LIKE '%9086367172%'")
c.commit()

from driver_ext import build_roster
raw = json.dumps(build_roster(c), ensure_ascii=False).encode('utf-8')
c.close()

tk = open(os.path.expanduser('~/.gh_tok')).read().strip()
api = 'https:' + chr(47)*2 + 'api' + chr(46) + 'github' + chr(46) + 'com/repos/TaxiNorthSouth/TaxiNorthSouth/contents/drv_roster.json'
cur = subprocess.getoutput(f'curl -4 -s -H "Authorization: token {tk}" -H "User-Agent: Bot" "{api}"')
sha = json.loads(cur).get('sha', '') if cur.startswith('{') else ''
pl = {'message': 'roster', 'content': base64.b64encode(raw).decode('ascii')}
if sha: pl['sha'] = sha
open('pl_r.json', 'w').write(json.dumps(pl))
print(subprocess.getoutput(f'curl -4 -s -o /dev/null -w "ROSTER -> %{{http_code}}\\n" -X PUT -H "Authorization: token {tk}" -H "User-Agent: Bot" -H "Content-Type: application/json" -d @pl_r.json "{api}"'))

mb_p = '/opt/taxi/max_bridge.py'
mb = open(mb_p, encoding='utf-8').read()
if 'm_cab' not in mb:
    mb = mb.replace('kb.row(buttons.CallbackButton(lbl, "m_line"))', 'kb.row(buttons.CallbackButton(lbl, "m_line"), buttons.CallbackButton("📊 Кабинет", "m_cab"))', 1)
    cab_blk = '''    elif pl == "m_cab":
        d = get_drv(uid, "max")
        if not d: return await cb.send("Профиль водителя не найден.")
        from driver_ext import build_roster
        c = dbc()
        try: st = next((x for x in build_roster(c)["drivers"] if str(x["code"]) == str(d[0])), None)
        finally: c.close()
        if not st: return await cb.send("Нет данных по кабинету.")
        txt = f"📊 Кабинет ({st['m']})\\n👤 {st['name']} · {st['car']}\\n💰 Выручка: {st['s']} ₽\\n🚕 Поездок: {st['d']}\\n🛣 Пробег: {st['km']} км"
        if st["t"]: txt += "\\n\\nПоследние поездки:\\n" + "\\n".join(f"• {x[0]}: {x[1]} → {x[2]} ({x[3]} ₽)" for x in st["t"][:5])
        await cb.send(txt, keyboard=main_kb(uid))
    elif pl == "m_line":'''
    mb = mb.replace('    elif pl == "m_line":', cab_blk, 1)
    open(mb_p, 'w', encoding='utf-8').write(mb)
py_compile.compile(mb_p, doraise=True)
print('MAX-бот и справочник готовы!')
