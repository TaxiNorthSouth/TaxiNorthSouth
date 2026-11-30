var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=80,pinIdx=0,curCabRid='';
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd',TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
var dragIdx=-1;
var typTmr=null;
var typTmr=null;
function onInp(i,el){
  if(pts.at(i)){pts.at(i).ok=false;pts.at(i).man=true;pts.at(i).txt=el.value;}
  if(i===pts.length-1){var pb=document.getElementById('pl'+i);if(pb)pb.style.display=el.value.trim()?'inline-flex':'none';}
  clearTimeout(typTmr);
  if(el.value.trim().length>=4){typTmr=setTimeout(function(){if(pts.at(i)&&!pts.at(i).ok)findAdr(i,true);},1100);}
}
function onBlurPt(i){clearTimeout(typTmr);if(pts.at(i)&&pts.at(i).txt&&pts.at(i).txt.trim().length>=4&&!pts.at(i).ok)findAdr(i,false);}
function stDrag(e,i){
  if(actId)return;if(e&&e.cancelable)e.preventDefault();dragIdx=i;
  function onMv(ev){if(dragIdx<0)return;if(ev&&ev.cancelable)ev.preventDefault();var cy=(ev.touches&&ev.touches.item(0))?ev.touches.item(0).clientY:ev.clientY,bx=document.getElementById('ptsBox');if(!bx)return;for(var j=0;j<bx.children.length;j++){if(j===dragIdx)continue;var rc=bx.children.item(j).getBoundingClientRect();if(cy>=rc.top&&cy<=rc.bottom){var t=pts.at(dragIdx);pts.splice(dragIdx,1,pts.at(j));pts.splice(j,1,t);dragIdx=j;renderPts();clearTimeout(window.drgTmr);window.drgTmr=setTimeout(function(){var ap=pts.at(pinIdx)||pts.at(0);if(ap&&ap.lat){cLat=ap.lat;cLon=ap.lon;}if(st&&!actId)st.textContent='⏳ Пересчёт...';draw();calc();},250);break;}}}
  async function onUp(){document.removeEventListener('touchmove',onMv);document.removeEventListener('touchend',onUp);document.removeEventListener('touchcancel',onUp);document.removeEventListener('mousemove',onMv);document.removeEventListener('mouseup',onUp);dragIdx=-1;renderPts();var ap=pts.at(pinIdx)||pts.at(0);if(ap&&ap.lat){cLat=ap.lat;cLon=ap.lon;if(typeof map!=='undefined'&&map.setCenter)map.setCenter(new Array(cLat,cLon));}if(st&&!actId)st.textContent='⏳ Пересчёт...';draw();await calc();}
  document.addEventListener('touchmove',onMv,{passive:false});document.addEventListener('touchend',onUp);document.addEventListener('touchcancel',onUp);document.addEventListener('mousemove',onMv);document.addEventListener('mouseup',onUp);
}
function renderPts(){
  var box=document.getElementById('ptsBox');if(!box)return;box.innerHTML='';
  pts.forEach(function(p,i){
    var r=document.createElement('div');r.className='ir';r.style.alignItems='center';
    var ph=i===0?'🟢 Откуда':(i===pts.length-1?'🔴 Куда':'🟡 Остановка '+i);
    var v=(p&&p.txt?p.txt:'').split(String.fromCharCode(34)).join(''),dis=(actId&&i===0)?'disabled':'',cc=(p&&p.ok)?'#dc2626':'#16a34a';
    var stB='width:34px;min-width:34px;padding:0;display:inline-flex;align-items:center;justify-content:center;';
    var plus=(!actId&&i===pts.length-1)?'<button type="button" class="sbtn" style="'+stB+'font-size:20px;font-weight:700;" onclick="addPt()">+</button>':'';
    var noDel=(actId&&i===pts.length-1&&pts.length<=2);
    var del=(i>0&&pts.length>2&&!noDel)?'<button type="button" class="sbtn" style="'+stB+'font-size:15px;" onclick="delPt('+i+')">✕</button>':'';
    var grip=(!actId)?'<span class="sbtn" style="'+stB+'cursor:grab;touch-action:none;user-select:none;font-size:24px;line-height:1;" ontouchstart="stDrag(event,'+i+')" onmousedown="stDrag(event,'+i+')">≡</span>':'';
    r.innerHTML='<input id="in'+i+'" oninput="onInp('+i+',this)" onblur="onBlurPt('+i+')" onblur="onBlurPt('+i+')" onblur="onBlurPt('+i+')" onfocus="setPinIdx('+i+')" class="inp" style="flex:1;min-width:0;" placeholder="'+ph+'" value="'+v+'" '+dis+'>'+plus+'<button type="button" class="sbtn" style="'+stB+'color:'+cc+';font-size:16px;" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+del+grip;
    box.appendChild(r);
  });
}
function addPt(){pts.push({lat:0,lon:0,txt:'',ok:false});renderPts();setPinIdx(pts.length-1);}
function delPt(i){if(pts.length>2&&i>0){pts.splice(i,1);if(pinIdx>=pts.length)setPinIdx(pts.length-1);renderPts();draw();calc();}}
function setT(n){tar=Number(n)||1;'1,2,3,4'.split(',').forEach(k=>{var el=document.getElementById('t'+k);if(el)el.classList.toggle('on',Number(k)===tar);});updPrices();}
function updPrices(){
  var p0=pts.at(0)||{},fr=(p0.txt||'').toLowerCase(),pol=fr.includes('полевск')||(p0.lat>1&&p0.lat<56.55);
  var t3=document.getElementById('t3'),t4=document.getElementById('t4');if(t3)t3.style.display=pol?'none':'flex';if(t4)t4.style.display=pol?'flex':'none';if((!pol&&tar===4)||(pol&&tar===3)){setT(1);return;}
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;}),ic=0;
  if(ok.length>=2&&lastKm>4){var hN=ok.some(function(p){return p.lat>=56.475;}),hS=ok.some(function(p){return p.lat<=56.455;}),oP=ok.some(function(p){return p.lat>56.53||p.lat<56.39||p.lon<60.12||p.lon>60.26;}),oE=ok.some(function(p){return p.lat>56.98||p.lat<56.70||p.lon<60.35||p.lon>60.85;});if(pol){if(oP)ic=Math.max(0,lastKm-4);else if(hN&&hS)ic=4;}else if(oE&&lastKm>12)ic=Math.max(0,lastKm-10);}
  var cK=Math.max(0,lastKm-ic),st2=(pts.length-2),r5=function(x){return Math.round(x/5)*5;};
  var v1=!pol?Math.max(100,r5(100+Math.max(0,cK-1)*13.9+ic*37+Math.max(0,lastMin-2.5)*3.6+st2*15)):Math.max(80,r5(80+Math.max(0,cK-0.5)*11.5+ic*37+Math.max(0,lastMin-1.5)*5.7+st2*10));
  var v2=!pol?Math.max(115,r5(115+Math.max(0,cK-1)*15+ic*43+Math.max(0,lastMin-2)*3.5+st2*18)):Math.max(90,r5(90+Math.max(0,cK-0.5)*13+ic*43+Math.max(0,lastMin-1.5)*6.4+st2*15));
  var v3=Math.max(160,r5(160+Math.max(0,cK-1)*18+ic*50+Math.max(0,lastMin-2)*8+st2*20)),v4=r5(v1*1.2),arr=new Array(v1,v2,v3,v4);
  '1,2,3,4'.split(',').forEach(function(k,i){var v=arr.at(i),el=document.getElementById('p'+k);if(el)el.textContent=v+' ₽';if(Number(k)===tar)lastP=v;});
  var icTag=ic>0?' (межгород '+Math.round(ic*10)/10+' км)':'';if(lastKm>0&&st&&!actId)st.textContent='Маршрут: '+lastKm+' км'+icTag+' (~'+lastMin+' мин) · '+lastP+' ₽';
  var pl=document.getElementById('cPinLbl');if(pl&&!actId&&pinIdx>0&&lastKm>0)pl.textContent=(pinIdx===pts.length-1?'🔴 Куда едем':'🟡 Остановка')+' · '+lastP+' ₽';
}

