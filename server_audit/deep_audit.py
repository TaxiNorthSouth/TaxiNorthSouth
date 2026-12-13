import os, re, subprocess

print("=== 1. СИНТАКСИС PYTHON ===")
for f in ("~/bot.py", "~/driver_ext.py", "~/max_bridge.py"):
    p = os.path.expanduser(f)
    r = subprocess.run(["python3", "-m", "py_compile", p], capture_output=True, text=True)
    print(f, "✅ ОК" if r.returncode == 0 else "❌ ОШИБКА: " + r.stderr.strip())

print("\n=== 2. СИНТАКСИС И СКОБКИ JS В DRIVER.HTML ===")
dh = open("/opt/taxi/web/test/driver.html", encoding="utf-8").read()
scripts = re.findall(r"<script[^>]*>(.*?)</script>", dh, re.S)
for idx, sc in enumerate(scripts, 1):
    # Проверка парности скобок в JS
    st = []
    pairs = {')': '(', ']': '[', '}': '{'}
    in_s = None
    esc = False
    err = None
    for pos, ch in enumerate(sc):
        if esc: esc = False; continue
        if ch == '\\': esc = True; continue
        if in_s:
            if ch == in_s: in_s = None
            continue
        if ch in ('"', "'", "`"):
            in_s = ch
            continue
        if ch in "([{": st.append((ch, pos))
        elif ch in ")]}":
            if not st or st[-1][0] != pairs[ch]:
                ln = sc[:pos].count('\n') + 1
                err = f"лишняя '{ch}' на строке скрипта {ln}"
                break
            st.pop()
    if not err and st:
        ln = sc[:st[-1][1]].count('\n') + 1
        err = f"не закрыта '{st[-1][0]}' со строки {ln}"
    print(f"  <script #{idx}>:", "❌ " + err if err else "✅ скобки и кавычки сбалансированы")

print("\n=== 3. ПРОВЕРКА ФУНКЦИЙ В DRIVER.HTML ===")
for fn in ("doLogin", "sendCh", "pollFeed", "renderFeed", "renderCab", "openNavi", "speakOrder", "togSnd", "togTts"):
    cnt = len(re.findall(r"\bfunction\s+" + fn + r"\b", dh))
    print(f"  {fn}: {'✅ 1 объявление' if cnt == 1 else f'⚠️ найдено {cnt} раз(а)'}")

print("\n=== 4. ПРОБЛЕМНЫЙ УЧАСТОК SPEAKORDER ===")
for i, l in enumerate(dh.splitlines(), 1):
    if "speakOrder" in l:
        for j in range(max(0, i-3), min(len(dh.splitlines()), i+6)):
            print(f"  {j+1}: {dh.splitlines()[j]}")
        break
