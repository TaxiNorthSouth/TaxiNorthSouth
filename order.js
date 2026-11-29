var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar='eco',lastKm=0,lastMin=0,lastP=80;
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd';
var TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
function renderPts(){
  var box=document.getElementById('ptsBox');if(!box)return;box.innerHTML='';
  pts.forEach((p,i)=>{
    var r=document.createElement('div');r.className='ir';
    var ph=i===0?'🟢 Откуда':(i===pts.length-1?'🔴 Куда':'🟡 Заезд');
    var v=(p&&p.txt?p.txt:'').split('"').join('');var dis=actId?'disabled':'';
    r.innerHTML='<input id="in'+i+'" onfocus="setPinIdx('+i+')" class="inp" placeholder="'+ph+'" value="'+v+'" '+dis+'><button type="button" class="sbtn" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+(pts.length>2?'<button type="button" class="sbtn" onclick="delPt('+i+')" '+dis+'>✕</button>':'');
    box.appendChild(r);
  });
}
function addPt(){if(pts.length<5){pts.splice(pts.length-1,0,{lat:null,lon:null,txt:''});renderPts();}}
function delPt(i){if(pts.length>2){pts.splice(i,1);renderPts();calc();}}
function selTar(t){tar=t;'eco,comf,biz,min'.split(',').forEach(k=>{var el=document.getElementById('t_'+k);if(el)el.classList.toggle('act',k===t);});updPrices();}
function updPrices(){var stop=(pts.length-2)*40,m={eco:80+lastKm*24+lastMin*4,comf:90+lastKm*28+lastMin*5,biz:160+lastKm*45+lastMin*8,min:105+lastKm*32+lastMin*6},mn={eco:80,comf:90,biz:160,min:105};'eco,comf,biz,min'.split(',').forEach(k=>{var v=Math.max(mn[k],Math.round(m[k]+stop));var el=document.getElementById('p_'+k);if(el)el.textContent=v+' ₽';if(k===tar)lastP=v;});}
function updPrices(){var stop=(pts.length-2)*40;'eco,comf,biz,min'.split(',').forEach(k=>{var v=k==='eco'?Math.max(80,Math.round(80+lastKm*24+lastMin*4+stop)):(k==='comf'?Math.max(90,Math.round(90+lastKm*28+lastMin*5+stop)):(k==='biz'?Math.max(160,Math.round(160+lastKm*45+lastMin*8+stop)):Math.max(105,Math.round(105+lastKm*32+lastMin*6+stop))));var el=document.getElementById('p_'+k);if(el)el.textContent=v+' ₽';if(k===tar)lastP=v;});}
async function findAdr(i){var inp=document.getElementById('in'+i);if(!inp)return;var q=inp.value.trim();if(!q)return;if(!/полевск|екатеринбург|свердлов/i.test(q))q='Полевской, '+q;if(st)st.textContent='🔍 Ищем адрес...';var lat=null,lon=null,nm='';try{var r1=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+encodeURIComponent(q),{signal:AbortSignal.timeout(1500)});if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length){var ps=fm.at(0).GeoObject.Point.pos.split(' ');lon=parseFloat(ps.at(0));lat=parseFloat(ps.at(1));nm=fm.at(0).GeoObject.name;}}}catch(e){}if(!lat){try{var r2=await fetch('https://'+'nominatim.openstreetmap.org/search?format=json&limit=1&q='+encodeURIComponent(q),{signal:AbortSignal.timeout(3000)});var j2=await r2.json();if(j2&&j2.length){lat=parseFloat(j2.at(0).lat);lon=parseFloat(j2.at(0).lon);nm=j2.at(0).display_name.split(',').slice(0,2).join(',');}}catch(e){}}if(lat&&lon){pts.splice(i,1,{lat:lat,lon:lon,txt:nm||inp.value.trim()});cLat=lat;cLon=lon;renderPts();draw();calc();}else if(st)st.textContent='Адрес не найден';}
async function calc(){
  var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){updPrices();return;}
  var locs=ok.map(p=>p.lat+','+p.lon).join(':');
  var dom='api'+String.fromCharCode(46)+'tomtom'+String.fromCharCode(46)+'com';
  try{
    var u='https://'+dom+'/routing/1/calculateRoute/'+locs+'/json?key='+TT_KEY;
    var r=await fetch(u,{signal:AbortSignal.timeout(3000)});
    var j=await r.json(),sm=j.routes.at(0).summary;
    lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));
  }catch(e){var dx=Math.hypot(ok.at(0).lat-ok.at(-1).lat,ok.at(0).lon-ok.at(-1).lon)*111;lastKm=Math.max(1,Math.round(dx*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));}
  updPrices();if(st)st.textContent='Маршрут: '+lastKm+' км (~'+lastMin+' мин) · '+lastP+' ₽';
}
function setRideUI(on,d){var tr=document.getElementById('tarRow');if(tr)tr.style.display=on?'none':'flex';var pr=document.getElementById('phRow');if(pr)pr.style.display=on?'none':'flex';var ob=document.getElementById('obtn');if(ob)ob.style.display=on?'none':'block';var dc=document.getElementById('drvCard');if(dc)dc.style.display=on?'block':'none';if(on&&d){document.getElementById('drvCar').textContent=d.car||d.c||'Назначен автомобиль';document.getElementById('drvInfo').textContent=d.dn||d.drv||'Водитель в пути';var tl=document.getElementById('drvTel'),dp=d.dp||d.tel||'';if(tl){if(dp){tl.href='tel:'+dp;tl.style.display='inline-block';}else tl.style.display='none';}}}
function sendOut(){if(!actId)return;var b=document.getElementById('outBtn');if(b){b.textContent='✅ Водитель уведомлён';b.disabled=true;}if(typeof sendCh==='function')sendCh({act:'out',id:actId});}
function resetOrderUI(msg){actId=null;carPt=null;localStorage.removeItem('ns_ord');setRideUI(false,null);renderPts();draw();if(st)st.textContent=msg||'Укажите адреса маршрута';}
async function sendOrder(){var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}var ph=(document.getElementById('phInp').value||localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Укажите номер телефона';return;}localStorage.setItem('ns_ph',ph);syncAuthPhone();actId=String(Date.now()%90000+10000);localStorage.setItem('ns_ord',JSON.stringify({id:actId,ts:Date.now(),pts:pts}));renderPts();if(st)st.textContent='⏳ Ищем свободную машину...';var tn=tar==='comf'?'Комфорт':(tar==='biz'?'Комфорт+':(tar==='min'?'Минивэн':'Эконом'));var tc=tar==='comf'?'comfort':(tar==='biz'?'business':(tar==='min'?'minivan':'econom'));await sendCh({act:'new',oid:Number(actId),ph:ph,fr:ok.at(0).txt,to:ok.slice(1).map(x=>x.txt).join(' -> '),tn:tn,tc:tc,pkm:lastP,km:lastKm,min:lastMin,lat1:ok.at(0).lat,lon1:ok.at(0).lon});}
function syncAuthPhone(){var sv=localStorage.getItem('ns_ph')||'',pi=document.getElementById('phInp');if(pi&&sv&&!pi.value)pi.value=sv;var cb=document.getElementById('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function openCab(){document.getElementById('cabBg').style.display='flex';var sv=localStorage.getItem('ns_ph')||'';if(sv){document.getElementById('cabPh').value=sv;loadCab();}}
function closeCab(){document.getElementById('cabBg').style.display='none';syncAuthPhone();}
async function loadCab(){var ph=document.getElementById('cabPh').value.trim();if(ph.replace(/\D/g,'').length<10)return;localStorage.setItem('ns_ph',ph);syncAuthPhone();var rid=String(Date.now()%9000+1000),body=document.getElementById('cabBody');body.textContent='⏳ Загружаем данные...';await sendCh({act:'cab',rid:rid,ph:ph});}

var pinIdx=0,curCabRid='';
function setPinIdx(i){
  pinIdx=i;var cp=document.getElementById('cPin');if(!cp)return;
  var last=pts.length-1,bg=i===0?'#22c55e':(i===last?'#ef4444':'#f59e0b');
  var lb=i===0?'🟢 Подача сюда':(i===last?'🔴 Куда едем':'🟡 Остановка');
  cp.style.cssText='position:absolute;left:50%;top:50%;transform:translate(-50%,-100%);z-index:15;pointer-events:none;text-align:center';
  cp.innerHTML='<div style="background:#111827;color:#fff;padding:5px 12px;border-radius:16px;border:2px solid '+bg+';font-weight:700;font-size:13px;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.3)">'+lb+'</div><div style="width:3px;height:16px;background:#111827;margin:0 auto"></div>';
}
function onPinMove(){if(actId)return;var p=pts.at(pinIdx);if(!p)return;p.lat=cLat;p.lon=cLon;revGeo(pinIdx);}
async function revGeo(i){
  var p=pts.at(i);if(!p||!p.lat)return;var nm='';
  try{var u1='https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+p.lon+','+p.lat;var r1=await fetch(u1,{signal:AbortSignal.timeout(1500)});if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length)nm=fm.at(0).GeoObject.name;}}catch(e){}
  if(!nm){try{var u2='https://'+'nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon;var r2=await fetch(u2,{signal:AbortSignal.timeout(2500)});var j2=await r2.json();if(j2&&j2.address){var rd=j2.address.road||j2.address.pedestrian||'',hn=j2.address.house_number||'';nm=(rd+(hn?', '+hn:''))||'Точка на карте';}}catch(e){}}
  if(nm){p.txt=nm;renderPts();draw();calc();if(i===0)setPinIdx(1);}
}
function sendOut(){if(!actId)return;var b=document.getElementById('outBtn');if(b){b.textContent='✅ Водитель уведомлён';b.disabled=true;}if(typeof sendCh==='function')sendCh({act:'out',oid:Number(actId)});}
async function loadCab(){var ph=document.getElementById('cabPh').value.trim();if(ph.replace(/\D/g,'').length<10)return;localStorage.setItem('ns_ph',ph);syncAuthPhone();curCabRid=String(Date.now()%9000+1000);document.getElementById('cabBody').textContent='⏳ Загружаем данные...';await sendCh({act:'cab',rid:curCabRid,ph:ph});}
setPinIdx(0);
