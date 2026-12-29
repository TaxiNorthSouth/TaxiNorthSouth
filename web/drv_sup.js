(function(){
  var lastId = -1, openBox = false;
  function getCode(){
    try{ if(typeof drv !== "undefined" && drv && drv.code) return drv.code; }catch(e){}
    try{ var o = JSON.parse(localStorage.getItem("ns_drv_obj")||"{}"); if(o.code) return o.code; }catch(e){}
    return "";
  }
  function ui(){
    var wb = document.getElementById("workBox");
    if(!wb || document.getElementById("drvSupBox")) return;
    var w = document.createElement("div");
    w.id = "drvSupBox"; w.className = "card"; w.style.marginTop = "10px";
    w.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b style="font-size:14px">💬 Связь с диспетчером</b><button type="button" id="dsToggle" style="width:auto!important;margin:0!important;padding:6px 12px!important;border-radius:8px;border:1px solid #475569;background:#1e293b;color:#fff;font-size:12px">Открыть</button></div><div id="dsBody" style="display:none;margin-top:8px"><div id="dsList" style="max-height:160px;overflow-y:auto;background:#0f172a;border-radius:8px;padding:8px;font-size:13px;margin-bottom:8px"></div><div style="display:flex;align-items:center;gap:6px;width:100%"><input id="dsInp" placeholder="Написать диспетчеру..." style="flex:1 1 auto!important;min-width:0!important;width:auto!important;margin:0!important;padding:9px 10px!important;border-radius:8px;border:1px solid #475569;background:#1e293b;color:#fff;font-size:13px"><button type="button" id="dsSend" style="flex:0 0 46px!important;width:46px!important;height:38px!important;margin:0!important;padding:0!important;border-radius:8px;border:none;background:#10b981;color:#fff;font-weight:700;font-size:16px">➤</button></div></div>`;
    wb.appendChild(w);
    document.getElementById("dsToggle").onclick = function(){ openBox = !openBox; document.getElementById("dsBody").style.display = openBox ? "block" : "none"; this.textContent = openBox ? "Свернуть" : "Открыть"; poll(); };
    document.getElementById("dsSend").onclick = async function(){
      var inp = document.getElementById("dsInp"), t = (inp.value||"").trim(), c = getCode();
      if(!t || !c) return; inp.value = "";
      await fetch("/api_post", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({act:"drv_sup_send", code:c, text:t})});
      poll();
    };
  }
  async function poll(){
    ui(); var c = getCode(); if(!c) return;
    try{
      var r = await fetch("/api_post", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({act:"drv_sup_list", code:c})});
      var j = await r.json(); if(!j.ok || !j.msgs) return;
      var box = document.getElementById("dsList"); if(!box) return;
      box.innerHTML = j.msgs.length ? j.msgs.map(function(m){
        var isA = m.sender === "adm";
        return `<div style="margin-bottom:6px;text-align:${isA?"left":"right"}"><span style="display:inline-block;padding:6px 10px;border-radius:10px;background:${isA?"#334155":"#065f46"};color:#f8fafc">${isA?"<b>Диспетчер:</b> ":""}${m.text.replace(/</g,"&lt;")}</span></div>`;
      }).join("") : `<div style="color:#94a3b8">Сообщений пока нет</div>`;
      box.scrollTop = box.scrollHeight;
      var last = j.msgs[j.msgs.length - 1];
      if(last && last.id > lastId){
        if(lastId !== -1 && last.sender === "adm"){
          openBox = true; document.getElementById("dsBody").style.display = "block"; document.getElementById("dsToggle").textContent = "Свернуть";
          if(typeof chimeAndSpeak === "function") chimeAndSpeak("Сообщение от диспетчера");
        }
        lastId = last.id;
      } else if(lastId === -1){ lastId = 0; }
    }catch(e){}
  }
  ui(); poll(); setInterval(poll, 3500);
})();
