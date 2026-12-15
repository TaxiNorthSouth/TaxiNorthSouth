if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
var API='https://api.magasin.su';var YG_KEY='2271369d-66f4-4c36-a9b8-d1c48e81600b';var TT_KEY='qU8943zN2iG79iV7eS00663vC824425W';var pts=[{lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''}];
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=110,pinIdx=0,dragIdx=-1,typTmr=null,_wTmr=null,pollTmr=null;
var st=document.getElementById('st');
function el(id){return document.getElementById(id);}

function onInp(i,inp){
  if(pts[i]){pts[i].ok=false;window.kbLockUntil=Date.now()+700;pts[i].txt=inp.value;}
  clearTimeout(typTmr);
  if(inp.value.trim().length>=4){typTmr=setTimeout(function(){if(pts[i]&&!pts[i].ok)findAdr(i,true);},1400);}
}
function onBlurPt(i){clearTimeout(typTmr);if(pts[i]&&pts[i].txt&&pts[i].txt.trim().length>=4&&!pts[i].ok)findAdr(i,false);}

function stDrag(e,i){
  if(actId)return;if(e&&e.cancelable)e.preventDefault();dragIdx=i;
  function onMv(ev){
    if(dragIdx<0)return;if(ev&&ev.cancelable)ev.preventDefault();
    var cy=(ev.touches&&ev.touches[0])?ev.touches[0].clientY:ev.clientY,bx=el('ptsBox');if(!bx)return;
    for(var j=0;j<bx.children.length;j++){
      if(j===dragIdx)continue;
      var rc=bx.children[j].getBoundingClientRect();
      if(cy>=rc.top&&cy<=rc.bottom){
        var t=pts[dragIdx];pts.splice(dragIdx,1,pts[j]);pts.splice(j,1,t);dragIdx=j;renderPts();
        clearTimeout(window.drgTmr);window.drgTmr=setTimeout(function(){var ap=pts[pinIdx]||pts[0];if(ap&&ap.lat){cLat=ap.lat;cLon=ap.lon;}draw();calc();},250);break;
      }
    }
  }
  async function onUp(){
    document.removeEventListener('touchmove',onMv);document.removeEventListener('touchend',onUp);document.removeEventListener('touchcancel',onUp);document.removeEventListener('mousemove',onMv);document.removeEventListener('mouseup',onUp);
    dragIdx=-1;renderPts();var ap=pts[pinIdx]||pts[0];if(ap&&ap.lat){cLat=ap.lat;cLon=ap.lon;}draw();await calc();
  }
  document.addEventListener('touchmove',onMv,{passive:false});document.addEventListener('touchend',onUp);document.removeEventListener('touchcancel',onUp);document.addEventListener('mousemove',onMv);document.addEventListener('mouseup',onUp);
}

function renderPts(){
  var box=el('ptsBox');if(!box)return;box.innerHTML='';
  pts.forEach(function(p,i){
    var r=document.createElement('div');r.className='ir';r.style.alignItems='center';var ph=i===0?'Откуда':(i===pts.length-1?'Куда':'Остановка '+i);var v=(p&&p.txt?p.txt:'').replace(/"/g,''),dis=actId?'disabled':'',cc=(p&&p.ok)?'#dc2626':'#16a34a';var stB='width:34px;min-width:34px;padding:0;display:inline-flex;align-items:center;justify-content:center;';var plus=(!actId&&i===pts.length-1)?'<button type="button" class="sbtn" style="'+stB+'font-size:20px;font-weight:700;" onclick="addPt()">+</button>':'';var del=(!actId&&i>0&&pts.length>2)?'<button type="button" class="sbtn" style="'+stB+'font-size:15px;" onclick="delPt('+i+')">✕</button>':'';var grip=(!actId)?'<span class="sbtn" style="'+stB+'cursor:grab;touch-action:none;user-select:none;font-size:24px;line-height:1;" ontouchstart="stDrag(event,'+i+')" onmousedown="stDrag(event,'+i+')">≡</span>':'';var dc=i===0?'#16a34a':(i===pts.length-1?'#dc2626':'#f59e0b');r.innerHTML='<span style="width:10px;height:10px;border-radius:50%;background:'+dc+';flex-shrink:0;margin:0 8px 0 4px;"></span><input id="in'+i+'" oninput="onInp('+i+',this)" onblur="onBlurPt('+i+')" onfocus="window.kbLockUntil=Date.now()+700;setPinIdx('+i+')" class="inp" style="flex:1;min-width:0;" placeholder="'+ph+'" value="'+v+'" '+dis+'>'+plus+'<button type="button" class="sbtn" style="'+stB+'color:'+cc+';font-size:16px;" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+del+grip;
    box.appendChild(r);
  });
}
function addPt(){pts.push({lat:0,lon:0,txt:'',ok:false});renderPts();setPinIdx(pts.length-1);}
function delPt(i){if(pts.length>2&&i>0){pts.splice(i,1);if(pinIdx>=pts.length)setPinIdx(pts.length-1);renderPts();draw();calc();}}
function setT(n){tar=Number(n)||1;[1,2,3,4].forEach(function(k){var b=el('t'+k);if(b)b.classList.toggle('on',k===tar);});updPrices();}

function updPrices(){
  var p0=pts[0]||{},fr=(p0.txt||'').toLowerCase(),pol=fr.includes('полевск')||(p0.lat>1&&p0.lat<56.55);var t3=el('t3'),t4=el('t4');if(t3)t3.style.display=pol?'none':'flex';if(t4)t4.style.display=pol?'flex':'none';
  if((!pol&&tar===4)||(pol&&tar===3)){setT(1);return;}
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;}),ic=0;
  if(ok.length>=2&&lastKm>4){
    var hN=ok.some(function(p){return p.lat>=56.475;}),hS=ok.some(function(p){return p.lat<=56.455;});
    var oP=ok.some(function(p){return p.lat>56.54||p.lat<56.39||p.lon<60.12||p.lon>60.31;}),oE=ok.some(function(p){return p.lat>56.98||p.lat<56.70||p.lon<60.35||p.lon>60.85;});
    if(pol){if(oP)ic=Math.max(0,lastKm-4);else if(hN&&hS)ic=4;}else if(oE&&lastKm>12)ic=Math.max(0,lastKm-10);
  }
  var cK=Math.max(0,lastKm-ic),st2=pts.length-2,r5=function(x){return Math.round(x/5)*5;};
  var v1=!pol?Math.max(125,r5(125+Math.max(0,cK-1)*13.9+ic*33+Math.max(0,lastMin-2.5)*3.6+st2*15)):Math.max(110,r5(110+Math.max(0,cK-0.5)*11.5+ic*33+Math.max(0,lastMin-1.5)*5.7+st2*10));
  var v2=!pol?Math.max(145,r5(145+Math.max(0,cK-1)*15+ic*38+Math.max(0,lastMin-2)*3.5+st2*18)):Math.max(125,r5(125+Math.max(0,cK-0.5)*13+ic*38+Math.max(0,lastMin-1.5)*6.4+st2*15));
  var v3=Math.max(195,r5(195+Math.max(0,cK-1)*18+ic*44+Math.max(0,lastMin-2)*8+st2*20)),v4=Math.max(135,r5(v1*1.2)),arr=[v1,v2,v3,v4];
  [1,2,3,4].forEach(function(k,i){var v=arr[i],b=el('p'+k);if(b)b.textContent=v+' ₽';if(k===(tar||1))lastP=v;});if(lastKm>0&&st&&!actId)st.textContent='Маршрут: '+lastKm+' км (~'+lastMin+' мин) · '+lastP+' ₽';var pl=el('cPinLbl');if(pl&&!actId&&pinIdx>0&&lastKm>0)pl.textContent=(pinIdx===pts.length-1?'🔴 Куда едем':'🟡 Остановка')+' · '+lastP+' ₽';
}



