import subprocess, urllib.request
print("BOT:", subprocess.getoutput("pgrep -af bot.py"))
for u in ["https://ntfy.sh", "https://telegram.org", "https://max.ru"]:
    try:
        r = urllib.request.urlopen(u, timeout=4)
        print("OK:", u, r.status)
    except Exception as e:
        print("ERR:", u, type(e).__name__)
s = open("/opt/taxi/web/test/driver.html", encoding="utf-8").read()
print("SPLIT_LINE:", [l for l in s.splitlines() if "split(" in l])