async function findAdr(i,keepTxt){
  var el=document.getElementById('in'+i),q=(el?el.value:(pts.at(i)?pts.at(i).txt:'')).trim();if(!q)return;
  if(st&&!actId)st.textContent='🔎 Ищем: '+q;
  var p0=pts.at(0)||{},f0=(p0.txt||'').toLowerCase(),pol=f0.includes('полевск')||(p0.lat>1&&p0.lat<56.55),ct=pol?'Полевской':'Екатеринбург',alt=pol?'Екатеринбург':'Полевской',ql=q.toLowerCase(),hasC=ql.includes('полевск')||ql.includes('екатеринбург');
  async function gq(s){try{var r=await fetch('https://'+'nominatim.openstreetmap.org/search?format=json&addressdetails=1&limit=1&q='+encodeURIComponent(s)),j=await r.json();return j.at(0)||null;}catch(e){return null;}}
  var it=await gq(hasC?q:(ct+', '+q));if(!hasC&&(!it||!it.address||!it.address.road))it=await gq(alt+', '+q);if(it){var ad=it.address||{},nm=(ad.road||it.name||q)+(ad.house_number?', '+ad.house_number:'');pts.at(i).lon=parseFloat(it.lon);pts.at(i).lat=parseFloat(it.lat);if(!keepTxt||document.activeElement!==document.getElementById('in'+i))if(!keepTxt||document.activeElement!==document.getElementById('in'+i))if(!keepTxt||document.activeElement!==document.getElementById('in'+i))pts.at(i).txt=nm;pts.at(i).ok=!actId;pts.at(i).man=true;cLat=pts.at(i).lat;cLon=pts.at(i).lon;if(!actId)setPinIdx(i===0&&pts.length>1?1:i);renderPts();if(typeof map!=='undefined'&&map.setCenter)map.setCenter(new Array(cLat,cLon),16);draw();await calc();}else if(st)st.textContent='Адрес не найден';
}



