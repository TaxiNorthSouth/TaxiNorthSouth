var YK='a6c6d2c9-9513-45f3-b431-44a2a25755bd';
var TK='wUg6pi861j8cWxds';
var pts=new Array(
  {lat:0,lon:0,txt:'',ok:false},
  {lat:0,lon:0,txt:'',ok:false}
);
var pinIdx=0,tar=1,lastKm=0,lastMin=0,lastP=100;
var actId=null,rideSt='',paxGreeted=false;
var st=document.getElementById('st');
var waitT0=0,waitIv=null,lastNotifTxt='';

function renderPts(){
  var box=document.getElementById('ptsBox');
  if(!box)return;box.innerHTML='';
  pts.forEach(function(p,i){
    var r=document.createElement('div');
    r.className='ir';
    var ph=i===0?'🟢 Откуда':
      (i===pts.length-1?'🔴 Куда':'🟡 Остановка');
    var v=(p&&p.txt?p.txt:'').split('"').join('');
    var dis=(actId&&i===0)?'disabled':'';
    var cc=(p&&p.ok)?'#dc2626':'#16a34a';
    var noDel=(rideSt==='riding'&&
      i===pts.length-1&&pts.length<=2);
    var del=(i>0&&pts.length>2&&!noDel)?
      '<button type="button" class="sbtn" '+
      'onclick="delPt('+i+')">✕</button>':'';
    r.innerHTML='<input id="in'+i+'" '+
      'oninput="if(pts.at('+i+'))pts.at('+i+').ok=false;" '+
      'onfocus="setPinIdx('+i+')" class="inp" '+
      'placeholder="'+ph+'" value="'+v+'" '+dis+'>'+
      '<button type="button" class="sbtn" '+
      'style="color:'+cc+';font-weight:900;font-size:18px" '+
      'onclick="confirmPt('+i+')" '+dis+'>✓</button>'+del;
    box.appendChild(r);
  });
}
function setPinIdx(i){
  pinIdx=i;
  var lbl=document.getElementById('cPinLbl');
  if(lbl)lbl.textContent=i===0?'🟢 Подача сюда':
    (i===pts.length-1?'🔴 Куда едем':'🟡 Остановка');
}
function addPt(){
  pts.splice(pts.length-1,0,{lat:0,lon:0,txt:'',ok:false});
  renderPts();setPinIdx(pts.length-2);
}
function delPt(i){
  if(pts.length>2&&i>0){
    pts.splice(i,1);renderPts();calc();
  }
}
function setSearchUI(on){
  var tr=document.getElementById('tarRow');
  var ob=document.getElementById('obtn');
  var cb=document.getElementById('cancBtn');
  if(tr)tr.style.display=on?'none':'flex';
  if(ob)ob.style.display=on?'none':'block';
  if(cb)cb.style.display=on?'block':'none';
}
function setRideUI(on,d){
  var cb=document.getElementById('cancBtn');
  if(cb)cb.style.display='none';
  var tr=document.getElementById('tarRow');
  var ob=document.getElementById('obtn');
  var dc=document.getElementById('drvCard');
  if(tr)tr.style.display=on?'none':'flex';
  if(ob)ob.style.display=on?'none':'block';
  if(dc)dc.style.display=on?'block':'none';
  if(on&&d){
    var cEl=document.getElementById('drvCar');
    var iEl=document.getElementById('drvInfo');
    var tEl=document.getElementById('drvTel');
    if(cEl)cEl.textContent=d.car||d.c||'Машина';
    if(iEl)iEl.textContent=(d.drv||d.d||'Водитель')+(d.tn?' · '+d.tn:'');
    if(tEl&&d.ph){tEl.href='tel:'+d.ph;tEl.style.display='inline-block';}
  }
}
function resetOrderUI(msg){
  actId=null;rideSt='';carPt=null;stopWaitTimer();
  localStorage.removeItem('ns_ord');
  setSearchUI(false);setRideUI(false,null);
  var cb=document.getElementById('chatBox');
  if(cb){cb.innerHTML='';cb.style.display='none';}
  renderPts();if(st)st.textContent=msg||'Укажите адреса';draw();
}
async function cancelOrder(){
  if(actId&&typeof sendCh==='function')
    await sendCh({act:'canc',oid:Number(actId)});
  resetOrderUI('Заказ отменён');
}
async function sendOut(){
  if(!actId)return;
  await sendCh({act:'out',oid:Number(actId)});
  var b=document.getElementById('outBtn');
  if(b){b.textContent='✅ Водитель предупреждён';b.disabled=true;}
}
function startWaitTimer(t0){
  if(t0)waitT0=Number(t0);if(waitIv)return;
  if(!waitT0)waitT0=Date.now();
  var wb=document.getElementById('waitBox');
  if(wb)wb.style.display='block';
  waitIv=setInterval(function(){
    var wb2=document.getElementById('waitBox');if(!wb2)return;
    var sec=Math.floor((Date.now()-waitT0)/1000);
    if(sec<=180){
      var rem=180-sec,mm=Math.floor(rem/60),ss=String(rem%60).padStart(2,'0');
      wb2.textContent='⏱ Бесплатное ожидание: '+mm+':'+ss;
    }else{
      var pay=Math.ceil((sec-180)/60)*5;
      wb2.textContent='💰 Платное ожидание: +'+pay+' ₽';
    }
  },1000);
}
function stopWaitTimer(){
  if(waitIv){clearInterval(waitIv);waitIv=null;}waitT0=0;
  var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';
}
function addChatMsg(who,txt){
  var cb=document.getElementById('chatBox');if(!cb||!txt)return;
  cb.style.display='block';var d=document.createElement('div');
  d.style.marginBottom='4px';
  d.innerHTML='<b>'+who+':</b> '+txt.replace(/</g,'&lt;');
  cb.appendChild(d);cb.scrollTop=cb.scrollHeight;
}
async function sendChat(){
  var inp=document.getElementById('chatInp');if(!inp||!actId)return;
  var txt=inp.value.trim();if(!txt)return;
  if(!paxGreeted&&!txt.toLowerCase().startsWith('здравствуй')){
    txt='Здравствуйте, '+txt;paxGreeted=true;
  }
  inp.value='';addChatMsg('Вы',txt);
  await sendCh({act:'chat',oid:Number(actId),txt:txt});
}
async function sendReroute(){
  if(!actId)return;await calc();
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});
  if(ok.length<2)return;
  await sendCh({act:'reroute',oid:Number(actId),
    fr_full:ok.map(function(x){return x.txt;}).join(' -> '),
    to:ok.slice(1).map(function(x){return x.txt;}).join(' -> '),
    km:lastKm,min:lastMin,pkm:lastP});
  if(st)st.textContent='📨 Запрос на изменение маршрута ('+lastP+' ₽)';
}
function notifyPax(txt){
  if(!txt||txt===lastNotifTxt)return;lastNotifTxt=txt;
  try{var ctx=new(window.AudioContext||window.webkitAudioContext)(),osc=ctx.createOscillator(),g=ctx.createGain();osc.frequency.value=880;g.gain.value=0.08;osc.connect(g);g.connect(ctx.destination);osc.start();setTimeout(function(){osc.stop();ctx.close();},180);}catch(e){}
  try{if('Notification' in window&&Notification.permission==='granted')new Notification('Такси Север-Юг',{body:txt});}catch(e){}
}
async function sendOrder(){
  try{if('Notification' in window&&Notification.permission==='default')Notification.requestPermission();}catch(e){}
  var ph=(localStorage.getItem('ns_ph')||'').trim();
  if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});
  if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}
  var tn='1,2,3,4'.split(',').map(function(x,i){return Number(x)===tar?new Array('Эконом','Комфорт','Комфорт+','Доставка').at(i):'';}).join('');
  actId=String(Math.floor(10000+Math.random()*89999));
  localStorage.setItem('ns_ord',JSON.stringify({id:actId,ts:Date.now(),pts:pts}));
  renderPts();setSearchUI(true);if(st)st.textContent='⏳ Ищем свободную машину...';
  await sendCh({act:'new',oid:Number(actId),ph:ph,tn:tn,pkm:lastP,km:lastKm,min:lastMin,fr:ok.at(0).txt,to:ok.slice(1).map(function(x){return x.txt;}).join(' -> '),la:ok.at(0).lat,lo:ok.at(0).lon,tla:ok.at(-1).lat,tlo:ok.at(-1).lon});
}
function updCabBtns(){var sv=localStorage.getItem('ns_ph')||'';var lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');if(lr)lr.style.display=sv?'none':'flex';if(lo)lo.style.display=sv?'block':'none';}
function openCab(){updCabBtns();var p=document.getElementById('cabPane');if(p)p.style.transform='translateX(0)';var sv=localStorage.getItem('ns_ph');if(sv){var i=document.getElementById('cabPh');if(i)i.value=sv;if(typeof loadCab==='function')loadCab();}}
function closeCab(){var p=document.getElementById('cabPane');if(p)p.style.transform='translateX(-105%)';}
function syncAuthPhone(){updCabBtns();var sv=localStorage.getItem('ns_ph')||'';var b=document.getElementById('cabBtn');if(b)b.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function logoutCab(){localStorage.removeItem('ns_ph');var ci=document.getElementById('cabPh');if(ci)ci.value='';var cd=document.getElementById('cabData');if(cd)cd.innerHTML='Введите номер телефона, чтобы увидеть историю поездок.';syncAuthPhone();var ci2=document.getElementById('cabPh');if(ci2)ci2.focus();}
function repeatTrip(fr,to){if(actId){if(st)st.textContent='Сначала завершите поездку';return;}closeCab();pts=new Array({lat:0,lon:0,txt:fr,ok:false},{lat:0,lon:0,txt:to,ok:false});renderPts();findAdr(0);setTimeout(function(){findAdr(1);},450);}
try{var rawO=localStorage.getItem('ns_ord');if(rawO){var svO=JSON.parse(rawO);if(svO&&svO.id&&Date.now()-(svO.ts||0)<7200000){actId=String(svO.id);if(Array.isArray(svO.pts)&&svO.pts.length>=2)pts=svO.pts;setSearchUI(true);if(st)st.textContent='⏳ Заказ #'+actId;}else localStorage.removeItem('ns_ord');}}catch(e){}
renderPts();updPrices();if(!actId)getGps(true);
