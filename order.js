var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar='eco',lastKm=0,lastMin=0,lastP=80,waitTmr=null;
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd';
var TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
function renderPts(){
  var box=document.getElementById('ptsBox');if(!box)return;box.innerHTML='';
  pts.forEach((p,i)=>{
    var r=document.createElement('div');r.className='ir';
    var ph=i===0?'🟢 Откуда':(i===pts.length-1?'🔴 Куда':'🟡 Заезд');
    var v=(p&&p.txt?p.txt:'').split('"').join('');
    var dis=actId?'disabled':'';
    r.innerHTML='<input id="in'+i+'" class="inp" placeholder="'+ph+'" value="'+v+'" '+dis+'>'+
      '<button type="button" class="sbtn" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+
      (pts.length>2?'<button type="button" class="sbtn" onclick="delPt('+i+')" '+dis+'>✕</button>':'');
    box.appendChild(r);
  });
}
function addPt(){if(pts.length<5){pts.splice(pts.length-1,0,{lat:null,lon:null,txt:''});renderPts();}}
function delPt(i){if(pts.length>2){pts.splice(i,1);renderPts();calc();}}
function selTar(t){
  tar=t;
  'eco,comf,biz,min'.split(',').forEach(k=>{
    var el=document.getElementById('t_'+k);if(el)el.classList.toggle('act',k===t);
  });
  updPrices();
}
function updPrices(){
  var base={eco:80,comf:90,biz:160,min:105};
  var pk={eco:24,comf:28,biz:45,min:32},pm={eco:4,comf:5,biz:8,min:6};
  var stop=(pts.length-2)*40;
  'eco,comf,biz,min'.split(',').forEach(k=>{
    var v=Math.max(base[k],Math.round(base[k]+lastKm*pk[k]+lastMin*pm[k]+stop));
    var el=document.getElementById('p_'+k);if(el)el.textContent=v+' ₽';
    if(k===tar)lastP=v;
  });
}
async function findAdr(i){
  var inp=document.getElementById('in'+i);if(!inp)return;
  var q=inp.value.trim();if(!q)return;
  if(!/полевск|екатеринбург|свердлов/i.test(q))q='Полевской, '+q;
  if(st)st.textContent='🔍 Ищем адрес...';
  var lat=null,lon=null,nm='';
  try{
    var u1='https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+encodeURIComponent(q);
    var r1=await fetch(u1,{signal:AbortSignal.timeout(1500)});
    if(r1.ok){
      var j1=await r1.json();
      var fm=j1.response.GeoObjectCollection.featureMember;
      if(fm&&fm.length){
        var ps=fm.at(0).GeoObject.Point.pos.split(' ');
        lon=parseFloat(ps.at(0));lat=parseFloat(ps.at(1));nm=fm.at(0).GeoObject.name;
      }
    }
  }catch(e){}
  if(!lat){
    try{
      var u2='https://'+'nominatim.openstreetmap.org/search?format=json&limit=1&q='+encodeURIComponent(q);
      var r2=await fetch(u2,{signal:AbortSignal.timeout(3000)});
      var j2=await r2.json();
      if(j2&&j2.length){lat=parseFloat(j2.at(0).lat);lon=parseFloat(j2.at(0).lon);nm=j2.at(0).display_name.split(',').slice(0,2).join(',');}
    }catch(e){}
  }
  if(lat&&lon){
    pts[i]={lat:lat,lon:lon,txt:nm||inp.value.trim()};
    cLat=lat;cLon=lon;renderPts();draw();calc();
  }else if(st)st.textContent='Адрес не найден, уточните дом';
}
async function revGeo(i){
  var p=pts[i];if(!p||!p.lat)return;
  try{
    var u='https://'+'nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon;
    var r=await fetch(u,{signal:AbortSignal.timeout(2500)});
    var j=await r.json();
    if(j&&j.address){
      var rd=j.address.road||j.address.pedestrian||'';
      var hn=j.address.house_number||'';
      p.txt=(rd+(hn?', '+hn:''))||'Точка на карте';renderPts();
    }
  }catch(e){}
}
async function calc(){
  var ok=pts.filter(p=>p&&p.lat&&p.lon);
  if(ok.length<2){updPrices();return;}
  var locs=ok.map(p=>p.lat+','+p.lon).join(':');
  try{
    var u='https://'+'://tomtom.com;
    var r=await fetch(u,{signal:AbortSignal.timeout(3000)});
    var j=await r.json();
    var sm=j.routes.at(0).summary;
    lastKm=Math.round(sm.lengthInMeters/100)/10;
    lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));
  }catch(e){
    var d=Math.hypot(ok.at(0).lat-ok.at(-1).lat,ok.at(0).lon-ok.at(-1).lon)*111;
    lastKm=Math.max(1,Math.round(d*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));
  }
  updPrices();
  if(st)st.textContent='Маршрут: '+lastKm+' км (~'+lastMin+' мин) · '+lastP+' ₽';
}
function setRideUI(on,d){
  var tr=document.getElementById('tarRow');if(tr)tr.style.display=on?'none':'flex';
  var pr=document.getElementById('phRow');if(pr)pr.style.display=on?'none':'flex';
  var ob=document.getElementById('obtn');if(ob)ob.style.display=on?'none':'block';
  var dc=document.getElementById('drvCard');if(dc)dc.style.display=on?'block':'none';
  var ab=document.querySelector('button[onclick="addPt()"]');if(ab)ab.style.display=on?'none':'inline-block';
  if(on&&d){
    document.getElementById('drvCar').textContent=d.car||d.c||'Назначен автомобиль';
    document.getElementById('drvInfo').textContent=d.dn||d.drv||'Водитель в пути';
    var tl=document.getElementById('drvTel'),dp=d.dp||d.tel||'';
    if(tl){if(dp){tl.href='tel:'+dp;tl.style.display='inline-block';}else tl.style.display='none';}
  }
}
function sendOut(){
  if(!actId)return;
  var b=document.getElementById('outBtn');if(b){b.textContent='✅ Водитель уведомлён';b.disabled=true;}
  if(typeof sendCh==='function')sendCh({act:'out',id:actId});
}
function resetOrderUI(msg){
  actId=null;carPt=null;localStorage.removeItem('ns_ord');
  setRideUI(false,null);renderPts();draw();
  if(st)st.textContent=msg||'Укажите адреса маршрута';
}
async function sendOrder(){
  var ok=pts.filter(p=>p&&p.lat&&p.lon);
  if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}
  var ph=(document.getElementById('phInp').value||localStorage.getItem('ns_ph')||'').trim();
  if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Укажите номер телефона';return;}
  localStorage.setItem('ns_ph',ph);syncAuthPhone();
  actId=String(Date.now()%90000+10000);
  localStorage.setItem('ns_ord',JSON.stringify({id:actId,ts:Date.now(),pts:pts}));
  renderPts();if(st)st.textContent='⏳ Ищем свободную машину...';
  await sendCh({act:'new',id:actId,ph:ph,tar:tar,p:lastP,km:lastKm,min:lastMin,pts:ok});
}
function syncAuthPhone(){
  var sv=localStorage.getItem('ns_ph')||'';
  var pi=document.getElementById('phInp');if(pi&&sv&&!pi.value)pi.value=sv;
  var cb=document.getElementById('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';
}
function openCab(){document.getElementById('cabBg').style.display='flex';var sv=localStorage.getItem('ns_ph')||'';if(sv){document.getElementById('cabPh').value=sv;loadCab();}}
function closeCab(){document.getElementById('cabBg').style.display='none';syncAuthPhone();}
async function loadCab(){
  var ph=document.getElementById('cabPh').value.trim();if(ph.replace(/\D/g,'').length<10)return;
  localStorage.setItem('ns_ph',ph);syncAuthPhone();
  var rid=String(Date.now()%9000+1000),body=document.getElementById('cabBody');
  body.textContent='⏳ Загружаем данные...';
  await sendCh({act:'cab',rid:rid,ph:ph});
}