window._ygExhausted = false;

function _normPolevQ(q){
  var s = String(q || '').trim()
    .replace(/\bмкр\.?\s*/gi, 'микрорайон ')
    .replace(/\bялунина\b/gi, 'микрорайон Ялунина')
    .replace(/\bелунина\b/gi, 'микрорайон Ялунина').replace(/\bимени\s+ялунина\b/gi, 'микрорайон Ялунина')
    .replace(/\bзеленый\s*бор\s*-?\s*1\b/gi, 'микрорайон Зелёный Бор-1')
    .replace(/\bзелёный\s*бор\s*-?\s*1\b/gi, 'микрорайон Зелёный Бор-1')
    .replace(/\bзеленый\s*бор\s*-?\s*2\b/gi, 'микрорайон Зелёный Бор-2')
    .replace(/\bзелёный\s*бор\s*-?\s*2\b/gi, 'микрорайон Зелёный Бор-2')
    .replace(/\bзеленый\s*бор\b/gi, 'микрорайон Зелёный Бор')
    .replace(/\bзелёный\s*бор\b/gi, 'микрорайон Зелёный Бор')
    .replace(/\bберезовая\s*роща\b/gi, 'микрорайон Берёзовая Роща')
    .replace(/\bберёзовая\s*роща\b/gi, 'микрорайон Берёзовая Роща')
    .replace(/\bчеремушки\b/gi, 'микрорайон Черёмушки')
    .replace(/\bчерёмушки\b/gi, 'микрорайон Черёмушки')
    .replace(/\bюжный\b/gi, 'Южный микрорайон')
    .replace(/\bвторой\s*микрорайон\b/gi, '2-й микрорайон')
    .replace(/\b2\s*микрорайон\b/gi, '2-й микрорайон')
    .replace(/\bмаркса\b/gi, 'Карла Маркса');
  if(!/полевской/i.test(s)) s = 'Полевской, ' + s;
  return s;
}

