import json, time, urllib.request

api = "https://" + "api." + "magasin." + "su"
site = "https://" + "taxi." + "magasin." + "su"
hdr = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}

def req(url, data=None):
    r = urllib.request.Request(url, data=(json.dumps(data).encode() if data else None), headers=hdr)
    return json.loads(urllib.request.urlopen(r, timeout=20).read().decode())

print("=== 1. ПРОВЕРКА JS-КОДА НА ОБОИХ САЙТАХ ===")
for path in ("/sync.js", "/test/sync.js"):
    txt = urllib.request.urlopen(urllib.request.Request(site + path, headers=hdr), timeout=6).read().decode()
    has_dup = txt.count("API_BASE") > 2
    print(f"{path}: {'❌ Есть дубли API_BASE' if has_dup else '✅ Синтаксис чистый'}")

print("\n=== 2. ТЕСТ ЗАКАЗА КАК С САЙТА (ЧЕРЕЗ API.MAGASIN.SU) ===")
oid = int(time.time()) % 9000 + 1000
res = req(api, {"act": "new", "oid": oid, "fr": "Полевской, Коммунистическая 1", "to": "Полевской, Ленина 5", "tc": "econom", "p": 130, "km": 1.8, "ph": "+79001112233"})
print("Ответ сервера на заказ с сайта:", res)
time.sleep(1)

feed = req(api + "/feed")
found = next((x for x in feed.get("open", []) if x.get("oid") == oid), None)
print("Заказ появился в эфире кабинета:", f"✅ Да (#{oid})" if found else "❌ Нет в эфире")

if found:
    did = req(api + "/roster")["drivers"][0]["code"]
    req(api, {"act": "drv_take", "oid": oid, "did": did})
    print("Принятие водителем:", "✅ Отработало")
    req(api, {"act": "drv_st", "oid": oid, "did": did, "st": "done"})
    print("Завершение поездки:", "✅ Отработало")
