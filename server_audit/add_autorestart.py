bp = "/opt/taxi/bot.py"
bs = open(bp, encoding="utf-8").read()

watcher = """
import threading as _th, time as _tm, os as _os, sys as _sys
def _auto_restart_watch():
    flg = _os.path.expanduser("~/restart.flag")
    while True:
        _tm.sleep(1.5)
        if _os.path.exists(flg):
            try: _os.remove(flg)
            except Exception: pass
            _os.execv(_sys.executable, [_sys.executable] + _sys.argv)
_th.Thread(target=_auto_restart_watch, daemon=True).start()
"""

if "_auto_restart_watch" not in bs:
    bs = bs.replace('if __name__ == "__main__":', watcher + '\nif __name__ == "__main__":')
    open(bp, "w", encoding="utf-8").write(bs)
    print("✅ Автоперезапуск встроен в bot.py!")

ap = "/opt/taxi/apply_full_rel.py"
if os.path.exists(ap):
    aps = open(ap, encoding="utf-8").read()
    if "restart.flag" not in aps:
        aps += '\nopen(os.path.expanduser("~/restart.flag"), "w").close()\nprint("🔄 Сигнал автоперезапуска отправлен!")\n'
        open(ap, "w", encoding="utf-8").write(aps)