async function findAdr(i){
  var inp = document.getElementById('t' + i);
  var q = (inp ? inp.value : (pts[i] ? pts[i].txt : '')).trim();
  if(!q) return;
  var stEl = document.getElementById('st');
  if(stEl) stEl.textContent = '⏳ Ищем адрес...';
  var fullQ = _normPolevQ(q);
  var lat = 0, lon = 0, label = '';

  if(!window._ygExhausted && typeof YG_KEY !== 'undefined' && YG_KEY){
    try{
      var ry = await fetch('https://geocode-maps.yandex.ru/1.x/?apikey=' + YG_KEY + '&format=json&bbox=59.95,56.30~60.35,56.60&geocode=' + encodeURIComponent(fullQ), {signal: AbortSignal.timeout(4000)});
      if(ry.status === 403 || ry.status === 429){
        window._ygExhausted = true;
      } else if(ry.ok){
        var jy = await ry.json(), fmy = jy.response.GeoObjectCollection.featureMember || [];
        if(fmy.length){
          var go = fmy[0].GeoObject, pos = (go.Point.pos || '').split(' ');
          if(pos.length === 2){
            lon = parseFloat(pos[0]); lat = parseFloat(pos[1]);
            var gn = (go.name || '').trim(), gd = (go.description || '').split(',')[0].trim();
            label = (gn && !/[а-яё]{3,}/i.test(gn) && gd && !/полевской/i.test(gd)) ? (gd + ', ' + gn) : (gn || q);
          }
        }
      }
    }catch(e){}
  }

  if(!lat){
    try{
      var r1 = await fetch('https://photon.komoot.io/api/?limit=5&lat=56.44&lon=60.18&q=' + encodeURIComponent(fullQ), {signal: AbortSignal.timeout(6000)});
      if(r1.ok){
        var j1 = await r1.json(), feats = j1.features || [];
        for(var k = 0; k < feats.length; k++){
          var g = feats[k].geometry && feats[k].geometry.coordinates;
          var pr = feats[k].properties || {};
          if(g && g.length === 2 && g[1] > 56.30 && g[1] < 56.60 && g[0] > 59.95 && g[0] < 60.40){
            lon = g[0]; lat = g[1];
            var stN = pr.street || pr.district || pr.locality || pr.name || '';
            var hsN = pr.housenumber || '';
            label = (stN && hsN && stN !== hsN) ? (stN + ', ' + hsN) : (stN || q);
            break;
          }
        }
      }
    }catch(e){}
  }

  if(!lat){
    try{
      var r2 = await fetch('https://nominatim.openstreetmap.org/search?format=json&addressdetails=1&limit=3&q=' + encodeURIComponent(fullQ), {headers:{'Accept-Language':'ru'}, signal: AbortSignal.timeout(6000)});
      if(r2.ok){
        var j2 = await r2.json();
        if(j2 && j2.length){
          lat = parseFloat(j2[0].lat); lon = parseFloat(j2[0].lon);
          var ad = j2[0].address || {};
          var stA = ad.road || ad.suburb || ad.quarter || ad.neighbourhood || '';
          var hsA = ad.house_number || '';
          label = (stA && hsA) ? (stA + ', ' + hsA) : (stA || q);
        }
      }
    }catch(e){}
  }

  if(lat && lon){
    window.kbLockUntil = Date.now() + 2500;
    pts[i].lat = lat; pts[i].lon = lon; pts[i].txt = label || q;
    if(stEl) stEl.textContent = 'Укажите адреса маршрута';
    setPinIdx(i); renderPts();
    var _mp = (typeof m !== 'undefined' && m && typeof m.setCenter === 'function') ? m : window.map; if(_mp && typeof _mp.setCenter === 'function') _mp.setCenter([lat, lon], 17);
    draw();
    if(typeof calcRoute === 'function') calcRoute();
    else if(typeof updTar === 'function') updTar();
  } else {
    if(stEl) stEl.textContent = 'Адрес не найден';
  }
}

async function revGeo(i){
  if(Date.now() < (window.kbLockUntil || 0)) return;
  if(pts[i] && pts[i].lat && typeof draw === 'function') draw();
  var p = pts[i]; if(!p || !p.lat) return;
  var nm = '', stFound = '';

  if(!window._ygExhausted && typeof YG_KEY !== 'undefined' && YG_KEY){
    try{
      var ry = await fetch('https://geocode-maps.yandex.ru/1.x/?apikey=' + YG_KEY + '&format=json&geocode=' + p.lon + ',' + p.lat, {signal: AbortSignal.timeout(4000)});
      if(ry.status === 403 || ry.status === 429){
        window._ygExhausted = true;
      } else if(ry.ok){
        var jy = await ry.json(), fmy = jy.response.GeoObjectCollection.featureMember || [];
        for(var k = 0; k < fmy.length; k++){
          var go = fmy[k].GeoObject, gn = (go.name||'').replace(/^,\s*/,'').trim(), gd = (go.description||'').split(',')[0].trim();
          if(!nm && gn) nm = gn;
          if(!stFound && gd && !/полевской|свердловская/i.test(gd)) stFound = gd;
          if(/[а-яё]{3,}/i.test(gn) && !/полевской|свердловская/i.test(gn)){ nm = gn; break; }
        }
        if(nm && !/[а-яё]{3,}/i.test(nm) && stFound) nm = stFound + ', ' + nm;
        else if(!nm && stFound) nm = stFound;
      }
    }catch(e){}
  }

  if(!nm || !/[а-яё]{3,}/i.test(nm)){
    try{
      var r1 = await fetch('https://photon.komoot.io/reverse?lat=' + p.lat + '&lon=' + p.lon, {signal: AbortSignal.timeout(5000)});
      if(r1.ok){
        var j1 = await r1.json(), feats = j1.features || [];
        if(feats.length){
          var pr = feats[0].properties || {};
          var stN = pr.street || pr.district || pr.locality || pr.name || '';
          var hsN = pr.housenumber || '';
          if(stN && hsN && stN !== hsN) nm = stN + ', ' + hsN;
          else if(stN) nm = stN;
          else if(hsN) nm = hsN;
        }
      }
    }catch(e){}
  }

  if(!nm || !/[а-яё]{3,}/i.test(nm)){
    try{
      var r2 = await fetch('https://nominatim.openstreetmap.org/reverse?format=json&addressdetails=1&lat=' + p.lat + '&lon=' + p.lon, {headers:{'Accept-Language':'ru'}, signal: AbortSignal.timeout(5000)});
      if(r2.ok){
        var j2 = await r2.json(), ad = j2.address || {};
        var stA = ad.road || ad.suburb || ad.quarter || ad.neighbourhood || ad.village || '';
        var hsA = ad.house_number || '';
        if(stA && hsA) nm = stA + ', ' + hsA;
        else if(stA) nm = stA;
        else if(hsA) nm = hsA;
      }
    }catch(e){}
  }

  if(nm){
    pts[i].txt = nm; pts[i].lat = p.lat; pts[i].lon = p.lon;
    if(typeof saveIp === 'function') saveIp(p.lat, p.lon);
    setPinIdx(i); renderPts(); draw();
    if(typeof calcRoute === 'function') calcRoute();
    else if(typeof updTar === 'function') updTar();
  }
}