async function revGeo(i){if(pts.at(i)&&pts.at(i).man)return;var p=pts.at(i);if(!p||!p.lat)return;var nm='';try{var r1=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+p.lon+','+p.lat,{signal:AbortSignal.timeout(1500)});if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length)nm=fm.at(0).GeoObject.name;}}catch(e){}if(!nm){try{var r2=await fetch('https://'+'nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon,{signal:AbortSignal.timeout(2500)});var j2=await r2.json();if(j2&&j2.address){var rd=j2.address.road||'',hn=j2.address.house_number||'';nm=(rd+(hn?', '+hn:''))||'Точка на карте';}}catch(e){}}if(nm){p.txt=nm;renderPts();draw();calc();if(i===0)setPinIdx(1);}}
async function calc(){var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){updPrices();return;}var locs=ok.map(p=>p.lat+','+p.lon).join(':');var dom='api'+String.fromCharCode(46)+'tomtom'+String.fromCharCode(46)+'com';try{var r=await fetch('https://'+dom+'/routing/1/calculateRoute/'+locs+'/json?key='+TT_KEY,{signal:AbortSignal.timeout(3000)});var j=await r.json(),sm=j.routes.at(0).summary;lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));}catch(e){var dx=Math.hypot(ok.at(0).lat-ok.at(-1).lat,ok.at(0).lon-ok.at(-1).lon)*111;lastKm=Math.max(1,Math.round(dx*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));}updPrices();}
function setPinIdx(i){pinIdx=i;var lb=document.getElementById('cPinLbl');if(!lb)return;var last=pts.length-1;lb.textContent=i===0?'🟢 Подача сюда':((i===last?'🔴 Куда едем':'🟡 Остановка')+(lastKm>0&&!actId?' · '+lastP+' ₽':''));lb.style.background=i===0?'#ffea00':(i===last?'#fee2e2':'#fef3c7');}
function onPinMove(){if(actId)return;if(pinIdx===0&&pts.at(0)&&pts.at(0).ok&&pts.length>1)setPinIdx(pts.length-1);var p=pts.at(pinIdx);if(!p)return;p.lat=cLat;p.lon=cLon;revGeo(pinIdx);}
function setSearchUI(on){var tr=document.getElementById('tarRow'),pr=document.getElementById('phRow'),ob=document.getElementById('obtn'),cb=document.getElementById('cancBtn');if(tr)tr.style.display=on?'none':'flex';if(pr&&!localStorage.getItem('ns_ph'))pr.style.display=on?'none':'flex';if(ob)ob.style.display=on?'none':'block';if(cb)cb.style.display=on?'block':'none';}
function cancelOrder(){if(actId&&typeof sendCh==='function')sendCh({act:'canc',oid:Number(actId)});resetOrderUI('Заказ отменён');}
function setRideUI(on,d){var cb=document.getElementById('cancBtn');if(cb)cb.style.display='none';var tr=document.getElementById('tarRow');if(tr)tr.style.display=on?'none':'flex';var pr=document.getElementById('phRow');if(pr)pr.style.display=on?'none':'flex';var ob=document.getElementById('obtn');if(ob)ob.style.display=on?'none':'block';var dc=document.getElementById('drvCard');if(dc)dc.style.display=on?'block':'none';if(on&&d){document.getElementById('drvCar').textContent=d.car||d.c||'Назначен автомобиль';document.getElementById('drvInfo').textContent=d.dn||d.drv||'Водитель в пути';var tl=document.getElementById('drvTel'),dp=d.dp||d.tel||'';if(tl){if(dp){tl.href='tel:'+dp;tl.style.display='inline-block';}else tl.style.display='none';}}}
function sendOut(){if(!actId)return;var b=document.getElementById('outBtn');if(b){b.textContent='✅ Водитель уведомлён';b.disabled=true;}if(typeof sendCh==='function')sendCh({act:'out',oid:Number(actId)});}
function resetOrderUI(msg){actId=null;carPt=null;localStorage.removeItem('ns_ord');stopWaitTimer();setSearchUI(false);setRideUI(false,null);var cb=document.getElementById('chatBox');if(cb){cb.innerHTML='';cb.style.display='none';}renderPts();draw();if(st)st.textContent=msg||'Укажите адреса маршрута';}
async function sendOrder(){
  if(actIds.length>=2){alert('⚠️ Одновременно может быть только 2 активных заказа');if(st)st.textContent='⚠️ Одновременно может быть только 2 активных заказа';return;}
  for(var idx=0;idx<pts.length;idx++){var inp=document.getElementById('in'+idx),val=(inp?inp.value:(pts.at(idx)?pts.at(idx).txt:'')).trim();if(val&&(!pts.at(idx).ok||!pts.at(idx).lat||pts.at(idx).txt!==val)){if(pts.at(idx))pts.at(idx).txt=val;await findAdr(idx);}}var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}var ph=(localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}localStorage.setItem('ns_ph',ph);syncAuthPhone();actId=String(Date.now()%90000+10000);localStorage.setItem('ns_ord',JSON.stringify({id:actId,ts:Date.now(),pts:pts}));renderPts();setSearchUI(true);if(st)st.textContent='⏳ Ищем свободную машину...';var tn=tar===2?'Комфорт':(tar===3?'Комфорт+':(tar===4?'Доставка':'Эконом'));var tc=tar===2?'comfort':(tar===3?'business':(tar===4?'courier':'econom'));await sendCh({act:'new',oid:Number(actId),ph:ph,fr:ok.at(0).txt,to:ok.slice(1).map(x=>x.txt).join(' -> '),tn:tn,tc:tc,pkm:lastP,km:lastKm,min:lastMin,lat1:ok.at(0).lat,lon1:ok.at(0).lon});}
