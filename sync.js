var SYNC_CH='1005356553200';
async function sendCh(p){
  try{var u='https://'+'ntfy.sh/taxi_ns_in_820252';
    await fetch(u,{method:'POST',body:JSON.stringify(p)});}catch(e){}
}
function renderCab(cur){
  var d=document.getElementById('cabData');if(!d)return;
  var inp=document.getElementById('cabPh');
  var ph=((inp?inp.value:'')||localStorage.getItem('ns_ph')||'').replace(/\D/g,'').slice(-10);
  if(ph.length<10)return;
  var raw=(cur&&cur.pax_hist)?Reflect.get(cur.pax_hist,ph):null;
  var lst=Array.isArray(raw)?raw:(raw&&Array.isArray(raw.trips)?raw.trips:new Array());
  var km=raw&&raw.km?Math.round(raw.km*10)/10:lst.reduce(function(a,x){return a+(Number(x.km)||0);},0);
  var h='<div style="background:#f8fafc;padding:10px;border-radius:12px;margin-bottom:10px"><b>Пробег:</b> '+Math.round(km*10)/10+' км · <b>Поездок:</b> '+lst.length+'</div>';
  if(!lst.length)h+='<div style="color:#777">История поездок пока пуста.</div>';
  else lst.slice().reverse().forEach(function(x){
    var fE=(x.fr||'').split(String.fromCharCode(39)).join(''),tE=(x.to||'').split(String.fromCharCode(39)).join('');
    h+='<div style="padding:8px 0;border-bottom:1px solid #f1f5f9;display:flex;justify-content:space-between;align-items:center;gap:6px"><div><b>Заказ #'+x.id+'</b> · '+(x.tn||'')+'<div style="color:#555">'+(x.fr||'')+' → '+(x.to||'')+'</div></div><button type="button" onclick="repeatTrip(\''+fE+'\',\''+tE+'\')" style="flex-shrink:0;border:none;background:#fef08a;padding:6px 10px;border-radius:10px;font-weight:700;font-size:12px">🔄 Повторить</button></div>';
  });
  d.innerHTML=h;
}
async function loadCab(){
  var inp=document.getElementById('cabPh'),ph=(inp?inp.value:'').replace(/\D/g,'');
  if(ph.length<10){var d=document.getElementById('cabData');if(d)d.textContent='Введите 10 цифр номера телефона';return;}
  localStorage.setItem('ns_ph',ph);syncAuthPhone();
  try{var r=await fetch('./state.json?t='+Date.now());renderCab(await r.json());}catch(e){renderCab(null);}
}
async function syncChannel(){
  var curObj=null;
  try{
    var rn=await fetch('https://'+'ntfy.sh/taxi_ns_out_820252/json?poll=1&since=10m');
    var rt=await rn.text(),lns=rt.trim().split(String.fromCharCode(10));
    lns.forEach(function(ln){if(!ln)return;try{var w=JSON.parse(ln);if(w.message&&w.message.startsWith(String.fromCharCode(123))){var p=JSON.parse(w.message);if(p.fleet){if(!curObj)curObj={};curObj.fleet=p.fleet;}if(actId&&String(p.oid)===String(actId)){if(!curObj)curObj={};Reflect.set(curObj,'o'+actId,p);}}}catch(e){}});
  }catch(e){}
  try{var r2=await fetch('./state.json?t='+Date.now()),j2=await r2.json();if(!curObj)curObj=j2;else{if(!curObj.fleet&&j2.fleet)curObj.fleet=j2.fleet;if(actId&&!Reflect.get(curObj,'o'+actId)&&Reflect.get(j2,'o'+actId))Reflect.set(curObj,'o'+actId,Reflect.get(j2,'o'+actId));if(j2.pax_hist)curObj.pax_hist=j2.pax_hist;}}catch(e){}
  if(!curObj)return;
  if(curObj.fleet){var fc=document.getElementById('flBox');if(fc)fc.textContent='🟢 На линии: '+(curObj.fleet.cnt||0);fleet=curObj.fleet.cars||new Array();if(!actId)draw();}
  if(!actId)return;
  var od=Reflect.get(curObj,'o'+actId);if(!od)return;
  if(od.chat_drv){addChatMsg('Водитель',od.chat_drv);notifyPax('Сообщение от водителя: '+od.chat_drv);}
  rideSt=od.s||od.st||'';if(od.reroute_ok){pts.forEach(function(p){if(p)p.ok=true;});renderPts();}
  var sc=rideSt,tx=od.t||od.txt||'';
  if(sc==='search'){carPt=null;stopWaitTimer();setRideUI(false,null);setSearchUI(true);if(st)st.textContent=tx||'⏳ Ищем свободную машину...';}
  else if(sc==='acc'||sc==='arr'||sc==='riding'){
    setRideUI(true,od);var ob=document.getElementById('outBtn'),rcb=document.getElementById('rideCancBtn');
    if(ob)ob.style.display=(sc==='arr')?'block':'none';if(rcb)rcb.style.display=(sc==='acc'||sc==='arr')?'block':'none';
    if(sc==='arr')startWaitTimer(od.wait_t0);else stopWaitTimer();
    if(od.la&&od.lo)carPt={la:od.la,lo:od.lo};
    var vp=pts.filter(function(p){return p&&p.lat&&p.lon;});
    if(vp.length>=2){var tp=(sc==='riding')?vp.at(-1):vp.at(0);if(carPt)cLat=(carPt.la+tp.lat)/2;if(carPt)cLon=(carPt.lo+tp.lon)/2;}
    draw();if(tx&&st){st.textContent=tx;notifyPax(tx);}
  }else if(sc==='done'||sc==='canc'){notifyPax(tx||'Поездка завершена');setTimeout(function(){resetOrderUI(tx||'Поездка завершена');},1800);}
}
syncAuthPhone();setInterval(syncChannel,2500);syncChannel();