function _deadFindAdr(i){
  var inp = document.getElementById('t' + i);
  var q = (inp ? inp.value : (pts[i] ? pts[i].txt : '')).trim();
  if(!q) return;
  var stEl = document.getElementById('st');
  if(stEl) stEl.textContent = '⏳ Ищем адрес...';
  var fullQ = /полевской/i.test(q) ? q : ('Полевской, ' + q);
  if(window.ymaps && typeof ymaps.geocode === 'function'){
    ymaps.geocode(fullQ, { boundedBy: [[56.35, 60.05], [56.55, 60.30]], strictBounds: false, results: 1 }).then(function(res){
      var obj = res.geoObjects.get(0);
      if(obj){
        var coords = obj.geometry.getCoordinates();
        var lat = coords[0], lon = coords[1];
        var addrLine = (typeof obj.getAddressLine === 'function' ? obj.getAddressLine() : '') || '';
        var cleanName = addrLine.replace(/^Россия,\s*Свердловская область,\s*Полевской,\s*/i, '').trim() || q;
        window.kbLockUntil = Date.now() + 2500;
        pts[i].lat = lat; pts[i].lon = lon; pts[i].txt = cleanName;
        if(stEl) stEl.textContent = 'Укажите адреса маршрута';
        setPinIdx(i); renderPts();
        var _mp = (typeof m !== 'undefined' && m && typeof m.setCenter === 'function') ? m : window.map; if(_mp && typeof _mp.setCenter === 'function') _mp.setCenter([lat, lon], 17);
        draw();
        if(typeof calcRoute === 'function') calcRoute();
        else if(typeof updTar === 'function') updTar();
      } else {
        if(stEl) stEl.textContent = 'Адрес не найден';
      }
    }, function(){
      if(typeof _oldFindAdr === 'function') _oldFindAdr(i);
    });
  } else if(typeof _oldFindAdr === 'function'){
    _oldFindAdr(i);
  }
}

async function _oldFindAdr(i,keepTxt){
  var inp=el('in'+i),q=(inp?inp.value:(pts[i]?pts[i].txt:'')).trim();if(!q)return;if(st&&!actId)st.textContent='🔍 Ищу...';var ql=q.toLowerCase().replace(/ё/g,'е'),p0=pts[0]||{},fr=(p0.txt||'').toLowerCase();var anyPol=pts.some(function(x){return x&&((x.txt||'').toLowerCase().includes('полевск')||(x.lat>1&&x.lat<56.55));});
  var polLoc=/зелен|ялунин|березов|черемуш|красн\S*\s*горк|станцион|косой|мраморск|курганов|полднев|зюзел|раскуих|северск|южн/.test(ql);
  var ct=(polLoc||anyPol||fr.includes('полевск')||(typeof cLat!=='undefined'&&cLat>1&&cLat<56.55))?'Полевской':'Екатеринбург',altPol=(ct!=='Полевской');
  async function gs(qry,raw){
    try{
  var r=await fetch('https://geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&results=1&ll=60.18,56.44&spn=0.9,0.9&geocode='+encodeURIComponent(qry));
      var j=await r.json(),fm=j.response.GeoObjectCollection.featureMember;
      if(fm&&fm.length){
        var g=fm[0].GeoObject,md=(g.metaDataProperty&&g.metaDataProperty.GeocoderMetaData)||{},kd=md.kind||'',pr=md.precision||'';if(!raw&&qry.includes(',')&&(kd==='locality'||(/\d/.test(qry.split(',').slice(1).join(','))&&pr!=='exact')))return null;var ps=g.Point.pos.split(' ');return {lat:parseFloat(ps[1]),lon:parseFloat(ps[0]),nm:g.name||qry};
      }
    }catch(e){}return null;
  }
  var hasCity=q.toLowerCase().includes('полевск')||q.toLowerCase().includes('екатеринбург');var it=hasCity?await gs(q):(await gs(ct+', '+q)||await gs((altPol?'Полевской':'Екатеринбург')+', '+q)||await gs(q,1));
  if(it){
    var nm=it.nm||q;pts[i].lat=it.lat;pts[i].lon=it.lon;pts[i].ok=!actId;window.kbLockUntil=Date.now()+700;
    if(!keepTxt||document.activeElement!==el('in'+i))pts[i].txt=nm;cLat=pts[i].lat;cLon=pts[i].lon;if(typeof saveLp==='function')saveLp(cLat,cLon);
    setPinIdx(i);renderPts();draw();await calc();
  }else if(st)st.textContent='Адрес не найден';
}

