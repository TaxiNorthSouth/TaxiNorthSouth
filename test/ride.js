(function(){
var API='https://api.magasin.su',KEY='ns_ride',miss=0,busy=false;
function el(id){return document.getElementById(id);}
function say(t){var s=el('st');if(s)s.textContent=t;}
function load(){try{return JSON.parse(localStorage.getItem(KEY)||'null');}catch(e){return null;}}
function save(r){try{if(r)localStorage.setItem(KEY,JSON.stringify(r));else localStorage.removeItem(KEY);}catch(e){}}
function mapSt(s){return ({taken:'acc',arrived:'arr',riding:'riding',search:'search',open:'search',new:'search'})[s]||s||'search';}

function paint(r){['obtn','trow','ptsBox'].forEach(function(id){var e=document.getElementById(id);if(e)e.style.display=r?'none':'';});
  var ob=el('ordsBar');if(ob)ob.style.display='none';
  if(!r){
    actId=null;
    if(typeof stopWaitTimer==='function')stopWaitTimer();
    if(typeof setSearchUI==='function')setSearchUI(false);
    if(typeof setRideUI==='function')setRideUI(false,null);
    return;
  }
  actId=String(r.oid);
  actOrds=[{id:actId,ts:r.ts||Date.now(),st:r.st,tar:r.tar,prc:r.p,pts:r.pts||pts}];
  if(typeof setSearchUI==='function')setSearchUI(true);
  var bg=el('actPrc');
  if(bg){bg.textContent='🚕 '+(r.tar||'Эконом')+(r.p?' · '+r.p+' ₽':'');bg.style.display='block';}
  if(r.st==='search'){
    if(typeof stopWaitTimer==='function')stopWaitTimer();
    if(typeof setRideUI==='function')setRideUI(false,null);
    say('⏳ Ищем свободную машину...');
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

function clearRide(msg){
  ['obtn','trow','ptsBox'].forEach(function(id){var e=document.getElementById(id);if(e)e.style.display='';});
  if(msg && /заверш/i.test(String(msg))){
    try{
      if(typeof initPts==='function') initPts();
      else if(Array.isArray(window.pts)){ window.pts=[{txt:'',lat:0,lon:0},{txt:'',lat:0,lon:0}]; if(typeof renderPts==='function')renderPts(); if(typeof draw==='function')draw(); }
      ['p0','p1','inp0','inp1'].forEach(function(id){ var el=document.getElementById(id); if(el)el.value=''; });
      if(typeof sendCab==='function') sendCab();
    }catch(e){}
  }
  miss=0;save(null);actOrds=[];
  try{localStorage.removeItem('ns_ords');localStorage.removeItem('ns_ord');}catch(e){}
  paint(null);
  if(typeof renderPts==='function')renderPts();
  if(typeof updPrices==='function')updPrices();
  if(typeof draw==='function')draw();
  say(msg||'Укажите адреса маршрута');
}

window.sendOrder=async function(){
  if(busy)return;
  var cur=load();
  if(cur){paint(cur);return;}
  var ok=(pts||[]).filter(function(p){return p&&p.lat&&p.lon;});
  if(ok.length<2){say('Укажите адреса Откуда и Куда');return;}
  var ph=(localStorage.getItem('ns_ph')||'').trim();
  if(ph.replace(/\D/g,'').length<10){say('Войдите по номеру телефона');if(typeof openCab==='function')openCab();return;}
  localStorage.setItem('ns_ph',ph);
  if(typeof syncAuthPhone==='function')syncAuthPhone();
  var oid=Date.now()%90000+10000;
  var idx=Math.max(0,(Number(tar)||1)-1);
  var tn=['Эконом','Комфорт','Комфорт+','Доставка'][idx]||'Эконом';
  var tc=['econom','comfort','comfort_plus','delivery'][idx]||'econom';
  var pl={
    act:'new',oid:oid,p:lastP,ph:ph,
    fr:ok[0].txt||'Точка А',
    to:ok.slice(1).map(function(x){return x.txt||'Точка';}).join(' -> '),
    tn:tn,tc:tc,pkm:lastP,km:lastKm,min:lastMin,
    lat1:ok[0].lat,lon1:ok[0].lon,
    lat2:ok[ok.length-1].lat,lon2:ok[ok.length-1].lon
  };
  busy=true;say('⏳ Отправляю заказ...');
  try{
    var res=await fetch(API+'/order',{
      method:'POST',
      headers:{'Content-Type':'text/plain;charset=UTF-8'},
      body:JSON.stringify(pl),
      signal:AbortSignal.timeout(15000)
    });
    if(!res.ok){say('Не ушло: HTTP '+res.status);return;}
  }catch(e){
    say('Не ушло: '+String(e&&e.message||e));
    return;
  }finally{busy=false;}
  miss=0;
  var r={oid:oid,ts:Date.now(),st:'search',tar:tn,p:lastP,dn:'',dp:'',car:'',wait_t0:0,pts:JSON.parse(JSON.stringify(pts))};
  save(r);paint(r);
};

window.cancelOrder=async function(){
  var r=load();
  if(r){
    try{
      await fetch(API+'/',{
        method:'POST',
        headers:{'Content-Type':'text/plain;charset=UTF-8'},
        body:JSON.stringify({act:'canc',oid:Number(r.oid)}),
        signal:AbortSignal.timeout(6000)
      });
    }catch(e){}
  }
  clearRide('Заказ отменён');
};

async function pollRide(){
  var r=load();
  if(!r)return;
  try{
    var res=await fetch(API+'/feed?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(3000)});
    if(!res.ok)return;
    var f=await res.json();
    var op=(f.open||[]).find(function(x){return String(x.oid)===String(r.oid);});
    var ac=(f.active||[]).find(function(x){return String(x.oid)===String(r.oid);});
    if(op){
      miss=0;r.st='search';save(r);paint(r);return;
    }
    if(ac){
      miss=0;
      r.st=mapSt(ac.st);
      if(ac.dn)r.dn=ac.dn;
      if(ac.dp)r.dp=ac.dp;
      if(ac.car)r.car=ac.car;
      if(ac.wait_t0)r.wait_t0=Number(ac.wait_t0);
      save(r);paint(r);return;
    }
    miss+=1;
    if(miss>=2)clearRide('Поездка завершена');
  }catch(e){}
}

window.syncChannel=pollRide;
var init=load();
if(init){
  if(Array.isArray(init.pts)&&init.pts.length>=2)pts=init.pts;
  paint(init);
  pollRide();
}
setInterval(pollRide,2500);
})();

(function(){
  window.paxOutSent = window.paxOutSent || {};
  window.sendPaxOut = async function(oid){
    if(window.paxOutSent[oid]) return;
    window.paxOutSent[oid] = 1;
    var b = document.getElementById('paxOutBtn');
    if(b){ b.textContent = '✅ Водитель предупреждён'; b.disabled = true; b.style.opacity = '0.7'; }
    try{
      await fetch('https://api.magasin.su/', {method:'POST', headers:{'Content-Type':'text/plain;charset=UTF-8'}, body:JSON.stringify({act:'pax_out', oid:Number(oid)})});
    }catch(e){}
  };
  setInterval(function(){
    var cur = null;
    try{ cur = JSON.parse(localStorage.getItem('ns_ride') || 'null'); }catch(e){}
    var ob = document.getElementById('obtn'), tb = document.getElementById('trow'), pb = document.getElementById('ptsBox');
    if(cur && cur.oid){
      if(ob) ob.style.display = 'none';
      if(tb) tb.style.display = 'none';
      if(pb) pb.style.display = 'none';
    }
    // Замена текста "Ожидает у подачи" -> "Ожидает" и "Ожидание" -> "Платное ожидание"
    document.querySelectorAll('div,span,b').forEach(function(el){
      if(el.children.length === 0){
        var tx = el.textContent;
        if(tx.indexOf('Ожидает у подачи') !== -1) el.textContent = tx.replace('Ожидает у подачи', 'Ожидает');
        if(tx.indexOf('⏳ Ожидание:') !== -1 && tx.indexOf('+') !== -1) el.textContent = tx.replace('⏳ Ожидание:', '⏳ Платное ожидание:');
        if(cur && cur.p && /·\s*\d+\s*₽/.test(tx)){
          var nt = tx.replace(/·\s*\d+\s*₽/, '· ' + cur.p + ' ₽');
          if(nt !== tx) el.textContent = nt;
        }
      }
    });
    // Кнопка "Выхожу" над кнопкой отмены при статусе arrived
    var cancelBtn = Array.from(document.querySelectorAll('button')).find(function(b){ return /Отменить заказ/.test(b.textContent); });
    var oldOut = document.getElementById('paxOutBtn');
    if(cur && cur.st === 'arrived' && cancelBtn){
      if(!oldOut){
        var btn = document.createElement('button');
        btn.id = 'paxOutBtn';
        btn.type = 'button';
        btn.style.cssText = 'width:100%;padding:13px;margin-bottom:8px;border:none;border-radius:12px;background:#16a34a;color:#fff;font-size:16px;font-weight:700;cursor:pointer;';
        btn.textContent = window.paxOutSent[cur.oid] ? '✅ Водитель предупреждён' : '👋 Выхожу';
        btn.onclick = function(){ window.sendPaxOut(cur.oid); };
        cancelBtn.parentNode.insertBefore(btn, cancelBtn);
      }
    } else if(oldOut){
      oldOut.remove();
    }
  }, 600);
})();
