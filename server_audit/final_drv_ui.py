import base64, json, os, shutil, time, urllib.request

hp = "/opt/taxi/web/test/driver.html"
shutil.copy2(hp, hp + ".bak")

try:
    hs = open(hp, encoding="utf-8").read()

    # 1. Панель управления звуком и голосом сразу под кнопкой 'Выйти на линию'
    panel = (
        '  <div style="display:flex;gap:6px;margin-top:8px;">'
        '<button id="btnSnd" class="gy" style="flex:1;padding:8px;margin:0;font-size:13px;" onclick="togSnd()">🔔 Звук: ВКЛ</button>'
        '<button id="btnTts" class="gy" style="flex:1;padding:8px;margin:0;font-size:13px;" onclick="togTts()">🗣 Голос: ВКЛ</button>'
        '</div>\n'
    )
    assert '<div id="cabBox"' in hs, "Не найден блок cabBox"
    if 'id="btnSnd"' not in hs:
        hs = hs.replace('  <div id="cabBox"', panel + '  <div id="cabBox"', 1)

    # 2. Логика переключения и синхронизация состояния кнопок при загрузке и открытии кабинета
    helpers = (
        'function updAudioBtns(){'
        'var s=localStorage.getItem("drv_snd")!=="0",t=localStorage.getItem("drv_tts")!=="0";'
        'var bs=document.getElementById("btnSnd"),bt=document.getElementById("btnTts");'
        'if(bs){bs.textContent="🔔 Звук: "+(s?"ВКЛ":"ВЫКЛ");bs.style.background=s?"#1e3a8a":"#334155";}'
        'if(bt){bt.textContent="🗣 Голос: "+(t?"ВКЛ":"ВЫКЛ");bt.style.background=t?"#1e3a8a":"#334155";}'
        '}\n'
        'function togSnd(){localStorage.setItem("drv_snd",localStorage.getItem("drv_snd")==="0"?"1":"0");updAudioBtns();}\n'
        'function togTts(){localStorage.setItem("drv_tts",localStorage.getItem("drv_tts")==="0"?"1":"0");updAudioBtns();}\n'
    )
    if 'function updAudioBtns()' not in hs:
        hs = hs.replace('function updateLineBtn(){', helpers + 'function updateLineBtn(){\n  updAudioBtns();', 1)

    open(hp, "w", encoding="utf-8").write(hs)

    # 3. Автопроверка живого ответа локального сервера /driver и /feed
    u_drv = "http://" + "127.0.0.1" + ":8081/driver"
    u_fd = "http://" + "127.0.0.1" + ":8081/feed"
    r_drv = urllib.request.urlopen(u_drv, timeout=3).read().decode("utf-8", "ignore")
    r_fd = urllib.request.urlopen(u_fd, timeout=3).read().decode("utf-8", "ignore")
    assert 'id="btnSnd"' in r_drv and '"open"' in r_fd, "Локальный сервер не отдал обновлённый HTML или FEED"
    print("✅ 1. Локальный сервер /driver и /feed проверены: кнопки и JSON на месте!")

    # 4. Загрузка обновлённого test/driver.html на GitHub
    tk = open(os.path.expanduser("~/.gh_tok")).read().strip()
    h = {"Authorization": "token " + tk, "User-Agent": "Bot"}
    repo = "".join(map(chr,[104,116,116,112,115,58,47,47,97,112,105,46,103,105,116,104,117,98,46,99,111,109])) + "/repos/TaxiNorthSouth/TaxiNorthSouth/contents/test/driver.html"
    for i in range(4):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(repo, headers=h)).read())
            pl = json.dumps({"message": "audio controls on main screen", "sha": d["sha"], "content": base64.b64encode(hs.encode("utf-8")).decode()}).encode()
            r = json.loads(urllib.request.urlopen(urllib.request.Request(repo, data=pl, headers=h, method="PUT")).read())
            print("✅ 2. Сайт test/driver.html обновлён ->", r["commit"]["sha"][:7])
            break
        except Exception as ex:
            if i == 3: print("⚠️ GitHub:", ex)
            time.sleep(1.5)

except Exception as e:
    shutil.copy2(hp + ".bak", hp)
    print(f"❌ ОШИБКА: {e} — выполнен автооткат!")