async function _deadRevGeo(i){
  if(Date.now()<(window.kbLockUntil||0))return;
  var p=pts[i];if(!p||!p.lat)return;
  var nm='';
  try{
    var r1=await fetch('https://geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+p.lon+','+p.lat,{signal:AbortSignal.timeout(2000)});
    if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length)nm=fm[0].GeoObject.name;}
  }catch(e){}
  if(!nm){
    try{
      var r2=await fetch('https://nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon,{signal:AbortSignal.timeout(2500)});var j2=await r2.json();if(j2&&j2.address){var rd=j2.address.road||'',hn=j2.address.house_number||'';nm=(rd+(hn?', '+hn:''))||'Точка на карте';}
    }catch(e){}
  }
  if(nm){p.txt=nm;renderPts();draw();calc();if(i===0)setPinIdx(1);}
}

async function calc(){
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});if(ok.length<2){updPrices();return;}
  var locs=ok.map(function(p){return p.lat+','+p.lon;}).join(':');
  try{
    var r=await fetch('https://api.tomtom.com/routing/1/calculateRoute/'+locs+'/json?key='+TT_KEY,{signal:AbortSignal.timeout(3000)});
    var j=await r.json(),sm=j.routes[0].summary;lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));
  }catch(e){
    var dx=Math.hypot(ok[0].lat-ok[ok.length-1].lat,ok[0].lon-ok[ok.length-1].lon)*111;
    lastKm=Math.max(1,Math.round(dx*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));
  }
  updPrices();
}

function setPinIdx(i){
  var cp=el('cPin');if(cp)cp.style.display=actId?'none':'flex';pinIdx=i;var lb=el('cPinLbl');if(!lb)return;
  var last=pts.length-1;
  lb.textContent=i===0?'🟢 Подача сюда':((i===last?'🔴 Куда едем':'🟡 Остановка')+(lastKm>0&&!actId?' · '+lastP+' ₽':''));lb.style.background=i===0?'#ffea00':(i===last?'#fee2e2':'#fef3c7');
}
function onPinMove(){
  if(actId)return;
  if(pinIdx===0&&pts[0]&&pts[0].ok&&pts.length>1)setPinIdx(pts.length-1);
  var p=pts[pinIdx];if(!p)return;
  p.lat=cLat;p.lon=cLon;revGeo(pinIdx);
}

function distM(la1,lo1,la2,lo2){
  if(!la1||!lo1||!la2||!lo2)return 0;
  var R=6371000,d1=(la2-la1)*Math.PI/180,d2=(lo2-lo1)*Math.PI/180;
  var a=Math.sin(d1/2)*Math.sin(d1/2)+Math.cos(la1*Math.PI/180)*Math.cos(la2*Math.PI/180)*Math.sin(d2/2)*Math.sin(d2/2);
  return R*2*Math.atan2(Math.sqrt(a),Math.sqrt(1-a));
}
function canPressOut(r){
  try{
    var lg=JSON.parse(localStorage.getItem('ns_last_gps')||'null');
    if(!lg||!lg.lat||!lg.lon||!r.lat1||!r.lon1)return true;
    return distM(lg.lat,lg.lon,Number(r.lat1),Number(r.lon1))<=300;
  }catch(e){return true;}
}

function calcWaitInfo(t0,tc){
  var s0=Number(t0)||Math.floor(Date.now()/1000),elap=Math.max(0,Math.floor(Date.now()/1000)-s0);
  var freeSec=(tc==='comfort'||tc==='comfort_plus')?180:120;var rate=(tc==='comfort_plus')?7:((tc==='comfort'||tc==='delivery'||tc==='courier')?6:5);
  var paidMins=elap>=freeSec+30?Math.floor((elap-freeSec-30)/60)+1:0;
  return {elap:elap,freeSec:freeSec,rate:rate,paidMins:paidMins,fee:paidMins*rate};
}
function stopWaitTimer(){if(_wTmr){clearInterval(_wTmr);_wTmr=null;}var wb=el('waitBox');if(wb)wb.style.display='none';}
function startWaitTimer(t0,tc){
  stopWaitTimer();var wb=el('waitBox');if(!wb)return;wb.style.display='block';
  var tick=function(){
    var inf=calcWaitInfo(t0,tc),m=Math.floor(inf.elap/60),sc=inf.elap%60,ts=m+':'+(sc<10?'0':'')+sc;
    if(inf.elap<inf.freeSec){
      var rem=inf.freeSec-inf.elap,rm=Math.floor(rem/60),rs=rem%60;
      wb.innerHTML='⏳ Бесплатное ожидание: '+rm+':'+(rs<10?'0':'')+rs+'<br>(далее '+inf.rate+' ₽/мин)';
    }else{
      wb.innerHTML='⏳ Платное ожидание: '+ts+'<br>(+'+inf.fee+' ₽ · '+inf.rate+' ₽/мин)';
    }
  };
  tick();_wTmr=setInterval(tick,1000);
}

function loadRide(){try{var r=JSON.parse(localStorage.getItem('ns_ride')||'null');return r&&r.oid?r:null;}catch(e){return null;}}function saveRide(r){try{if(r)localStorage.setItem('ns_ride',JSON.stringify(r));else localStorage.removeItem('ns_ride');}catch(e){}}

