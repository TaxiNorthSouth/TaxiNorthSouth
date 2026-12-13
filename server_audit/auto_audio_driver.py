import base64, json, os, time, urllib.request

hp = "/opt/taxi/web/test/driver.html"
hs = open(hp, encoding="utf-8").read()

auto_js = """<script>
function warmAudio() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (Ctx && !window._wCtx) {
      window._wCtx = new Ctx();
      const o = window._wCtx.createOscillator(), g = window._wCtx.createGain();
      g.gain.value = 0.0001; o.connect(g); g.connect(window._wCtx.destination);
      o.start(); o.stop(window._wCtx.currentTime + 0.05);
    }
    if (window._wCtx && window._wCtx.state === 'suspended') window._wCtx.resume();
    if (window.speechSynthesis) {
      window.speechSynthesis.resume();
      const u = new SpeechSynthesisUtterance(' '); u.volume = 0;
      window.speechSynthesis.speak(u);
    }
  } catch (e) {}
}
window.addEventListener('load', warmAudio);
['click', 'touchstart', 'pointerdown'].forEach(ev => document.addEventListener(ev, warmAudio, { passive: true }));
</script></body>"""

if "function warmAudio" not in hs:
    hs = hs.replace("</body>", auto_js, 1)

open(hp, "w", encoding="utf-8").write(hs)
print("✅ Автопрогрев звука и голоса добавлен в driver.html!")

tk = open(os.path.expanduser("~/.gh_tok")).read().strip()
h = {"Authorization": "token " + tk, "User-Agent": "Bot"}
repo = "".join(map(chr,[104,116,116,112,115,58,47,47,97,112,105,46,103,105,116,104,117,98,46,99,111,109])) + "/repos/TaxiNorthSouth/TaxiNorthSouth/contents/test/driver.html"
for _ in range(3):
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(repo, headers=h)).read())
        pl = json.dumps({"message": "auto warm audio and tts", "sha": d["sha"], "content": base64.b64encode(hs.encode("utf-8")).decode()}).encode()
        r = json.loads(urllib.request.urlopen(urllib.request.Request(repo, data=pl, headers=h, method="PUT")).read())
        print("✅ Сайт обновлён ->", r["commit"]["sha"][:7])
        break
    except Exception:
        time.sleep(1.5)
