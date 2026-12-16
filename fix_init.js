
(function(){
  function drawCarOverlay(cars, actCar){
    var w = document.getElementById('w');
    if(!w || typeof l2t !== 'function' || typeof cLat === 'undefined') return;
    var box = document.getElementById('liveCarBox');
    if(!box){
      box = document.createElement('div');
      box.id = 'liveCarBox';
      box.style.cssText = 'position:absolute;inset:0;pointer-events:none;z-index:13;';
      w.appendChild(box);
    }
    var W = w.clientWidth || window.innerWidth;
    var H = w.clientHeight || 320;
    var c = l2t(cLat, cLon, z);
    var x0 = c.x - W / 512, y0 = c.y - H / 512;
    var list = actCar ? [actCar] : (Array.isArray(cars) ? cars : []);
    var html = '';
    list.forEach(function(it){
      if(!it || !it.lat || !it.lon) return;
      var p = l2t(Number(it.lat), Number(it.lon), z);
      var px = Math.round((p.x - x0) * 256);
      var py = Math.round((p.y - y0) * 256);
      if(px < -50 || py < -50 || px > W + 50 || py > H + 50) return;
      var lbl = it.lbl ? '<div style="background:#111827;color:#fff;font-size:11px;font-weight:800;padding:2px 8px;border-radius:10px;margin-bottom:3px;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.35);">' + it.lbl + '</div>' : '';
      html += '<div style="position:absolute;left:' + px + 'px;top:' + py + 'px;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;">'
        + lbl
        + '<div style="width:44px;height:44px;border-radius:50%;background:#facc15;border:3px solid #111827;box-shadow:0 4px 12px rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;font-size:25px;">🚖</div>'
        + '</div>';
    });
    box.innerHTML = html;
  }

  window._lastCars = [];
  window._lastActCar = null;
  setInterval(function(){ drawCarOverlay(window._lastCars, window._lastActCar); }, 300);

  async function syncLive(){
    try{
      var ctrl = new AbortController();
      var tid = setTimeout(function(){ ctrl.abort(); }, 2500);
      var [rf, rr] = await Promise.all([
        fetch('/api_feed?t=' + Date.now(), {cache: 'no-store', signal: ctrl.signal}),
        fetch('/roster?t=' + Date.now(), {cache: 'no-store', signal: ctrl.signal})
      ]);
      clearTimeout(tid);
      var j = rf.ok ? await rf.json() : {};
      var jr = rr.ok ? await rr.json() : {};
      var allCars = Array.isArray(j.cars) ? j.cars : [];
      var activeList = Array.isArray(j.active) ? j.active : [];

      var busy = {};
      activeList.forEach(function(o){ if(o.did) busy[String(o.did)] = 1; });

      var freeCarsList = allCars.filter(function(c){ return !busy[String(c.did)]; });
      var dbFree = (Array.isArray(jr.drivers) ? jr.drivers : []).filter(function(d){ return Number(d.on_line) === 1 && !busy[String(d.code)]; });

      var cnt = dbFree.length;
      var fc = document.getElementById('fcnt');
      if(fc) fc.textContent = '· 🟢 На линии: ' + cnt;

      var actCar = null;
      if(typeof actId !== 'undefined' && actId){
        var hit = activeList.find(function(x){ return String(x.oid) === String(actId) || String(x.id) === String(actId); });
        if(hit){
          var stLbl = hit.st === 'arrived' ? '🚖 Ожидает вас' : (hit.st === 'riding' ? '🚖 В пути' : '🚖 Едет к вам');
          if(hit.d_lat && hit.d_lon){
            actCar = {lat: Number(hit.d_lat), lon: Number(hit.d_lon), lbl: stLbl};
          } else {
            var matchCar = allCars.find(function(c){ return String(c.did) === String(hit.did); }) || allCars[0];
            if(matchCar) actCar = {lat: Number(matchCar.lat), lon: Number(matchCar.lon), lbl: stLbl};
          }
        }
      }
      window._lastCars = freeCarsList;
      window._lastActCar = actCar;
      drawCarOverlay(freeCarsList, actCar);
    }catch(e){}
  }

  var ptADone = false;
  function fillPtA(){
    if(ptADone) return;
    if(typeof pts !== 'undefined' && Array.isArray(pts) && pts[0] && pts[0].txt && pts[0].txt.trim().length > 2){
      ptADone = true; return;
    }
    if(!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(async function(pos){
      try{
        if(ptADone) return;
        var la = pos.coords.latitude, lo = pos.coords.longitude;
        var r = await fetch('/rev_geo?format=jsonv2&lat=' + la + '&lon=' + lo + '&accept-language=ru', {cache: 'no-store'});
        if(!r.ok) return;
        var d = await r.json();
        var a = d.address || {};
        var hs = a.house_number || '';
        var area = a.road || a.pedestrian || a.suburb || a.neighbourhood || a.quarter || '';
        var lbl = area ? (hs ? (area + ', ' + hs) : area) : '';
        if(!lbl && d.display_name){
          var p = d.display_name.split(',').map(function(s){return s.trim();});
          lbl = (/^\d+[а-яА-Яa-zA-Z/-]*$/.test(p[0]) && p[1]) ? (p[1] + ', ' + p[0]) : p.slice(0, 2).join(', ');
        }
        if(!lbl) return;
        ptADone = true;
        if(typeof pts !== 'undefined' && Array.isArray(pts)){
          pts[0] = {lat: la, lon: lo, txt: lbl};
          if(typeof renderPts === 'function') renderPts();
          if(typeof calc === 'function') calc();
          else if(typeof updPrices === 'function') updPrices();
        }
        var inp0 = document.querySelector('input[placeholder*="Откуда"]');
        if(inp0 && !inp0.value) inp0.value = lbl;
      }catch(e){}
    }, function(){}, {enableHighAccuracy: true, timeout: 6000, maximumAge: 30000});
  }

  function startAll(){
    syncLive();
    fillPtA();
    setTimeout(fillPtA, 1500);
  }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', startAll);
  else startAll();
  setInterval(syncLive, 2000);
})();
