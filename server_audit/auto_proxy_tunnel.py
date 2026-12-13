import os, re, py_compile

# 1. Вшиваем умный автопереключатель прокси/напрямую для cloudflared в driver_ext.py
dp = "/opt/taxi/driver_ext.py"
ds = open(dp, encoding="utf-8").read()

old_block = re.search(r'if os\.system\("pgrep -f cloudflared >/dev/null 2>&1"\) != 0:.*?except Exception: pass', ds, flags=re.S)
new_block = """if os.system("pgrep -f cloudflared >/dev/null 2>&1") != 0:
                    import socket
                    tok = open(os.path.expanduser("~/.cf_tok")).read().strip()
                    p_ok = False
                    try:
                        with socket.create_connection(("127.0.0.1", 10809), timeout=0.2): p_ok = True
                    except Exception: pass
                    env = dict(os.environ)
                    if p_ok:
                        env["HTTP_PROXY"] = env["HTTPS_PROXY"] = "http://127.0.0.1:10809"
                    else:
                        env.pop("HTTP_PROXY", None); env.pop("HTTPS_PROXY", None)
                    subprocess.Popen(["cloudflared", "tunnel", "--protocol", "http2", "run", "--token", tok], env=env, stdout=open(os.path.expanduser("~/cf.log"), "a"), stderr=subprocess.STDOUT, start_new_session=True)
            except Exception: pass"""

if old_block:
    ds = ds[:old_block.start()] + new_block + ds[old_block.end():]
    open(dp, "w", encoding="utf-8").write(ds)
    py_compile.compile(dp, doraise=True)
    print("✅ 1. Автоматический выбор режима (с портом 10809 или напрямую) вшит в bot.py!")
else:
    print("⚠️ Блок cloudflared не найден, проверь driver_ext.py")
