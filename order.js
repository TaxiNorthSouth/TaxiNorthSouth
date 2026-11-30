var rideSt='',paxGreeted=false;
var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=80,pinIdx=0,curCabRid='';
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd',TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
function renderPts(){
  var box=document.getElementById('ptsBox');
  if(!box)return;box.innerHTML='';
  pts.forEach((p,i)=>{
    var r=document.createElement('div');
    r.className='ir';
    var ph=i===0?'🟢 Откуда':
      (i===pts.length-1?'🔴 Куда':'🟡 Остановка');
    var v=(p&&p.txt?p.txt:'').split('"').join('');
    var dis=(actId&&i===0)?'disabled':'';
    var cc=(p&&p.ok)?'#dc2626':'#16a34a';
    var noDel=(rideSt==='riding'&&
      i===pts.length-1&&pts.length<=2);
    var delBtn=(i>0&&pts.length>2&&!noDel)?
      '<button type="button" class="sbtn" '+
      'onclick="delPt('+i+')">✕</button>':'';
    r.innerHTML='<input id="in'+i+'" '+
      'oninput="if(pts.at('+i+'))pts.at('+i+').ok=false;" '+
      'onfocus="setPinIdx('+i+')" class="inp" '+
      'placeholder="'+ph+'" value="'+v+'" '+dis+'>'+
      '<button type="button" class="sbtn" '+
      'style="color:'+cc+';font-weight:900;font-size:18px" '+
      'onclick="confirmPt('+i+')" '+dis+'>✓</button>'+delBtn;
    box.appendChild(r);
  });
}
function addPt(){pts.splice(pts.length-1,0,{lat:0,lon:0,txt:'',ok:false});renderPts();setPinIdx(pts.length-2);}
function delPt(i){if(pts.length>2&&i>0){pts.splice(i,1);renderPts();calc();}}
function setT(t){tar=t;'1,2,3,4'.split(',').forEach(function(k){var e=document.getElementById('t'+k);if(e)e.className='tb'+(Number(k)===t?' on':'');});updPrices();}
function updPrices(){
  var p0=pts.at(0)||{},fr=(p0.txt||'').toLowerCase(),pol=fr.includes('полевск')||(p0.lat>1&&p0.lat<56.55);
  var t3=document.getElementById('t3'),t4=document.getElementById('t4');if(t3)t3.style.display=pol?'none':'flex';if(t4)t4.style.display=pol?'flex':'none';
  if((!pol&&tar===4)||(pol&&tar===3)){setT(1);return;}
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;}),ic=0;
  if(pol&&ok.length>=2&&lastKm>4){var hN=ok.some(function(p){return p.lat>=56.475;}),hS=ok.some(function(p){return p.lat<=56.455;}),oP=ok.some(function(p){return p.lat>56.53||p.lat<56.39||p.lon<60.12||p.lon>60.26;});if(oP)ic=Math.max(0,lastKm-4);else if(hN&&hS)ic=4;}
  var cK=Math.max(0,lastKm-ic),st2=(pts.length-2),r5=function(x){return Math.round(x/5)*5;};
  var v1=!pol?Math.max(100,r5(100+Math.max(0,lastKm-1)*13.9+Math.max(0,lastMin-2.5)*3.6+st2*15)):Math.max(80,r5(80+Math.max(0,cK-0.5)*11.5+ic*37+Math.max(0,lastMin-1.5)*5.7+st2*10));
  var v2=!pol?Math.max(115,r5(115+Math.max(0,lastKm-1)*15+Math.max(0,lastMin-2)*3.5+st2*18)):Math.max(90,r5(90+Math.max(0,cK-0.5)*13+ic*43+Math.max(0,lastMin-1.5)*6.4+st2*15));
  var v3=Math.max(160,r5(160+Math.max(0,lastKm-1)*18+Math.max(0,lastMin-2)*8+st2*20)),v4=Math.max(105,r5(105+cK*13+ic*37+lastMin+st2*10)),arr=new Array(v1,v2,v3,v4);
  '1,2,3,4'.split(',').forEach(function(k,i){var v=arr.at(i),e=document.getElementById('p'+k);if(e)e.textContent=v+' ₽';if(Number(k)===tar)lastP=v;});
  if(lastKm>0&&st&&!actId)st.textContent='Маршрут: '+lastKm+' км'+(ic>0?' (межгород '+Math.round(ic*10)/10+' км)':'')+' (~'+lastMin+' мин) · '+lastP+' ₽';
}
async function findAdr(i){
  var el=document.getElementById('in'+i),q=(el?el.value:(pts.at(i)?pts.at(i).txt:'')).trim();if(!q)return;
  var p0=pts.at(0)||{},f0=(p0.txt||'').toLowerCase(),ct=(f0.includes('полевск')||(p0.lat>1&&p0.lat<56.55))?'Полевской':'Екатеринбург';
  var ql=q.toLowerCase(),qq=(ql.includes('полевск')||ql.includes('екатеринбург'))?q:(ct+', '+q);
  try{var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YK+'&format=json&results=1&geocode='+encodeURIComponent(qq)),j=await r.json(),fm=j.response.GeoObjectCollection.featureMember.at(0);if(fm){var ps=fm.GeoObject.Point.pos.split(' ');pts.at(i).lon=parseFloat(ps.at(0));pts.at(i).lat=parseFloat(ps.at(1));pts.at(i).txt=fm.GeoObject.name;pts.at(i).ok=!actId;cLat=pts.at(i).lat;cLon=pts.at(i).lon;if(!actId&&i===0&&pts.length>1)setPinIdx(1);renderPts();draw();await calc();}}catch(e){}
}
async function revGeo(idx){var p=pts.at(idx);if(!p||!p.lat||!p.lon)return;try{var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YK+'&format=json&results=1&geocode='+p.lon+','+p.lat),j=await r.json(),fm=j.response.GeoObjectCollection.featureMember.at(0);if(fm){p.txt=fm.GeoObject.name;p.ok=true;if(!actId&&idx===0&&pts.length>1)setPinIdx(1);renderPts();updPrices();await calc();}}catch(e){}}
async function calc(){var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});if(ok.length<2){lastKm=0;lastMin=0;updPrices();return;}var loc=ok.map(function(p){return p.lat+','+p.lon;}).join(':');try{var r=await fetch('https://'+'://tomtom.com),j=await r.json(),sm=j.routes.at(0).summary;lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));}catch(e){var d=0;for(var k=1;k<ok.length;k++)d+=Math.hypot(ok.at(k).lat-ok.at(k-1).lat,ok.at(k).lon-ok.at(k-1).lon)*111;lastKm=Math.max(1,Math.round(d*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));}updPrices();}
function setPinIdx(i){pinIdx=i;var lb=document.getElementById('cPinLbl');if(!lb)return;var last=pts.length-1;lb.textContent=i===0?'🟢 Подача сюда':(i===last?'🔴 Куда едем':'🟡 Остановка');lb.style.background=i===0?'#ffea00':(i===last?'#fee2e2':'#fef3c7');}
function onPinMove(){if(actId)return;if(pinIdx===0&&pts.at(0)&&pts.at(0).ok&&pts.length>1)setPinIdx(pts.length-1);var p=pts.at(pinIdx);if(!p)return;p.lat=cLat;p.lon=cLon;revGeo(pinIdx);}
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
  var ci=document.getElementById('cabPh');if(ci)ci.value='+7';
  var pi=document.getElementById('phInp');if(pi)pi.value='';
  var pr=document.getElementById('phRow');if(pr)pr.style.display='flex';
  var b=document.getElementById('cabBody');if(b)b.textContent='Введите номер телефона для входа';
  syncAuthPhone();var ci2=document.getElementById('cabPh');if(ci2)ci2.focus();
}

var waitT0=0,waitIv=null;
function startWaitTimer(t0){if(t0)waitT0=Number(t0);if(waitIv)return;if(!waitT0)waitT0=Date.now();var wb=document.getElementById('waitBox');if(wb)wb.style.display='block';waitIv=setInterval(()=>{var wb2=document.getElementById('waitBox');if(!wb2)return;var sec=Math.floor((Date.now()-waitT0)/1000);if(sec<=180){var rem=180-sec,mm=Math.floor(rem/60),ss=String(rem%60).padStart(2,'0');wb2.textContent='⏱ Бесплатное ожидание: '+mm+':'+ss;}else{var ex=sec-180,pay=Math.ceil(ex/60)*5;wb2.textContent='💰 Платное ожидание: +'+pay+' ₽';}},1000);}
function stopWaitTimer(){if(waitIv){clearInterval(waitIv);waitIv=null;}waitT0=0;var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.style.marginBottom='4px';d.innerHTML='<b>'+who+':</b> '+txt.replace(/</g,'&lt;');cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
async function sendChat(){var inp=document.getElementById('chatInp');if(!inp||!actId)return;var txt=inp.value.trim();if(!txt)return;inp.value='';if(!paxGreeted&&!txt.toLowerCase().startsWith('здравствуй')){txt='Здравствуйте, '+txt;paxGreeted=true;}addChatMsg('Вы',txt);await sendCh({act:'chat',oid:Number(actId),txt:txt});}
async function sendReroute(){if(!actId)return;await calc();var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){lastKm=0;lastMin=0;updPrices();return;}await sendCh({act:'reroute',oid:Number(actId),fr_full:ok.map(x=>x.txt).join(' -> '),to:ok.slice(1).map(x=>x.txt).join(' -> '),km:lastKm,min:lastMin,pkm:lastP});if(st)st.textContent='📨 Новый маршрут отправлен водителю ('+lastP+' ₽)';}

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


async function confirmPt(i){
  await findAdr(i);
  if(actId&&i>0&&pts.at(i)&&pts.at(i).lat)await sendReroute();
}
async function findAdr(i){
  var el=document.getElementById('in'+i);
  var q=(el?el.value:(pts.at(i)?pts.at(i).txt:'')).trim();
  if(!q)return;
  var p0=pts.at(0)||{},f0=(p0.txt||'').toLowerCase();
  var city=(f0.includes('полевск')||(p0.lat>1&&p0.lat<56.55))?'Полевской':'Екатеринбург';
  var ql=q.toLowerCase(),qq=(ql.includes('полевск')||ql.includes('екатеринбург'))?q:(city+', '+q);
  try{var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YK+'&format=json&results=1&geocode='+encodeURIComponent(qq)),j=await r.json(),fm=j.response.GeoObjectCollection.featureMember.at(0);if(fm){var ps=fm.GeoObject.Point.pos.split(' ');pts.at(i).lon=parseFloat(ps.at(0));pts.at(i).lat=parseFloat(ps.at(1));pts.at(i).txt=fm.GeoObject.name;pts.at(i).ok=!actId;if(el)el.value=pts.at(i).txt;cLat=pts.at(i).lat;cLon=pts.at(i).lon;if(!actId&&i===0&&pts.length>1)setPinIdx(1);renderPts();draw();await calc();}}catch(e){}
}