function clearRideUI(){
  saveRide(null);actId=null;
  if(pollTmr){clearInterval(pollTmr);pollTmr=null;}
  stopWaitTimer();
  var cp=el('cPin');if(cp)cp.style.display='flex';var tr=el('tarRow');if(tr)tr.style.display='flex';var ob=el('obtn');if(ob)ob.style.display='block';var bg=el('actPrc');if(bg)bg.style.display='none';var cb=el('cancBtn');if(cb)cb.style.display='none';var dc=el('drvCard');if(dc)dc.style.display='none';var outB=el('outBtn');if(outB){outB.style.display='none';outB.disabled=false;outB.style.opacity='1';outB.textContent='👋 Выхожу';}var rcb=el('rideCancBtn');if(rcb)rcb.style.display='none';pts=[{lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''}];
  lastKm=0;lastMin=0;setPinIdx(0);updPrices();renderPts();draw();
  if(st)st.textContent='Укажите адреса маршрута';
}

function paintRide(r){
  if(!r){clearRideUI();return;}
  actId=String(r.oid);
  if(pts.length>=2&&!pts[0].txt&&r.fr){
    pts[0].txt=r.fr;pts[0].lat=r.lat1||0;pts[0].lon=r.lon1||0;
    pts[pts.length-1].txt=r.to;pts[pts.length-1].lat=r.lat2||0;pts[pts.length-1].lon=r.lon2||0;
    renderPts();
  }
  var cp=el('cPin');if(cp)cp.style.display='none';var tr=el('tarRow');if(tr)tr.style.display='none';var ob=el('obtn');if(ob)ob.style.display='none';var bg=el('actPrc');if(bg){bg.textContent='🚕 '+(r.tn||'Эконом')+(r.p?' · '+r.p+' ₽':'');bg.style.display='block';}var outB=el('outBtn');
  if(outB){
    if(r.st==='arr'){var ok3=canPressOut(r);outB.style.display='block';if(!ok3){outB.disabled=true;outB.style.opacity='0.55';outB.textContent='📍 Вы дальше 300 м от точки подачи';}else if(!r.outSent){outB.disabled=false;outB.style.opacity='1';outB.textContent='👋 Выхожу';}}else outB.style.display='none';
  }
  var rcb=el('rideCancBtn');if(rcb)rcb.style.display=(r.st==='acc'||r.st==='arr')?'block':'none';if(r.st==='search'){
    stopWaitTimer();
    var dc=el('drvCard');if(dc)dc.style.display='none';var cb=el('cancBtn');if(cb)cb.style.display='block';if(st)st.textContent='🔍 Ищем свободную машину...';
    return;
  }
  var cb=el('cancBtn');if(cb)cb.style.display='none';var dc=el('drvCard');if(dc)dc.style.display='block';var dcar=el('drvCar');if(dcar)dcar.textContent=r.car||'Назначен автомобиль';var dinfo=el('drvInfo');if(dinfo){var sub=r.st==='riding'?'В пути':(r.st==='arr'?'Ожидает':'Едет к вам');dinfo.textContent=(r.dn||'Водитель')+' · '+sub;
  }
  var dtel=el('drvTel');
  if(dtel){
    if(r.dp){dtel.href='tel:+'+String(r.dp).replace(/\D/g,'');dtel.style.display='inline-block';}else dtel.style.display='none';
  }
  if(r.st==='acc'){stopWaitTimer();if(st)st.textContent='🚕 Водитель едет к вам';}else if(r.st==='arr'){if(st)st.textContent='📍 Водитель на месте';startWaitTimer(r.wait_t0||Math.floor(Date.now()/1000),r.tc||'econom');}else if(r.st==='riding'){stopWaitTimer();if(st)st.textContent='🛣 Вы в пути'+(r.p?' · '+r.p+' ₽':'');}
}

async function apiPost(pl){
  var r=await fetch(API+'/',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(pl),signal:AbortSignal.timeout(10000)});if(!r.ok)throw new Error('HTTP '+r.status);
  return await r.json();
}

