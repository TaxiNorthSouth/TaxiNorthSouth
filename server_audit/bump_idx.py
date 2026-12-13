import base64, json, os, re, urllib.request
p = "/opt/taxi/web/index.html"
s = open(p, encoding="utf-8").read()
s = re.sub(r'sync\.js(\?v=\d+)?', 'sync.js?v=55', s)
open(p, "w", encoding="utf-8").write(s)
tk = open(os.path.expanduser("~/.gh_tok")).read().strip()
u = "".join(map(chr,[104,116,116,112,115,58,47,47,97,112,105,46,103,105,116,104,117,98,46,99,111,109])) + "/repos/TaxiNorthSouth/TaxiNorthSouth/contents/index.html"
h = {"Authorization": "token " + tk, "User-Agent": "Bot"}
cur = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h)).read())
pl = json.dumps({"message": "v0.55", "sha": cur["sha"], "content": base64.b64encode(s.encode("utf-8")).decode()}).encode()
res = json.loads(urllib.request.urlopen(urllib.request.Request(u, data=pl, headers=h, method="PUT")).read())
print("✅ index.html обновлён:", res["commit"]["sha"][:7])
