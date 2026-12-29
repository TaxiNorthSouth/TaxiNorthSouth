import py_compile, shutil, subprocess

shutil.copy2('/opt/taxi/driver_ext.py', '/opt/taxi/driver_ext.py.bak_clean')
shutil.copy2('/opt/taxi/bot.py', '/opt/taxi/bot.py.bak_clean')

# 1. Обновляем driver_ext.py:
ds = open('/opt/taxi/driver_ext.py', encoding='utf-8').read()

# а) Добавляем расчёт расстояния и обработку паузы 200м при st == 'arrived' + команду wait_start
hav_fn = """import math
def _hav_m(la1, lo1, la2, lo2):
    if not (la1 and lo1 and la2 and lo2): return 0.0
    R = 6371000.0
    dl = math.radians(float(la2) - float(la1))
    dn = math.radians(float(lo2) - float(lo1))
    a = math.sin(dl/2)**2 + math.cos(math.radians(float(la1)))*math.cos(math.radians(float(la2)))*math.sin(dn/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
"""
if "def _hav_m(" not in ds:
    ds = hav_fn + "\n" + ds

old_arr = "if st == 'arrived':\n                    o['wait_t0'] = o.get('wait_t0') or int(time.time())"
new_arr = (
    "if st == 'arrived':\n"
    "                    d_m = _hav_m(d.get('lat'), d.get('lon'), o.get('lat1'), o.get('lon1'))\n"
    "                    if d.get('lat') and o.get('lat1') and d_m > 200:\n"
    "                        o['wait_t0'] = 0\n"
    "                    else:\n"
    "                        o['wait_t0'] = o.get('wait_t0') or int(time.time())"
)
assert old_arr in ds, "old_arr not found"
ds = ds.replace(old_arr, new_arr, 1)

# б) Добавляем act == 'wait_start' (когда водитель въехал в радиус 200м)
wait_start_blk = (
    "        if act == 'wait_start':\n"
    "            oid = int(d.get('oid') or 0)\n"
    "            o = ns['orders'].get(oid)\n"
    "            if o and o.get('st') == 'arrived' and not o.get('wait_t0'):\n"
    "                o['wait_t0'] = int(time.time())\n"
    "            c.close()\n"
    "            return {'ok': True}\n"
    "        if act == 'drv_login':"
)
assert "        if act == 'drv_login':" in ds, "drv_login not found"
ds = ds.replace("        if act == 'drv_login':", wait_start_blk, 1)

# в) Порублёвый расчёт ожидания при st == 'riding' (вместо 30-сек шага)
old_ride_w = "if elap >= free_s + 30:\n                        wf = (int((elap - free_s - 30) // 60) + 1) * rate"
new_ride_w = "if elap > free_s:\n                        wf = int((elap - free_s) * rate // 60)"
assert old_ride_w in ds, "old_ride_w not found"
ds = ds.replace(old_ride_w, new_ride_w, 1)

# г) При завершении заказа гарантируем запись поездки в pax_history (в /opt/taxi/web/taxi.db)
old_fin = "if 'save_pax_hist' in ns:\n                        try:\n                            ns['save_pax_hist'](o, fin_st)\n                        except Exception:\n                            pass"
new_fin = (
    "if 'save_pax_hist' in ns:\n"
    "                        try:\n"
    "                            ns['save_pax_hist'](o)\n"
    "                            ns['save_pax_hist'](o, fin_st)\n"
    "                        except Exception:\n"
    "                            pass"
)
assert old_fin in ds, "old_fin not found"
ds = ds.replace(old_fin, new_fin, 1)

open('/opt/taxi/driver_ext.py', 'w', encoding='utf-8').write(ds)
py_compile.compile('/opt/taxi/driver_ext.py', doraise=True)
print("OK: driver_ext.py compiled!")

# 2. Обновляем bot.py: убираем обрезание истории пассажира по 250 байт и сохраняем цену и км в pax_history
bs = open('/opt/taxi/bot.py', encoding='utf-8').read()

old_trim = '    while res["p"] and len(json.dumps({"cab_99999": res}, ensure_ascii=False, separators=(\',\', \':\'))) > 250:\n        res["p"].pop()'
assert old_trim in bs, "old_trim not found"
bs = bs.replace(old_trim, '    pass', 1)

old_cab_row = '            res["p"].append([r[0], r[1][:18], r[2][:18], r[3], r[4], km_v])\n            if len(res["p"]) >= 3: break'
new_cab_row = (
    '            m_f = re.search(r"(\\d+)\\s*₽", str(r[3] or ""))\n'
    '            f_v = int(m_f.group(1)) if m_f else 0\n'
    '            res["p"].append([r[0], r[1], r[2], r[3], f_v, km_v, ""])\n'
    '            if len(res["p"]) >= 25: break'
)
assert old_cab_row in bs, "old_cab_row not found"
bs = bs.replace(old_cab_row, new_cab_row, 1)

open('/opt/taxi/bot.py', 'w', encoding='utf-8').write(bs)
py_compile.compile('/opt/taxi/bot.py', doraise=True)
print("OK: bot.py compiled!")

# 3. Перезапускаем бота
subprocess.run(["pkill", "-f", "bot.py"])
subprocess.Popen(["nohup", "python3", "-u", "/opt/taxi/bot.py"], stdout=open("/opt/taxi/bot.log", "a"), stderr=subprocess.STDOUT, start_new_session=True)
print("OK: taxi-bot restarted!")