async function pollRide(){
  var r=loadRide();if(!r)return;
  try{
    var res=await fetch(API+'/feed?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(5000)});
    if(!res.ok)return;
    var j=await res.json(),oid=String(r.oid);
    var act=(j.active||[]).find(function(x){return String(x.oid)===oid;});
    var opn=(j.open||[]).find(function(x){return String(x.oid)===oid;});
    if(act){
      var mp={taken:'acc',arrived:'arr',riding:'riding'},nst=mp[act.st]||act.st;if(nst==='done'||nst==='canc'){clearRideUI();return;}r.st=nst;r.dn=act.dn||'';r.dp=act.dp||'';r.car=act.car||'';
      if(act.p)r.p=act.p;
      if(act.wait_t0)r.wait_t0=act.wait_t0;
      saveRide(r);paintRide(r);
    }else if(opn){
      r.st='search';saveRide(r);paintRide(r);
    }else{
      clearRideUI();
    }
  }catch(e){}
}
function startPoll(){if(!pollTmr)pollTmr=setInterval(pollRide,2000);}

async function sendOrder(){
  if(loadRide())return;
  for(var idx=0;idx<pts.length;idx++){
    var inp=el('in'+idx),val=(inp?inp.value:(pts[idx]?pts[idx].txt:'')).trim();
    if(val&&(!pts[idx].lat||pts[idx].txt!==val)){pts[idx].txt=val;await findAdr(idx);}
  }
  var ph=(localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}var ok=pts.filter(function(p){return p&&(p.txt||(p.lat&&p.lon));}).map(function(p){if(!p.txt)p.txt='Точка на карте';return p;});if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}
  var oid=Date.now()%90000+10000,tIdx=(Number(tar)||1)||1;
  var tc=(['econom','comfort','comfort_plus','delivery'][tIdx-1])||'econom';var tn=(['Эконом','Комфорт','Комфорт+','Доставка'][tIdx-1])||'Эконом';
  var pr=Number(lastP)||0,km=Number(lastKm)||0,mn=Number(lastMin)||0;
  var fr=ok[0].txt,to=ok.slice(1).map(function(x){return x.txt;}).join(' -> ');var r={oid:oid,st:'search',fr:fr,to:to,p:pr,km:km,tc:tc,tn:tn,ph:ph,lat1:ok[0].lat||0,lon1:ok[0].lon||0,lat2:ok[ok.length-1].lat||0,lon2:ok[ok.length-1].lon||0};
  saveRide(r);paintRide(r);startPoll();
  try{
    await apiPost({act:'new',oid:oid,fr:fr,to:to,lat1:r.lat1,lon1:r.lon1,lat2:r.lat2,lon2:r.lon2,p:pr,pkm:pr,km:km,min:mn,tc:tc,tn:tn,ph:ph});
    setTimeout(pollRide,400);
  }catch(e){if(st)st.textContent='⚠️ Не ушло: '+(e.message||e);}
}

async function cancelOrder(){
  var r=loadRide();if(!r)return;
  if(!confirm('Отменить заказ?'))return;
  var oid=r.oid;clearRideUI();
  try{await apiPost({act:'canc',oid:oid});}catch(e){}
}
async function sendOut(){
  var r=loadRide();if(!r||r.st!=='arr'||!canPressOut(r))return;
  r.outSent=true;saveRide(r);
  var outB=el('outBtn');if(outB){outB.disabled=true;outB.textContent='✅ Водитель уведомлён';}try{await apiPost({act:'out',oid:r.oid});}catch(e){}
}

