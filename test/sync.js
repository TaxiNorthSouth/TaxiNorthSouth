if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
var _wTmr=null;
function stopWaitTimer(){if(_wTmr){clearInterval(_wTmr);_wTmr=null;}var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function startWaitTimer(t0){stopWaitTimer();var wb=document.getElementById('waitBox');if(!wb)return;wb.style.display='block';var s0=Number(t0)||Math.floor(Date.now()/1000);var tick=function(){var d=Math.max(0,Math.floor(Date.now()/1000)-s0),m=Math.floor(d/60),sc=d%60;wb.textContent='⏳ Ожидание: '+m+':'+(sc<10?'0':'')+sc;};tick();_wTmr=setInterval(tick,1000);}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.textContent=who+': '+txt;cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
function notifyPax(t){try{if(navigator.vibrate)navigator.vibrate(150);}catch(e){}}
async function sendChat(){var inp=document.getElementById('chatInp');if(!inp||!inp.value.trim()||!actId)return;var t=inp.value.trim();inp.value='';addChatMsg('Вы',t);await sendCh({act:'chat',oid:Number(actId),txt:t});}
if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
var TG_BASE=["https://","api.telegram.org/bot","8202523047:AAHT","QPzZH5ZbGC4nM074WS5VQQETb8pcTy4"].join("");
var SYNC_CH='-1005956653266';
async function tgFetch(p){var u=TG_BASE+p;try{var r=await fetch(u,{signal:AbortSignal.timeout(12000)});if(r.ok)return await r.json();}catch(e){}var g=new Array('https://'+'https://codetabs.com');for(var i=0;i<g.length;i++){try{var r2=await fetch(g.at(i)+encodeURIComponent(u),{signal:AbortSignal.timeout(12000)});if(r2.ok)return await r2.json();}catch(e){}}return null;}
async function sendCh(obj){try{fetch('https://api.magasin.su',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(obj)}).catch(()=>{});}catch(e){}try{await fetch('https://'+'ntfy.sh/taxi_ns_in_820252',{method:'POST',body:JSON.stringify(obj),signal:AbortSignal.timeout(12000)});}catch(e){}return await tgFetch('sendMessage?chat_id='+SYNC_CH+'&text='+encodeURIComponent(JSON.stringify(obj)));}
function renderCab(cb){if(!cb)return;var d10=(localStorage.getItem('ns_ph')||'').replace(/\D/g,'').slice(-10);localStorage.setItem('ns_cab',JSON.stringify({d10:d10,data:cb}));var lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');if(lr)lr.style.display='none';if(lo)lo.style.display='block';var b=document.getElementById('cabBody');if(!b||!cb)return;var phf=d10.length>=10?'+7 ('+d10.slice(-10,-7)+') '+d10.slice(-7,-4)+'-'+d10.slice(-4,-2)+'-'+d10.slice(-2):d10;var h='<div style="padding:8px 10px;margin-bottom:8px;background:#f5f6f8;border-radius:8px;font-size:13px;font-weight:600;">📱 '+phf+'</div>';if(cb.p&&cb.p.length){cb.p.forEach(tr=>{var km=tr.at(5)?' · 📏 '+tr.at(5)+' км':'';h+='<div style="border-bottom:1px solid #eee;padding:6px 0;font-size:13px"><div><b>Заказ #'+(tr.at(0)||'')+'</b> · '+(tr.at(3)||'')+km+'</div><div style="color:#555">'+(tr.at(1)||'')+' → '+(tr.at(2)||'')+'</div><button type="button" onclick="repTrip('+String.fromCharCode(39)+encodeURIComponent(JSON.stringify(tr))+String.fromCharCode(39)+')" style="margin-top:6px;padding:5px 10px;border-radius:8px;border:1px solid #eab308;background:#fef9c3;font-weight:700;font-size:12px;">🔁 Повторить</button></div>';});}else if(!cb.d){h+='<div style="color:#777;font-size:13px">История поездок пока пуста</div>';}b.innerHTML=h;curCabRid='';}
async function readFeedPax(){if(!actId)return null;try{var r=await fetch("https://api.magasin.su/feed?t="+Date.now(),{cache:"no-store",signal:AbortSignal.timeout(2500)});if(!r.ok)return null;var j=await r.json();var it=(j.active||[]).find(function(x){return String(x.oid)==String(actId);});if(!it)return null;var mp={taken:"acc",arrived:"arr",riding:"riding"};var st=mp[it.st]||it.st;return {s:st,st:st,dn:it.dn||"",drv:it.dn||"",dp:it.dp||"",car:it.car||"",t0:it.wait_t0||0,p:it.p||0};}catch(e){return null;}}
async function syncChannel(){try{var od=await readFeedPax();if(!od)return;var cur=actOrds.find(function(x){return String(x.id)===String(actId);});if(cur&&cur.st!==od.st){cur.st=od.st;saveOrds();}setSearchUI(false);if(typeof setRideUI==="function")setRideUI(true,od);var stEl=document.getElementById("st");if(stEl)stEl.textContent=od.st==="acc"?"🚕 Водитель едет к вам":(od.st==="arr"?"📍 Водитель на месте":"🛣 Вы в пути");if(od.st==="arr"){if(typeof startWaitTimer==="function")startWaitTimer(od.t0||Math.floor(Date.now()/1000));}else{if(typeof stopWaitTimer==="function")stopWaitTimer();}}catch(e){}}
cleanGhostOrds();if(!actId&&actOrds.length){selOrd(actOrds.at(0).id);}else{renderPts();syncAuthPhone();updPrices();draw();}getGps(true);syncChannel();setInterval(syncChannel,2500);
async function repTrip(raw){try{var tr=JSON.parse(decodeURIComponent(raw));if(typeof closeCab==='function')closeCab();var cm=document.getElementById('cabModal'),co=document.getElementById('cabOverlay');if(cm)cm.classList.remove('open');if(co)co.style.display='none';if(actId&&typeof new2ndOrd==='function')new2ndOrd();pts=new Array({lat:0,lon:0,txt:tr.at(1)||'',ok:false},{lat:0,lon:0,txt:tr.at(2)||'',ok:false});renderPts();if(pts.at(0).txt)await findAdr(0,1);if(pts.at(1).txt)await findAdr(1,1);}catch(e){}}

(function(){
  async function updFleetTest(){
    try{
      var [r1, r2] = await Promise.all([
        fetch('https://api.magasin.su/roster?t=' + Date.now(), {cache:'no-store', signal:AbortSignal.timeout(5000)}),
        fetch('https://api.magasin.su/feed?t=' + Date.now(), {cache:'no-store', signal:AbortSignal.timeout(5000)})
      ]);
      if(!r1.ok) return;
      var j1 = await r1.json(), l = j1.drivers || [];
      var busy = {};
      if(r2.ok){
        var j2 = await r2.json();
        (j2.active || []).forEach(function(o){ if(o.did) busy[String(o.did)] = 1; });
      }
      var cnt = l.filter(function(x){ return Number(x.on_line) === 1 && !busy[String(x.code)]; }).length;
      document.querySelectorAll('div,span,b').forEach(function(n){
        if(n.children.length === 0 && /На линии:/.test(n.textContent)) n.textContent = 'На линии: ' + cnt;
      });
    }catch(e){}
  }
  updFleetTest();
  setInterval(updFleetTest, 4000);
})();
