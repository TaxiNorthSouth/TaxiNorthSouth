import os, shutil, time, py_compile, subprocess, urllib.request, json, sqlite3

base = "/opt/taxi"
bp = base + "/bot.py"
dp = base + "/driver_ext.py"
db = base + "/web/taxi.db"

def bak(p):
    if os.path.exists(p):
        b = p + ".bak_" + time.strftime("%Y%m%d_%H%M")
        if not os.path.exists(b):
            shutil.copyfile(p, b)
            print("backup:", b)

bak(bp); bak(dp)

# --- 1. driver_ext.py: убрать ранний return в push_feed + безопасный /roster ---
s = open(dp, encoding="utf-8").read()

s = s.replace("    def push_feed():\n        return\n", "    def push_feed():\n", 1)

if "ALTER TABLE trip_history ADD COLUMN km" not in s:
    s = s.replace(
        "    def get_roster():\n        c = ns['dbc'](); out = []",
        "    def get_roster():\n        c = ns['dbc'](); out = []\n        try: c.execute('ALTER TABLE trip_history ADD COLUMN km REAL DEFAULT 0'); c.commit()\n        except Exception: pass",
        1
    )

s = s.replace(
    "elif p == '/roster': self._cors(200); self.wfile.write(json.dumps(get_roster(), ensure_ascii=False).encode('utf-8'))",
    """elif p == '/roster':
                self._cors(200)
                try:
                    _r = get_roster()
                except Exception as _e:
                    _r = {'drivers': [], 'err': str(_e)}
                self.wfile.write(json.dumps(_r, ensure_ascii=False).encode('utf-8'))""",
    1
)

open(dp, "w", encoding="utf-8").write(s)
py_compile.compile(dp, doraise=True)
print("driver_ext.py ok")

# --- 2. bot.py: fallback для .gh_tok (/opt/taxi/.gh_tok) ---
b = open(bp, encoding="utf-8").read()
needle = "tf = _os.path.expanduser('~/.gh_tok')"
if needle in b:
    b = b.replace(
        needle,
        "tf = _os.path.expanduser('~/.gh_tok')\n            if not _os.path.exists(tf) and _os.path.exists('/opt/taxi/.gh_tok'): tf = '/opt/taxi/.gh_tok'"
    )
    open(bp, "w", encoding="utf-8").write(b)
    py_compile.compile(bp, doraise=True)
    print("bot.py ok: gh_tok fallback")
else:
    print("bot.py: gh_tok строка не найдена (возможно, уже исправлено)")

# --- 3. Гарантировать колонку km в БД ---
try:
    c = sqlite3.connect(db)
    c.execute("ALTER TABLE trip_history ADD COLUMN km REAL DEFAULT 0")
    c.commit(); c.close()
    print("db: trip_history.km ok")
except Exception as e:
    print("db alter:", e)

# --- 4. Перезапуск ---
subprocess.run(["pkill", "-f", "bot.py"])
time.sleep(1)
subprocess.Popen(["nohup", "python3", "-u", bp],
                 stdout=open(base + "/bot.log", "a"),
                 stderr=subprocess.STDOUT, start_new_session=True)
time.sleep(4)

# --- 5. Проверка ---
for u in ("http://127.0.0.1:8081/feed", "http://127.0.0.1:8081/state", "http://127.0.0.1:8081/roster"):
    try:
        r = urllib.request.urlopen(u, timeout=6).read().decode("utf-8", "ignore")
        print(u, "->", r[:300])
    except Exception as e:
        print(u, "ERR:", e)