function syncAuthPhone(){var sv=localStorage.getItem('ns_ph')||'',pi=document.getElementById('phInp'),pr=document.getElementById('phRow');if(pi&&sv)pi.value=sv;if(pr&&!actId)pr.style.display=sv?'none':'flex';var cb=document.getElementById('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function openCab(){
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
  syncAuthPhone();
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
  syncAuthPhone();
}

var waitT0=0,waitIv=null;
function startWaitTimer(){if(waitIv)return;waitT0=Date.now();var wb=document.getElementById('waitBox');if(wb)wb.style.display='block';waitIv=setInterval(()=>{var wb2=document.getElementById('waitBox');if(!wb2)return;var sec=Math.floor((Date.now()-waitT0)/1000);if(sec<=180){var rem=180-sec,mm=Math.floor(rem/60),ss=String(rem%60).padStart(2,'0');wb2.textContent='⏱ Бесплатное ожидание: '+mm+':'+ss;}else{var ex=sec-180,pay=Math.ceil(ex/60)*5;wb2.textContent='💰 Платное ожидание: +'+pay+' ₽';}},1000);}
function stopWaitTimer(){if(waitIv){clearInterval(waitIv);waitIv=null;}waitT0=0;var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.style.marginBottom='4px';d.innerHTML='<b>'+who+':</b> '+txt.replace(/</g,'&lt;');cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
async function sendChat(){var inp=document.getElementById('chatInp');if(!inp||!actId)return;var txt=inp.value.trim();if(!txt)return;inp.value='';addChatMsg('Вы',txt);await sendCh({act:'chat',oid:Number(actId),txt:txt});}
async function sendReroute(){if(!actId)return;await calc();var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2)return;await sendCh({act:'reroute',oid:Number(actId),to:ok.slice(1).map(x=>x.txt).join(' -> '),km:lastKm,min:lastMin,pkm:lastP});if(st)st.textContent='📨 Новый маршрут отправлен водителю ('+lastP+' ₽)';}

if(window.visualViewport){window.visualViewport.addEventListener('resize',function(){var bx=document.getElementById('ptsBox'),cd=bx?bx.parentElement:null;if(!cd)return;var kb=Math.max(0,window.innerHeight-window.visualViewport.height);cd.style.paddingBottom=(kb>80?(kb+16):16)+'px';if(kb>80&&document.activeElement&&document.activeElement.scrollIntoView)document.activeElement.scrollIntoView({block:'center'});});}var actIds=JSON.parse(localStorage.getItem('ns_ords')||'[]');if(!actIds.length&&actId){actIds=new Array(String(actId));localStorage.setItem('ns_ords',JSON.stringify(actIds));}
function saveOrds(){localStorage.setItem('ns_ords',JSON.stringify(actIds));if(actId)if(!actIds.includes(String(actId)))actIds.push(String(actId));saveOrds();else localStorage.removeItem('ns_ord');renderOrdsBar();}
function renderOrdsBar(){var bar=document.getElementById('ordsBar');if(!bar)return;if(!actIds.length){bar.style.display='none';bar.innerHTML='';return;}bar.style.display='flex';var h='',q=String.fromCharCode(39);actIds.forEach(function(id,idx){var on=(String(id)===String(actId)),bg=on?'#facc15':'#f3f4f6',bd=on?'#ca8a04':'#d1d5db';h+='<button type="button" onclick="selOrd('+q+id+q+')" style="padding:6px 10px;border-radius:10px;border:1px solid '+bd+';background:'+bg+';font-weight:700;font-size:13px;">🚕 Заказ #'+(idx+1)+'</button>';});h+='<button type="button" onclick="new2ndOrd()" style="padding:6px 10px;border-radius:10px;border:1px solid #d1d5db;background:#fff;font-weight:700;font-size:13px;">+ Ещё машину</button>';bar.innerHTML=h;}
function selOrd(id){actId=String(id);carPt=null;saveOrds();syncChannel();}
function new2ndOrd(){if(actIds.length>=2){alert('⚠️ Одновременно может быть только 2 активных заказа');if(st)st.textContent='⚠️ Одновременно может быть только 2 активных заказа';return;}actId=null;carPt=null;stopWaitTimer();setSearchUI(false);setRideUI(false,null);var cb=document.getElementById('chatBox');if(cb){cb.innerHTML='';cb.style.display='none';}pts=[{lat:0,lon:0,txt:'',ok:false},{lat:0,lon:0,txt:'',ok:false}];lastKm=0;lastMin=0;setPinIdx(0);updPrices();renderPts();draw();renderOrdsBar();if(st)st.textContent='Новый заказ (2-я машина): укажите адреса';}
function resetOrder(msg,doneId){var rm=String(doneId||actId||'');actIds=actIds.filter(function(x){return String(x)!==rm;});if(actIds.length>0){actId=String(actIds.at(0));saveOrds();syncChannel();if(st&&msg)st.textContent=msg;return;}actId=null;carPt=null;saveOrds();stopWaitTimer();setSearchUI(false);setRideUI(false,null);var cb=document.getElementById('chatBox');if(cb){cb.innerHTML='';cb.style.display='none';}pts=[{lat:0,lon:0,txt:'',ok:false},{lat:0,lon:0,txt:'',ok:false}];lastKm=0;lastMin=0;setPinIdx(0);updPrices();renderPts();draw();if(st)st.textContent=msg||'Укажите адреса маршрута';}
var resetOrderUI=resetOrder;
async function sendOrder(){
  for(var idx=0;idx<pts.length;idx++){var inp=document.getElementById('in'+idx),val=(inp?inp.value:(pts.at(idx)?pts.at(idx).txt:'')).trim();if(val&&(!pts.at(idx).ok||!pts.at(idx).lat||pts.at(idx).txt!==val)){if(pts.at(idx))pts.at(idx).txt=val;await findAdr(idx);}}var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}var ph=(localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}localStorage.setItem('ns_ph',ph);syncAuthPhone();actId=String(Date.now()%90000+10000);localStorage.setItem('ns_ord',JSON.stringify({id:actId,ts:Date.now(),pts:pts}));renderPts();setSearchUI(true);if(st)st.textContent='⏳ Ищем свободную машину...';var tn=tar===2?'Комфорт':(tar===3?'Комфорт+':(tar===4?'Доставка':'Эконом'));var tc=tar===2?'comfort':(tar===3?'business':(tar===4?'courier':'econom'));await sendCh({act:'new',oid:Number(actId),ph:ph,fr:ok.at(0).txt,to:ok.slice(1).map(x=>x.txt).join(' -> '),tn:tn,tc:tc,pkm:lastP,km:lastKm,min:lastMin,lat1:ok.at(0).lat,lon1:ok.at(0).lon});}
