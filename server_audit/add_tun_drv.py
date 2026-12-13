p = "/opt/taxi/driver_ext.py"
lines = open(p, encoding="utf-8").readlines()
for i, ln in enumerate(lines):
    if "drv_login" in ln and "elif" in ln:
        ind = ln[:len(ln) - len(ln.lstrip())]
        ins = [
            f"{ind}elif act in ('new', 'canc', 'edit', 'cab', 'out', 'chg'):\n",
            f"{ind}    if '_ntfy_q' in ns: ns['_ntfy_q'].append(d)\n",
            f"{ind}    return {{'ok': True}}\n"
        ]
        if "elif act in ('new', 'canc'" not in "".join(lines):
            lines = lines[:i] + ins + lines[i:]
            open(p, "w", encoding="utf-8").writelines(lines)
            print("✅ Приём заказов добавлен перед drv_login на строке", i + 1)
        break
