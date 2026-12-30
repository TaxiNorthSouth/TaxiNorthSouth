(function(){
  var wl = null, sid = localStorage.getItem("ns_drv_sid");
  if(!sid){ sid = "s" + Math.random().toString(36).slice(2) + Date.now(); localStorage.setItem("ns_drv_sid", sid); }
  function getDid(){ try{ return (typeof drv !== "undefined" && drv && drv.code) || JSON.parse(localStorage.getItem("ns_drv_obj")||"{}").code || ""; }catch(e){ return ""; } }
  async function keepAwake(){
    try{
      var on = (typeof drv !== "undefined" && drv && Number(drv.on_line) === 1);
      if("wakeLock" in navigator && document.visibilityState === "visible" && on){
        if(!wl) wl = await navigator.wakeLock.request("screen");
      } else if(wl){ await wl.release(); wl = null; }
    }catch(e){ wl = null; }
  }
  document.addEventListener("visibilitychange", keepAwake);
  setInterval(keepAwake, 4000);
  var origFetch = window.fetch;
  window.fetch = async function(u, o){
    if(String(u).indexOf("/api_post") !== -1 && o && o.body){
      try{
        var b = JSON.parse(o.body);
        if(["drv_line","drv_gps","drv_feed","drv_login","drv_claim"].indexOf(b.act) !== -1){ b.sid = sid; o.body = JSON.stringify(b); }
      }catch(e){}
    }
    var r = await origFetch.apply(this, arguments);
    if(String(u).indexOf("/api_post") !== -1){
      try{
        var cl = r.clone(), j = await cl.json();
        if(j && j.kicked){
          if(typeof drv !== "undefined" && drv && Number(drv.on_line) === 1){
            drv.on_line = 0;
            try{ localStorage.setItem("ns_drv_obj", JSON.stringify(drv)); }catch(e){}
            if(typeof renderWork === "function") renderWork();
            if(window.AndroidDriver && AndroidDriver.stopGps) AndroidDriver.stopGps();
            alert("⚠️ Вы вышли на линию с другого устройства. На этом устройстве смена остановлена.");
          }
        }
      }catch(e){}
    }
    return r;
  };
  setInterval(function(){ if(document.visibilityState === "visible"){ var d = getDid(); if(d) fetch("/api_post", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({act:"drv_claim", did:d, sid:sid})}); } }, 6000);
})();