function syncAuthPhone(){var sv=localStorage.getItem('ns_ph')||'',pi=document.getElementById('phInp'),pr=document.getElementById('phRow');if(pi&&sv)pi.value=sv;if(pr&&!actId)pr.style.display=sv?'none':'flex';var cb=document.getElementById('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function openCab(){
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
  syncAuthPhone();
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
  syncAuthPhone();
}

var waitT0=0,waitIv=null;
function startWaitTimer(){if(waitIv)return;waitT0=Date.now();var wb=document.getElementById('waitBox');if(wb)wb.style.display='block';waitIv=setInterval(()=>{var wb2=document.getElementById('waitBox');if(!wb2)return;var sec=Math.floor((Date.now()-waitT0)/1000);if(sec<=180){var rem=180-sec,mm=Math.floor(rem/60),ss=String(rem%60).padStart(2,'0');wb2.textContent='⏱ Бесплатное ожидание: '+mm+':'+ss;}else{var ex=sec-180,pay=Math.ceil(ex/60)*5;wb2.textContent='💰 Платное ожидание: +'+pay+' ₽';}},1000);}
function stopWaitTimer(){if(waitIv){clearInterval(waitIv);waitIv=null;}waitT0=0;var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.style.marginBottom='4px';d.innerHTML='<b>'+who+':</b> '+txt.replace(/</g,'&lt;');cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
async function sendChat(){var inp=document.getElementById('chatInp');if(!inp||!actId)return;var txt=inp.value.trim();if(!txt)return;inp.value='';addChatMsg('Вы',txt);await sendCh({act:'chat',oid:Number(actId),txt:txt});}
async function sendReroute(){if(!actId)return;await calc();var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2)return;await sendCh({act:'reroute',oid:Number(actId),to:ok.slice(1).map(x=>x.txt).join(' -> '),km:lastKm,min:lastMin,pkm:lastP});if(st)st.textContent='📨 Новый маршрут отправлен водителю ('+lastP+' ₽)';}

if(window.visualViewport){window.visualViewport.addEventListener('resize',function(){var bx=document.getElementById('ptsBox'),cd=bx?bx.parentElement:null;if(!cd)return;var kb=Math.max(0,window.innerHeight-window.visualViewport.height);cd.style.paddingBottom=(kb>80?(kb+16):16)+'px';if(kb>80&&document.activeElement&&document.activeElement.scrollIntoView)document.activeElement.scrollIntoView({block:'center'});});}
