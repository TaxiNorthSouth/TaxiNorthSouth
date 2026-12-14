if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
var actId=null,actOrds=[];var API_BASE='https://api.magasin.su';
var _wTmr=null;
function calcWaitInfo(t0,tc){
  var s0=Number(t0)||Math.floor(Date.now()/1000),elap=Math.max(0,Math.floor(Date.now()/1000)-s0);
  var freeSec=(tc==='comfort'||tc==='comfort_plus')?180:120;
  var rate=(tc==='comfort_plus')?7:((tc==='comfort'||tc==='delivery'||tc==='courier')?6:5);
  var paidMins=elap>=freeSec+30?Math.floor((elap-freeSec-30)/60)+1:0;
  return {elap:elap,freeSec:freeSec,rate:rate,paidMins:paidMins,fee:paidMins*rate};
}
function stopWaitTimer(){if(_wTmr){clearInterval(_wTmr);_wTmr=null;}var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function startWaitTimer(t0,tc){
  stopWaitTimer();var wb=document.getElementById('waitBox');if(!wb)return;wb.style.display='block';
  var tick=function(){
    var inf=calcWaitInfo(t0,tc),m=Math.floor(inf.elap/60),sc=inf.elap%60,ts=m+':'+(sc<10?'0':'')+sc;
    if(inf.elap<inf.freeSec){
      var rem=inf.freeSec-inf.elap,rm=Math.floor(rem/60),rs=rem%60;
      wb.textContent='⏳ Бесплатное ожидание: '+rm+':'+(rs<10?'0':'')+rs+' (далее '+inf.rate+' ₽/мин)';
    }else{
      wb.textContent='⏳ Платное ожидание: '+ts+' (+'+inf.fee+' ₽ · '+inf.rate+' ₽/мин)';
    }
  };
  tick();_wTmr=setInterval(tick,1000);
}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.textContent=who+': '+txt;cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
function notifyPax(t){try{if(navigator.vibrate)navigator.vibrate(150);}catch(e){}}
async function sendCh(obj){try{var r=await fetch(API_BASE+'/',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(obj),signal:AbortSignal.timeout(8000)});if(r.ok)return await r.json();}catch(e){}return null;}
async function sendChat(){var inp=document.getElementById('chatInp');if(!inp||!inp.value.trim()||!actId)return;var t=inp.value.trim();inp.value='';addChatMsg('Вы',t);await sendCh({act:'chat',oid:Number(actId),txt:t});}
function renderCab(cb){
  if(!cb)return;
  var d10=(localStorage.getItem('ns_ph')||'').replace(/\D/g,'').slice(-10);
  localStorage.setItem('ns_cab',JSON.stringify({d10:d10,data:cb}));
  var lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');
  if(lr)lr.style.display='none';if(lo)lo.style.display='block';
  var b=document.getElementById('cabBody');if(!b)return;
  b.innerHTML='';
  var phf=d10.length>=10?'+7 ('+d10.slice(-10,-7)+') '+d10.slice(-7,-4)+'-'+d10.slice(-4,-2)+'-'+d10.slice(-2):d10;
  var hdr=document.createElement('div');
  hdr.style.cssText='padding:8px 10px;margin-bottom:8px;background:#f5f6f8;border-radius:8px;font-size:13px;font-weight:600;';
  hdr.textContent='📱 '+phf;
  b.appendChild(hdr);
  if(cb.p&&cb.p.length){
    cb.p.forEach(function(tr){
      var row=document.createElement('div');
      row.style.cssText='border-bottom:1px solid #eee;padding:6px 0;font-size:13px';
      var t1=document.createElement('b');t1.textContent='Заказ #'+(tr[0]||'');
      var sp=document.createElement('span');sp.textContent=' · '+(tr[3]||'')+(tr[5]?' · 📏 '+tr[5]+' км':'');
      var top=document.createElement('div');top.appendChild(t1);top.appendChild(sp);
      var adr=document.createElement('div');adr.style.color='#555';adr.textContent=(tr[1]||'')+' → '+(tr[2]||'');
      var btn=document.createElement('button');btn.type='button';
      btn.style.cssText='margin-top:6px;padding:5px 10px;border-radius:8px;border:1px solid #eab308;background:#fef9c3;font-weight:700;font-size:12px;';
      btn.textContent='🔁 Повторить';
      btn.addEventListener('click',function(){repTripData(tr);});
      row.appendChild(top);row.appendChild(adr);row.appendChild(btn);
      b.appendChild(row);
    });
  }else if(!cb.d){
    var emp=document.createElement('div');emp.style.cssText='color:#777;font-size:13px';emp.textContent='История поездок пока пуста';
    b.appendChild(emp);
  }
  curCabRid='';
}
async function updFleet(){try{var r=await fetch(API_BASE+'/roster?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(8000)});if(!r.ok)return;var j=await r.json(),l=j.drivers||[];var seenDrv={};var cnt=l.filter(function(d){if(Number(d.on_line)!==1)return false;var k=String(d.ph||d.phone||d.code||'').replace(/\D/g,'').slice(-10)||String(d.code);if(seenDrv[k])return false;seenDrv[k]=1;return true;}).length;var fc=document.getElementById('fcnt');if(fc)fc.textContent='· 🟢 На линии: '+cnt;}catch(e){}}
async function repTripData(tr){try{if(typeof closeCab==='function')closeCab();pts=[{lat:0,lon:0,txt:tr[1]||'',ok:false},{lat:0,lon:0,txt:tr[2]||'',ok:false}];renderPts();if(pts[0].txt)await findAdr(0,1);if(pts[1].txt)await findAdr(1,1);}catch(e){}}
renderPts();syncAuthPhone();updPrices();draw();getGps(true);updFleet();setInterval(updFleet,8000);
