if(location.pathname.indexOf("driver")!==-1)throw 0;
(function(){
  var st = document.createElement("style");
  st.textContent = "html.ns-night body, html.ns-night #sh, html.ns-night #cabPane { background:#0f172a !important; color:#f1f5f9 !important; } html.ns-night #ly img { filter:invert(0.9) hue-rotate(180deg) brightness(0.92) contrast(1.05) !important; } html.ns-night .inp, html.ns-night .b, html.ns-night .pill { background:#1e293b !important; color:#f8fafc !important; border-color:#334155 !important; } html.ns-night .b.on { background:#1e293b !important; border-color:#facc15 !important; }";
  document.head.appendChild(st);

  function applyTheme(mode){
    var h = new Date().getHours();
    var isNight = mode === "night" || (mode !== "day" && (h >= 19 || h < 7));
    document.documentElement.classList.toggle("ns-night", isNight);
    var btn = document.getElementById("nsThemeBtn");
    if(btn) btn.textContent = isNight ? "🌙" : "☀️";
  }

  function initBtn(){
    if(document.getElementById("nsThemeBtn")) return;
    var b = document.createElement("button");
    b.id = "nsThemeBtn";
    b.type = "button";
    b.style.cssText = "position:fixed;right:10px;top:154px;z-index:15;width:40px;height:40px;border-radius:50%;border:none;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.22);font-size:18px;cursor:pointer;";
    b.onclick = function(){
      var cur = document.documentElement.classList.contains("ns-night") ? "day" : "night";
      localStorage.setItem("ns_theme", cur);
      applyTheme(cur);
    };
    document.body.appendChild(b);
    applyTheme(localStorage.getItem("ns_theme") || "auto");
  }
  if(document.readyState === "loading") document.addEventListener("DOMContentLoaded", initBtn);
  else initBtn();
})();
