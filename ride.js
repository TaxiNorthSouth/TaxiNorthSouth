if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;

var API='https://api.magasin.su';
var KEY='ns_ride';
var tmr=null,miss=0;
function el(id){return document.getElementById(id);}
function load(){try{var r=JSON.parse(localStorage.getItem(KEY)||'null');return r&&r.oid?r:null;}catch(e){return null;}}
function save(r){
  try{
    if(r){
      localStorage.setItem(KEY,JSON.stringify(r));
      var ords=[{id:String(r.oid), ts:Date.now(), tar:r.tc||'Эконом', prc:r.p, pts:[{lat:0,lon:0,txt:r.fr},{lat:0,lon:0,txt:r.to}]}];
      localStorage.setItem('ns_ords', JSON.stringify(ords));
      localStorage.setItem('ns_ord', JSON.stringify(ords[0]));
    } else {
      localStorage.removeItem(KEY);
      localStorage.removeItem('ns_ords');
      localStorage.removeItem('ns_ord');
    }
  }catch(e){}
}
function say(txt){var s=el('st'),w=el('stWrap');if(s)s.textContent=txt||'';if(w)w.style.display=txt?'block':'none';}
function clearAll(){
  save(null);actId=null;actOrds=[];
  try{localStorage.removeItem('ns_ords');localStorage.removeItem('ns_ord');}catch(e){}
  if(tmr){clearInterval(tmr);tmr=null;}
  if(typeof stopWaitTimer==='function')stopWaitTimer();
  if(typeof setRideUI==='function')setRideUI(false,null);
  var ob=el('outBtn');if(ob)ob.style.display='none';
  var rcb=el('rideCancBtn');if(rcb)rcb.style.display='none';
  var cb=el('chatBox');if(cb){cb.style.display='none';cb.innerHTML='';}
  say('');
}
function paint(r){
  if(!r){clearAll();return;}
  actId=r.oid;
  var ob=el('outBtn');if(ob)ob.style.display=(r.st==='arr')?'block':'none';
  var rcb=el('rideCancBtn');if(rcb)rcb.style.display=(r.st==='acc'||r.st==='arr')?'block':'none';
  if(r.st==='search'){
    if(typeof stopWaitTimer==='function')stopWaitTimer();
    if(typeof setRideUI==='function')setRideUI(true,{st:'search'});
    say('🔍 Ищем свободную машину...');
    return;
  }
  if(typeof setRideUI==='function')setRideUI(true,{st:r.st,dn:r.dn||'',dp:r.dp||'',car:r.car||''});
  if(r.st==='acc'){
    if(typeof stopWaitTimer==='function')stopWaitTimer();
    say('🚕 Водитель едет к вам');
  }else if(r.st==='arr'){
    say('📍 Водитель на месте');
    if(typeof startWaitTimer==='function')startWaitTimer(r.wait_t0||Math.floor(Date.now()/1000));
  }else if(r.st==='riding'){
    if(typeof stopWaitTimer==='function')stopWaitTimer();
    say('🛣 Вы в пути');
  }
}
async function postSrv(pl){
  var r=await fetch(API+'/',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(pl),signal:AbortSignal.timeout(10000)});
  if(!r.ok)throw new Error('HTTP '+r.status);
  return await r.json();
}
async function poll(){
  var r=load();
  if(!r){clearAll();return;}
  try{
    var res=await fetch(API+'/feed?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(4000)});
    if(!res.ok)return;
    var j=await res.json();
    var oid=String(r.oid);
    var act=(j.active||[]).find(function(x){return String(x.oid)===oid;});
    var opn=(j.open||[]).find(function(x){return String(x.oid)===oid;});
    if(act){
      miss=0;
      var mp={taken:'acc',arrived:'arr',riding:'riding'};
      var nst=mp[act.st]||act.st;
      if(nst==='done'||nst==='canc'){clearAll();return;}
      r.st=nst;r.dn=act.dn||'';r.dp=act.dp||'';r.car=act.car||'';
      if(act.wait_t0)r.wait_t0=act.wait_t0;
      save(r);paint(r);
    }else if(opn){
      miss=0;r.st='search';save(r);paint(r);
    }else{
      miss++;
      if(miss>=2)clearAll();
    }
  }catch(e){}
}
function startLoop(){if(!tmr)tmr=setInterval(poll,2000);}
async function sendOrder(){
  if(load())return;
  var ph=(typeof getPhone==='function')?getPhone():(localStorage.getItem('ns_ph')||'');
  if(!ph||ph.replace(/\D/g,'').length<10){if(typeof openCab==='function')openCab();return;}
  var p0=pts[0]||{},p1=pts[1]||{};
  if(!p0.txt||!p1.txt){alert('Укажите адреса Откуда и Куда');return;}
  var oid=Date.now()%900000+100000;
  var tar=typeof curTar!=='undefined'?curTar:'econom';
  var pr=typeof lastP!=='undefined'?Number(lastP)||0:0;
  var km=typeof lastKm!=='undefined'?Number(lastKm)||0:0;
  var r={oid:oid,st:'search',fr:p0.txt,to:p1.txt,p:pr,km:km,tc:tar,ph:ph};
  save(r);paint(r);miss=0;startLoop();
  try{
    await postSrv({act:'new',oid:oid,fr:p0.txt,to:p1.txt,lat1:p0.lat||0,lon1:p0.lon||0,lat2:p1.lat||0,lon2:p1.lon||0,p:pr,km:km,tc:tar,ph:ph});
  }catch(e){
    say('⚠️ Не ушло: '+(e.message||e));
  }
};
async function cancelOrder(){
  var r=load();if(!r)return;
  if(!confirm('Отменить заказ?'))return;
  var oid=r.oid;clearAll();
  try{await postSrv({act:'canc',oid:oid});}catch(e){}
};
async function sendOut(){
  var r=load();if(!r||r.st!=='arr')return;
  var ob=el('outBtn');if(ob){ob.disabled=true;ob.textContent='✅ Сообщили водителю';}
  try{await postSrv({act:'out',oid:r.oid});}catch(e){}
};
var init=load();
if(init){paint(init);startLoop();poll();}else{clearAll();}

var _origSave = save;
save = function(r) {
    _origSave(r);
    try {
        if(r) {
            var ords=[{id:String(r.oid), ts:Date.now(), tar:r.tc||'Эконом', prc:r.p, pts:[{lat:0,lon:0,txt:r.fr},{lat:0,lon:0,txt:r.to}]}];
            localStorage.setItem('ns_ords', JSON.stringify(ords));
            localStorage.setItem('ns_ord', JSON.stringify(ords[0]));
        } else {
            localStorage.removeItem('ns_ords');
            localStorage.removeItem('ns_ord');
        }
    } catch(e){}
}
