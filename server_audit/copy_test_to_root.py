import base64, json, os, re, time, urllib.request

tk = open(os.path.expanduser("~/.gh_tok")).read().strip()
h = {"Authorization": "token " + tk, "User-Agent": "Bot"}
repo = "".join(map(chr,[104,116,116,112,115,58,47,47,97,112,105,46,103,105,116,104,117,98,46,99,111,109])) + "/repos/TaxiNorthSouth/TaxiNorthSouth/contents/"

for fn in ("index.html", "map.js", "order.js", "sync.js"):
    d = json.loads(urllib.request.urlopen(urllib.request.Request(repo + "test/" + fn, headers=h)).read())
    txt = base64.b64decode(d["content"]).decode("utf-8", "ignore")
    if fn == "index.html":
        txt = txt.replace("/test/", "/").replace("test/", "")
        txt = re.sub(r'\?v=\d+', '?v=290', txt)
    if fn == "sync.js" and os.path.exists("/opt/taxi/web/sync.js"):
        cur_s = open("/opt/taxi/web/sync.js", encoding="utf-8").read()
        m = re.search(r'var TG_BASE=.*?;', cur_s)
        if m: txt = re.sub(r'var TG_BASE=.*?;', m.group(0), txt)
    open("/opt/taxi/web/" + fn, "w", encoding="utf-8").write(txt)
    for _ in range(4):
        try:
            cur = json.loads(urllib.request.urlopen(urllib.request.Request(repo + fn, headers=h)).read())
            pl = json.dumps({"message": "copy from test v290", "sha": cur["sha"], "content": base64.b64encode(txt.encode("utf-8")).decode()}).encode()
            res = json.loads(urllib.request.urlopen(urllib.request.Request(repo + fn, data=pl, headers=h, method="PUT")).read())
            print("✅ В КОРЕНЬ:", fn, "->", res["commit"]["sha"][:7])
            break
        except Exception:
            time.sleep(1.5)
