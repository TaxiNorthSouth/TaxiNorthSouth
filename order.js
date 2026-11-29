var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=80,pinIdx=0,curCabRid='';
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd',TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
function renderPts(){var box=document.getElementById('ptsBox');if(!box)return;box.innerHTML='';pts.forEach((p,i)=>{var r=document.createElement('div');r.className='ir';var ph=i===0?'🟢 Откуда':(i===pts.length-1?'🔴 Куда':'🟡 Остановка');var v=(p&&p.txt?p.txt:'').split('"').join('');var dis=(actId&&i===0)?'disabled':'';var delBtn=(i>0&&pts.length>2)?'<button type="button" class="sbtn" onclick="delPt('+i+')">✕</button>':'';r.innerHTML='<input id="in'+i+'" onfocus="setPinIdx('+i+')" class="inp" placeholder="'+ph+'" value="'+v+'" '+dis+'><button type="button" class="sbtn" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+delBtn;box.appendChild(r);});if(actId){var rb=document.createElement('button');rb.type='button';rb.className='go';rb.style.cssText='background:#e0f2fe;color:#0369a1;font-size:13px;padding:9px;margin-bottom:7px';rb.textContent='📨 Отправить изменение маршрута водителю';rb.onclick=sendReroute;box.appendChild(rb);}}
function addPt(){if(pts.length<5){pts.splice(pts.length-1,0,{lat:null,lon:null,txt:''});renderPts();}}
function delPt(i){if(pts.length>2){pts.splice(i,1);renderPts();calc();}}
function setT(n){tar=Number(n)||1;'1,2,3,4'.split(',').forEach(k=>{var el=document.getElementById('t'+k);if(el)el.classList.toggle('on',Number(k)===tar);});updPrices();}
function updPrices(){
  var p0=pts.at(0)||{},fr=(p0.txt||'').toLowerCase();
  var pol=fr.includes('полевск')||(p0.lat&&p0.lat<56.55);
  var t3=document.getElementById('t3'),t4=document.getElementById('t4');
  if(t3)t3.style.display=pol?'none':'flex';
  if(t4)t4.style.display=pol?'flex':'none';
  if((!pol&&tar===4)||(pol&&tar===3)){setT(1);return;}
  var ok=pts.filter(p=>p&&p.lat&&p.lon),icKm=0;
  if(pol&&ok.length>=2&&lastKm>4){
    var hasN=ok.some(p=>p.lat>=56.475),hasS=ok.some(p=>p.lat<=56.455);
    var outP=ok.some(p=>p.lat>56.53||p.lat<56.39||p.lon<60.12||p.lon>60.26);
    if(outP)icKm=Math.max(0,lastKm-4);
    else if(hasN&&hasS)icKm=4;
  }
  var cKm=Math.max(0,lastKm-icKm),stp=(pts.length-2),r5=x=>Math.round(x/5)*5;
  var v1=!pol?Math.max(100,r5(100+Math.max(0,lastKm-1)*13.9+Math.max(0,lastMin-2.5)*3.6+stp*15)):Math.max(80,r5(80+Math.max(0,cKm-0.5)*11.5+icKm*37+Math.max(0,lastMin-1.5)*5.7+stp*10));
  var v2=!pol?Math.max(115,r5(115+Math.max(0,lastKm-1)*15+Math.max(0,lastMin-2)*3.5+stp*18)):Math.max(90,r5(90+Math.max(0,cKm-0.5)*13+icKm*43+Math.max(0,lastMin-1.5)*6.4+stp*15));
  var v3=Math.max(160,r5(160+Math.max(0,lastKm-1)*18+Math.max(0,lastMin-2)*8+stp*20));
  var v4=Math.max(105,r5(105+cKm*13+icKm*37+lastMin+stp*10));
  var arr=new Array(v1,v2,v3,v4);
  '1,2,3,4'.split(',').forEach((k,idx)=>{var v=arr.at(idx),el=document.getElementById('p'+k);if(el)el.textContent=v+' ₽';if(Number(k)===tar)lastP=v;});
  var icTag=icKm>0?' (межгород '+Math.round(icKm*10)/10+' км)':'';
  if(lastKm>0&&st&&!actId)st.textContent='Маршрут: '+lastKm+' км'+icTag+' (~'+lastMin+' мин) · '+lastP+' ₽';
  var pl=document.getElementById('cPinLbl');if(pl&&!actId&&pinIdx>0&&lastKm>0)pl.textContent=(pinIdx===pts.length-1?'🔴 Куда едем':'🟡 Остановка')+' · '+lastP+' ₽';
}
async function findAdr(i){var inp=document.getElementById('in'+i);if(!inp)return;var q=inp.value.trim();if(!q)return;if(!/полевск|екатеринбург|свердлов/i.test(q))q=(cLat<56.55?'Полевской, ':'Екатеринбург, ')+q;if(st)st.textContent='🔍 Ищем адрес...';var lat=null,lon=null,nm='';try{var r1=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+encodeURIComponent(q),{signal:AbortSignal.timeout(1500)});if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length){var ps=fm.at(0).GeoObject.Point.pos.split(' ');lon=parseFloat(ps.at(0));lat=parseFloat(ps.at(1));nm=fm.at(0).GeoObject.name;}}}catch(e){}if(!lat){try{var r2=await fetch('https://'+'nominatim.openstreetmap.org/search?format=json&limit=1&q='+encodeURIComponent(q),{signal:AbortSignal.timeout(3000)});var j2=await r2.json();if(j2&&j2.length){lat=parseFloat(j2.at(0).lat);lon=parseFloat(j2.at(0).lon);nm=j2.at(0).display_name.split(',').slice(0,2).join(',');}}catch(e){}}if(lat&&lon){pts.splice(i,1,{lat:lat,lon:lon,txt:nm||inp.value.trim()});cLat=lat;cLon=lon;renderPts();draw();calc();if(i===0)setPinIdx(1);}else if(st)st.textContent='Адрес не найден';}
async function revGeo(i){var p=pts.at(i);if(!p||!p.lat)return;var nm='';try{var r1=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+p.lon+','+p.lat,{signal:AbortSignal.timeout(1500)});if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length)nm=fm.at(0).GeoObject.name;}}catch(e){}if(!nm){try{var r2=await fetch('https://'+'nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon,{signal:AbortSignal.timeout(2500)});var j2=await r2.json();if(j2&&j2.address){var rd=j2.address.road||'',hn=j2.address.house_number||'';nm=(rd+(hn?', '+hn:''))||'Точка на карте';}}catch(e){}}if(nm){p.txt=nm;renderPts();draw();calc();if(i===0)setPinIdx(1);}}
async function calc(){var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){updPrices();return;}var locs=ok.map(p=>p.lat+','+p.lon).join(':');var dom='api'+String.fromCharCode(46)+'tomtom'+String.fromCharCode(46)+'com';try{var r=await fetch('https://'+dom+'/routing/1/calculateRoute/'+locs+'/json?key='+TT_KEY,{signal:AbortSignal.timeout(3000)});var j=await r.json(),sm=j.routes.at(0).summary;lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));}catch(e){var dx=Math.hypot(ok.at(0).lat-ok.at(-1).lat,ok.at(0).lon-ok.at(-1).lon)*111;lastKm=Math.max(1,Math.round(dx*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));}updPrices();}
function setPinIdx(i){pinIdx=i;var lb=document.getElementById('cPinLbl');if(!lb)return;var last=pts.length-1;lb.textContent=i===0?'🟢 Подача сюда':(i===last?'🔴 Куда едем':'🟡 Остановка');lb.style.background=i===0?'#ffea00':(i===last?'#fee2e2':'#fef3c7');}
function onPinMove(){if(actId)return;var p=pts.at(pinIdx);if(!p)return;p.lat=cLat;p.lon=cLon;revGeo(pinIdx);}
function setSearchUI(on){var tr=document.getElementById('tarRow'),pr=document.getElementById('phRow'),ob=document.getElementById('obtn'),cb=document.getElementById('cancBtn');if(tr)tr.style.display=on?'none':'flex';if(pr&&!localStorage.getItem('ns_ph'))pr.style.display=on?'none':'flex';if(ob)ob.style.display=on?'none':'block';if(cb)cb.style.display=on?'block':'none';}
function cancelOrder(){if(actId&&typeof sendCh==='function')sendCh({act:'canc',oid:Number(actId)});resetOrderUI('Заказ отменён');}
function setRideUI(on,d){var cb=document.getElementById('cancBtn');if(cb)cb.style.display='none';var tr=document.getElementById('tarRow');if(tr)tr.style.display=on?'none':'flex';var pr=document.getElementById('phRow');if(pr)pr.style.display=on?'none':'flex';var ob=document.getElementById('obtn');if(ob)ob.style.display=on?'none':'block';var dc=document.getElementById('drvCard');if(dc)dc.style.display=on?'block':'none';if(on&&d){document.getElementById('drvCar').textContent=d.car||d.c||'Назначен автомобиль';document.getElementById('drvInfo').textContent=d.dn||d.drv||'Водитель в пути';var tl=document.getElementById('drvTel'),dp=d.dp||d.tel||'';if(tl){if(dp){tl.href='tel:'+dp;tl.style.display='inline-block';}else tl.style.display='none';}}}
function sendOut(){if(!actId)return;var b=document.getElementById('outBtn');if(b){b.textContent='✅ Водитель уведомлён';b.disabled=true;}if(typeof sendCh==='function')sendCh({act:'out',oid:Number(actId)});}
function resetOrderUI(msg){actId=null;carPt=null;localStorage.removeItem('ns_ord');stopWaitTimer();setSearchUI(false);setRideUI(false,null);var cb=document.getElementById('chatBox');if(cb){cb.innerHTML='';cb.style.display='none';}renderPts();draw();if(st)st.textContent=msg||'Укажите адреса маршрута';}
async function sendOrder(){try{if('Notification' in window&&Notification.permission==='default')Notification.requestPermission();}catch(e){}var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}var ph=(localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}localStorage.setItem('ns_ph',ph);syncAuthPhone();actId=String(Date.now()%90000+10000);localStorage.setItem('ns_ord',JSON.stringify({id:actId,ts:Date.now(),pts:pts}));renderPts();setSearchUI(true);if(st)st.textContent='⏳ Ищем свободную машину...';var tn=tar===2?'Комфорт':(tar===3?'Комфорт+':(tar===4?'Доставка':'Эконом'));var tc=tar===2?'comfort':(tar===3?'business':(tar===4?'courier':'econom'));await sendCh({act:'new',oid:Number(actId),ph:ph,fr:ok.at(0).txt,to:ok.slice(1).map(x=>x.txt).join(' -> '),tn:tn,tc:tc,pkm:lastP,km:lastKm,min:lastMin,lat1:ok.at(0).lat,lon1:ok.at(0).lon});}
function updCabBtns(){var sv=localStorage.getItem('ns_ph')||'';var lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');if(lr)lr.style.display=sv?'none':'flex';if(lo)lo.style.display=sv?'block':'none';}
function syncAuthPhone(){updCabBtns();var sv=localStorage.getItem('ns_ph')||'',pi=document.getElementById('phInp'),pr=document.getElementById('phRow');if(pi&&sv)pi.value=sv;if(pr&&!actId)pr.style.display=sv?'none':'flex';var cb=document.getElementById('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function openCab(){updCabBtns();
  var bg=document.getElementById('cabBg');
  var pn=document.getElementById('cabPane');
  if(bg)bg.style.display='block';
  if(pn)setTimeout(()=>{pn.style.transform='translateX(0)';},10);
  var sv=localStorage.getItem('ns_ph')||'';
  if(sv){document.getElementById('cabPh').value=sv;loadCab();}
}
function closeCab(){
  var bg=document.getElementById('cabBg');
  var pn=document.getElementById('cabPane');
  if(pn)pn.style.transform='translateX(-105%)';
  setTimeout(()=>{if(bg)bg.style.display='none';},220);
  syncAuthPhone();var ci2=document.getElementById('cabPh');if(ci2)ci2.focus();
}
async function loadCab(){
  var ph=document.getElementById('cabPh').value.trim();
  var d10=ph.replace(/\D/g,'').slice(-10);
  if(d10.length<10)return;
  localStorage.setItem('ns_ph',ph);syncAuthPhone();
  var body=document.getElementById('cabBody');
  body.textContent='⏳ Загружаем данные...';
  try{
    var r=await fetch('./cabs.json?t='+Date.now());
    if(r.ok){var all=await r.json(),hit=Reflect.get(all,d10);if(hit){renderCab(hit);return;}}
  }catch(e){}
  curCabRid=String(Date.now()%9000+1000);
  await sendCh({act:'cab',rid:curCabRid,ph:ph});
  setTimeout(()=>{if(curCabRid){body.textContent='Поездок по номеру не найдено';curCabRid='';}},6000);
}
function logoutCab(){
  localStorage.removeItem('ns_ph');curCabRid='';
  var ci=document.getElementById('cabPh');if(ci)ci.value='';
  var pi=document.getElementById('phInp');if(pi)pi.value='';
  var pr=document.getElementById('phRow');if(pr)pr.style.display='flex';
  var b=document.getElementById('cabBody');if(b)b.textContent='Введите номер телефона для входа';
  syncAuthPhone();var ci2=document.getElementById('cabPh');if(ci2)ci2.focus();
}

var waitT0=0,waitIv=null;
function startWaitTimer(){if(waitIv)return;waitT0=Date.now();var wb=document.getElementById('waitBox');if(wb)wb.style.display='block';waitIv=setInterval(()=>{var wb2=document.getElementById('waitBox');if(!wb2)return;var sec=Math.floor((Date.now()-waitT0)/1000);if(sec<=180){var rem=180-sec,mm=Math.floor(rem/60),ss=String(rem%60).padStart(2,'0');wb2.textContent='⏱ Бесплатное ожидание: '+mm+':'+ss;}else{var ex=sec-180,pay=Math.ceil(ex/60)*5;wb2.textContent='💰 Платное ожидание: +'+pay+' ₽';}},1000);}
function stopWaitTimer(){if(waitIv){clearInterval(waitIv);waitIv=null;}waitT0=0;var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.style.marginBottom='4px';d.innerHTML='<b>'+who+':</b> '+txt.replace(/</g,'&lt;');cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
async function sendChat(){var inp=document.getElementById('chatInp');if(!inp||!actId)return;var txt=inp.value.trim();if(!txt)return;inp.value='';addChatMsg('Вы',txt);await sendCh({act:'chat',oid:Number(actId),txt:txt});}
async function sendReroute(){if(!actId)return;await calc();var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2)return;await sendCh({act:'reroute',oid:Number(actId),to:ok.slice(1).map(x=>x.txt).join(' -> '),km:lastKm,min:lastMin,pkm:lastP});if(st)st.textContent='📨 Новый маршрут отправлен водителю ('+lastP+' ₽)';}

var lastNotifTxt='';
function notifyPax(txt){
  if(!txt||txt===lastNotifTxt)return;lastNotifTxt=txt;
  try{var ctx=new(window.AudioContext||window.webkitAudioContext)(),osc=ctx.createOscillator(),g=ctx.createGain();osc.frequency.value=880;g.gain.value=0.08;osc.connect(g);g.connect(ctx.destination);osc.start();setTimeout(()=>{osc.stop();ctx.close();},180);}catch(e){}
  try{if('Notification' in window&&Notification.permission==='granted')new Notification('Такси Север-Юг',{body:txt});}catch(e){}
}
function repeatTrip(fr,to){
  if(actId){if(st)st.textContent='Сначала завершите поездку';return;}
  closeCab();
  pts=new Array({lat:0,lon:0,txt:fr},{lat:0,lon:0,txt:to});
  renderPts();findAdr(0);setTimeout(()=>findAdr(1),450);
}
(function restoreActive(){
  try{var raw=localStorage.getItem('ns_ord');if(!raw)return;var sv=JSON.parse(raw);
    if(sv&&sv.id&&Date.now()-(sv.ts||0)<7200000){
      actId=String(sv.id);if(Array.isArray(sv.pts)&&sv.pts.length>=2)pts=sv.pts;
      renderPts();setSearchUI(true);if(st)st.textContent='⏳ Заказ #'+actId;
    }else{localStorage.removeItem('ns_ord');}
  }catch(e){}
})();
