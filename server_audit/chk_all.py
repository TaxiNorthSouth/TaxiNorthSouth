import json, os, urllib.request

tk = open(os.path.expanduser("~/.gh_tok")).read().strip()
h = {"Authorization": "token " + tk, "User-Agent": "Bot"}
api = "".join(map(chr,[104,116,116,112,115,58,47,47,97,112,105,46,103,105,116,104,117,98,46,99,111,109])) + "/repos/TaxiNorthSouth/TaxiNorthSouth/"
b = json.loads(urllib.request.urlopen(urllib.request.Request(api + "pages/builds/latest", headers=h)).read())
print("СБОРКА САЙТА:", b.get("status"), "| ОШИБКА:", b.get("error"))

f4 = open("/opt/taxi/fix_sync4.py", encoding="utf-8").read()
f4 = f4.replace('c.message.text + ', '(c.message.text or "") + ')
open("/opt/taxi/fix_sync4.py", "w", encoding="utf-8").write(f4)
