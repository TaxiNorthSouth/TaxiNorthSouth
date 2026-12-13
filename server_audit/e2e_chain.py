import json, re, time, urllib.request

loc = "http://" + "127.0.0.1" + ":8081"
cf = open("/opt/taxi/cf.log", encoding="utf-8", errors="ignore").read() if __import__("os").path.exists("/opt/taxi/cf.log") else ""
m = re.findall(r"https://[a-z0-9-]+\.trycloudflare\.com", cf)
tun = m[-1] if m else ""

def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))

def get_json(url):
    return json.loads(urllib.request.urlopen(url, timeout=8).read().decode("utf-8"))

print("=== 1. ПРОВЕРКА СВЯЗИ (ЛОКАЛКА + ТУННЕЛЬ) ===")
f_loc = get_json(loc + "/feed")
print(f"Локальный эфир: OK (открытых={len(f_loc.get('open', []))}, активных={len(f_loc.get('active', []))})")
if tun:
    try:
        f_tun = get_json(tun + "/feed")
        print(f"Туннель ({tun}): OK")
    except Exception as e:
        print(f"Туннель ({tun}): ОШИБКА -> {e}")

print("\n=== 2. ТЕСТ ЗАКАЗА С САЙТА / ПРИЛОЖЕНИЯ -> КАБИНЕТ -> ЗАВЕРШЕНИЕ ===")
test_url = tun if tun else loc
res_new = post(test_url, {
    "act": "new",
    "fr": "Полевской, Ленина 1",
    "to": "Полевской, Коммунистическая 10",
    "tar": "econom",
    "pr": "150 ₽",
    "km": 3.0,
    "ph": "+79000000000",
    "src": "autotest"
})
print("Создание заказа:", res_new)
time.sleep(1)

feed = get_json(loc + "/feed")
test_ord = next((o for o in feed.get("open", []) if "Ленина 1" in str(o.get("fr", ""))), None)
assert test_ord, "Тестовый заказ не появился в эфире /feed!"
oid = test_ord["id"]
print(f"Заказ #{oid} в эфире: маршрут='{test_ord.get('fr')} -> {test_ord.get('to')}', цена='{test_ord.get('tn')}', км={test_ord.get('km')}, ₽/км={test_ord.get('pkm')}")

rost = get_json(loc + "/roster")
drv = rost["drivers"][0]
did = drv["code"]
print(f"Тестовый водитель: {drv.get('n')} (код {did}, авто: {drv.get('m')})")

r_take = post(loc, {"act": "drv_take", "oid": oid, "did": did})
print("Принятие заказа (drv_take):", r_take)
time.sleep(0.5)

for st_code, st_name in (("arrived", "На месте"), ("riding", "Поехали"), ("done", "Завершить")):
    r_st = post(loc, {"act": "drv_st", "oid": oid, "did": did, "st": st_code})
    print(f"Статус '{st_name}' ({st_code}):", r_st)
    time.sleep(0.5)

feed_after = get_json(loc + "/feed")
still_there = any(o["id"] == oid for o in feed_after.get("open", []) + feed_after.get("active", []))
print("Очистка эфира после завершения:", "✅ Убран из эфира" if not still_there else "❌ Остался в эфире")

print("\n=== 3. ПРОВЕРКА КНОПОК В DRIVER.HTML ===")
html = urllib.request.urlopen(loc + "/driver").read().decode("utf-8", "ignore")
checks = {
    "Кнопка 'Выйти на линию'": "Выйти на линию" in html,
    "Кнопка '🔔 Звук'": 'id="btnSnd"' in html,
    "Кнопка '🗣 Голос'": 'id="btnTts"' in html,
    "Таймаут сети 6000 мс": "timeout(6000)" in html,
    "Актуальный туннель в HTML": (tun in html) if tun else True
}
for name, ok in checks.items():
    print(f"  {'✅' if ok else '❌'} {name}")
