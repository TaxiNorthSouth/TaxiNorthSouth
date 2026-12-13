import json, os, re, subprocess, time, urllib.request

# 1. Смотрим, какие ключи ждёт on_web_channel при act == "new" в bot.py
bs = open("/opt/taxi/bot.py", encoding="utf-8").read()
m = re.search(r'elif act == "new":.*?(?=\n\s*elif |\n\s*except )', bs, re.S)
block = m.group(0) if m else ""
print("Поля act=='new' в bot.py:", [k for k in ("fr", "to", "tc", "tar", "fare", "pr", "km", "ph", "id", "rid") if f'"{k}"' in block or f"'{k}'" in block])

# 2. Гарантируем, что bot.py запущен и порт 8081 отвечает
loc = "http://" + "127.0.0.1" + ":8081"
try:
    urllib.request.urlopen(loc + "/feed", timeout=2)
except Exception:
    subprocess.Popen(["nohup", "python3", "-u", os.path.expanduser("~/bot.py")], stdout=open(os.path.expanduser("~/bot.log"), "w"), stderr=subprocess.STDOUT, start_new_session=True)
    time.sleep(4)

# 3. Отправляем тестовый заказ со всеми нужными полями (и tc/tar, и fare/pr, и id)
hdr = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
def req(u, d=None):
    r = urllib.request.Request(u, data=(json.dumps(d).encode() if d else None), headers=hdr)
    return json.loads(urllib.request.urlopen(r, timeout=8).read().decode())

tid = int(time.time()) % 9000 + 1000
payload = {
    "act": "new", "id": tid, "rid": tid,
    "fr": "Полевской, Ленина 1", "to": "Полевской, Ленина 10",
    "tc": "econom", "tar": "econom",
    "fare": 150, "pr": "150 ₽", "tn": "Эконом · 150 ₽",
    "km": 2.0, "ph": "+79000000000", "src": "site"
}
print("Отправка заказа:", req(loc, payload))
time.sleep(1)

feed = req(loc + "/feed")
o = next((x for x in feed.get("open", []) if "Ленина 10" in str(x.get("to", "")) or x.get("id") == tid), None)
if not o:
    print("❌ Не попал в эфир. Код блока act=='new':\n", block[:400])
    raise SystemExit(1)

oid = o["id"]
print(f"✅ 1. Заказ #{oid} в эфире: {o.get('fr')} -> {o.get('to')} | {o.get('tn')} | {o.get('km')} км")

did = req(loc + "/roster")["drivers"][0]["code"]
assert req(loc, {"act": "drv_take", "oid": oid, "did": did}).get("ok"), "Ошибка принятия"
print(f"✅ 2. Заказ принят водителем ({did})")

for st, name in (("arrived", "На месте"), ("riding", "Поехали"), ("done", "Завершить")):
    assert req(loc, {"act": "drv_st", "oid": oid, "did": did, "st": st}).get("ok"), f"Ошибка {name}"
    print(f"✅ 3. Кнопка '{name}' отработала")

feed2 = req(loc + "/feed")
assert not any(x["id"] == oid for x in feed2.get("open", []) + feed2.get("active", [])), "Не удалился"
print("✅ 4. Заказ завершён и убран из эфира!")

api = "https://" + "api." + "magasin." + "su"
res_api = req(api + "/feed")
print(f"✅ 5. Постоянный домен api.magasin.su работает! open={len(res_api.get('open', []))}")