function syncAuthPhone(){var sv=localStorage.getItem('ns_ph')||'',cb=el('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function openCab(){
  var bg=el('cabBg'),pn=el('cabPane');if(bg)bg.style.display='block';if(pn)setTimeout(function(){pn.style.transform='translateX(0)';},10);var sv=localStorage.getItem('ns_ph')||'',lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(sv){el('cabPh').value=sv;if(lr)lr.style.display='none';if(lo)lo.style.display='block';var cch=JSON.parse(localStorage.getItem('ns_cab')||'null');if(cch&&cch.data)renderCab(cch.data);loadCab();}else{if(lr)lr.style.display='flex';if(lo)lo.style.display='none';}
}
function closeCab(){var bg=el('cabBg'),pn=el('cabPane');if(pn)pn.style.transform='translateX(-105%)';setTimeout(function(){if(bg)bg.style.display='none';},220);syncAuthPhone();}
function renderCab(cb){
  if(!cb)return;
  var d10=(localStorage.getItem('ns_ph')||'').replace(/\D/g,'').slice(-10);localStorage.setItem('ns_cab',JSON.stringify({d10:d10,data:cb}));var lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(lr)lr.style.display='none';if(lo)lo.style.display='block';var b=el('cabBody');if(!b)return;b.innerHTML='';var phf=d10.length>=10?'+7 ('+d10.slice(-10,-7)+') '+d10.slice(-7,-4)+'-'+d10.slice(-4,-2)+'-'+d10.slice(-2):d10;var hdr=document.createElement('div');hdr.style.cssText='padding:8px 10px;margin-bottom:8px;background:#f5f6f8;border-radius:8px;font-size:13px;font-weight:600;';hdr.textContent='📱 '+phf;b.appendChild(hdr);
  
  if(cb.p&&cb.p.length){
    cb.p.forEach(function(tr){
      var row=document.createElement('div');row.style.cssText='border-bottom:1px solid #eee;padding:6px 0;font-size:13px';row.innerHTML='<div><b>Заказ #'+(tr[0]||'')+'</b> · '+(tr[3]||'')+(tr[5]?' · 📏 '+tr[5]+' км':'')+'</div><div style="color:#555">'+(tr[1]||'')+' → '+(tr[2]||'')+'</div>';var btn=document.createElement('button');btn.type='button';btn.style.cssText='margin-top:6px;padding:5px 10px;border-radius:8px;border:1px solid #eab308;background:#fef9c3;font-weight:700;font-size:12px;';btn.textContent='🔁 Повторить';btn.addEventListener('click',function(){closeCab();pts=[{lat:0,lon:0,txt:tr[1]||''},{lat:0,lon:0,txt:tr[2]||''}];renderPts();if(pts[0].txt)findAdr(0,1);if(pts[1].txt)findAdr(1,1);});
      row.appendChild(btn);b.appendChild(row);
    });
  }else{
    var emp=document.createElement('div');emp.style.cssText='color:#777;font-size:13px';emp.textContent='История поездок пока пуста';b.appendChild(emp);
  }
}
async function loadCab(){
  var elPh=el('cabPh'),ph=(elPh?elPh.value:(localStorage.getItem('ns_ph')||'')).trim(),d10=ph.replace(/\D/g,'').slice(-10);
  if(d10.length<10)return;
  localStorage.setItem('ns_ph',ph);syncAuthPhone();var lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(lr)lr.style.display='none';if(lo)lo.style.display='block';var b=el('cabBody');
  try{
    var res=await apiPost({act:'cab',ph:ph});
    if(res&&res.cab){renderCab(res.cab);return;}
  }catch(e){}
  if(b&&!b.querySelector('b'))b.innerHTML='История поездок пока пуста';
}
function logoutCab(){localStorage.removeItem('ns_ph');localStorage.removeItem('ns_cab');var lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(lr)lr.style.display='flex';if(lo)lo.style.display='none';var b=el('cabBody');if(b)b.textContent='Введите номер телефона для просмотра истории поездок.';var ci=el('cabPh');if(ci)ci.value='+7';syncAuthPhone();}

async function updFleet(){return;return;
  try{
    var r=await fetch(API+'/roster?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(8000)});
    if(!r.ok)return;
    var j=await r.json(),l=j.drivers||[],seenD={};
    var cnt=l.filter(function(d){if(Number(d.on_line)!==1)return false;var k=String(d.ph||d.phone||d.code||'').replace(/\D/g,'').slice(-10)||String(d.code);if(seenD[k])return false;seenD[k]=1;return true;}).length;var fc=el('fcnt');if(fc)fc.textContent='· 🟢 На линии: '+cnt;
  }catch(e){}
}

renderPts();syncAuthPhone();updPrices();draw();getGps(true);updFleet();setInterval(updFleet,8000);
var initRide=loadRide();if(initRide){paintRide(initRide);startPoll();pollRide();}


(function(){
  async function syncFreeFleet(){
    try{
      var [r1, r2] = await Promise.all([
        fetch('https://api.magasin.su/roster?t=' + Date.now(), {cache:'no-store', signal:AbortSignal.timeout(5000)}),
        fetch('https://api.magasin.su/feed?t=' + Date.now(), {cache:'no-store', signal:AbortSignal.timeout(5000)})
      ]);
      if(!r1.ok) return;
      var j1 = await r1.json(), l = j1.drivers || [], busy = {};
      if(r2.ok){
        var j2 = await r2.json();
        (j2.active || []).forEach(function(o){ if(o.did) busy[String(o.did)] = 1; });
      }
      var cnt = l.filter(function(x){ return Number(x.on_line) === 1 && !busy[String(x.code)]; }).length;
      document.querySelectorAll('div,span,b').forEach(function(n){
        if(n.children.length === 0 && /На линии:/.test(n.textContent)) n.textContent = 'На линии: ' + cnt;
      });
    }catch(e){}
  }
  syncFreeFleet();
  setInterval(syncFreeFleet, 4000);

  setInterval(function(){
    var r = null; try{ r = JSON.parse(localStorage.getItem('ns_ride')||'null'); }catch(e){}
    if(r && r.st === 'arrived' && !Number(r.wait_t0||0)){
      var wb = document.getElementById('waitBox');
      if(wb){ wb.style.display='block'; wb.textContent='⏳ Водитель подъезжает к точке подачи — ожидание запустится при подъезде'; }
    }
  }, 800);

  var _origRev = window.revGeo;
  window.revGeo = async function(i){
    if(Date.now() < (window.kbLockUntil||0)) return;
    var p = pts[i]; if(!p || !p.lat) return;
    var nm = '', stFound = '';
    try{
      var r1 = await fetch('https://geocode-maps.yandex.ru/1.x/?apikey=' + YG_KEY + '&format=json&geocode=' + p.lon + ',' + p.lat, {signal: AbortSignal.timeout(6000)});
      if(r1.ok){
        var j1 = await r1.json(), fm = j1.response.GeoObjectCollection.featureMember || [];
        for(var k = 0; k < fm.length; k++){
          var go = fm[k].GeoObject, gn = (go.name||'').replace(/^,\s*/,'').trim(), gd = (go.description||'').split(',')[0].trim();
          if(!nm && gn) nm = gn;
          if(!stFound && gd && !/полевской|свердловская/i.test(gd)) stFound = gd;
          if(/[а-яё]{3,}/i.test(gn) && !/полевской|свердловская/i.test(gn)){ nm = gn; break; }
        }
        if(nm && !/[а-яё]{3,}/i.test(nm) && stFound) nm = stFound + ', ' + nm;
        else if(!nm && stFound) nm = stFound;
      }
    }catch(e){}
    if(!nm || !/[а-яё]{3,}/i.test(nm)){
      try{
        var r2 = await fetch('https://nominatim.openstreetmap.org/reverse?format=json&lat=' + p.lat + '&lon=' + p.lon, {signal: AbortSignal.timeout(6000)});
        if(r2.ok){
          var j2 = await r2.json(), ad = j2.address || {};
          var stA = ad.road || ad.suburb || ad.quarter || ad.neighbourhood || ad.village || '';
          var hsA = (ad.house_number || nm || '').replace(/^,\s*/,'').trim();
          if(stA && hsA) nm = stA + ', ' + hsA;
          else if(stA) nm = stA;
        }
      }catch(e){}
    }
    if(nm){
      pts[i].txt = nm; pts[i].lat = p.lat; pts[i].lon = p.lon;
      if(typeof saveIp === 'function') saveIp(p.lat, p.lon);
      setPinIdx(i); renderPts(); draw();
    }
  };
})();
