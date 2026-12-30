
function _expandLocalSlang(raw){
  var s = String(raw || '');
  s = s.replace(/\bпалерм[а-я]*\b/gi, 'микрорайон Зелёный Бор-1, 4А');
  s = s.replace(/\b(зел[её]нчик[а-я]*|забор[а-я]*)\b/gi, 'микрорайон Зелёный Бор');
  s = s.replace(/\bкоммунк[а-я]*\b/gi, 'Коммунистическая');
  s = s.replace(/\bроз[аыуе]\s+(?=\d)/gi, 'улица Розы Люксембург ');
  return s;
}


var API='';var YG_KEY='2271369d-66f4-4c36-a9b8-d1c48e81600b';var pts=[{lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''}];
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=110,pinIdx=0,dragIdx=-1,typTmr=null,_wTmr=null,pollTmr=null;
var st=document.getElementById('st');
function el(id){return document.getElementById(id);}

function onInp(i,inp){
  if(pts[i]){pts[i].ok=false;window.kbLockUntil=Date.now()+700;pts[i].txt=inp.value;}
  clearTimeout(typTmr);
  if(inp.value.trim().length>=4){typTmr=setTimeout(function(){if(pts[i]&&!pts[i].ok)findAdr(i,true);},1400);}
}
function onBlurPt(i){clearTimeout(typTmr);if(pts[i]&&pts[i].txt&&pts[i].txt.trim().length>=4&&!pts[i].ok)findAdr(i,false);}

function stDrag(e,i){
  if(actId)return;if(e&&e.cancelable)e.preventDefault();dragIdx=i;
  function onMv(ev){
    if(dragIdx<0)return;if(ev&&ev.cancelable)ev.preventDefault();
    var cy=(ev.touches&&ev.touches[0])?ev.touches[0].clientY:ev.clientY,bx=el('ptsBox');if(!bx)return;
    for(var j=0;j<bx.children.length;j++){
      if(j===dragIdx)continue;
      var rc=bx.children[j].getBoundingClientRect();
      if(cy>=rc.top&&cy<=rc.bottom){
        var t=pts[dragIdx];pts.splice(dragIdx,1,pts[j]);pts.splice(j,1,t);dragIdx=j;renderPts();
        clearTimeout(window.drgTmr);window.drgTmr=setTimeout(function(){var ap=pts[pinIdx]||pts[0];if(ap&&ap.lat){cLat=ap.lat;cLon=ap.lon;}draw();calc();},250);break;
      }
    }
  }
  async function onUp(){
    document.removeEventListener('touchmove',onMv);document.removeEventListener('touchend',onUp);document.removeEventListener('touchcancel',onUp);document.removeEventListener('mousemove',onMv);document.removeEventListener('mouseup',onUp);
    dragIdx=-1;renderPts();var ap=pts[pinIdx]||pts[0];if(ap&&ap.lat){cLat=ap.lat;cLon=ap.lon;}draw();await calc();
  }
  document.addEventListener('touchmove',onMv,{passive:false});document.addEventListener('touchend',onUp);document.removeEventListener('touchcancel',onUp);document.addEventListener('mousemove',onMv);document.addEventListener('mouseup',onUp);
}

function renderPts(){
  var box=el('ptsBox');if(!box)return;box.innerHTML='';
  pts.forEach(function(p,i){
    var r=document.createElement('div');r.className='ir';r.style.alignItems='center';var ph=i===0?'Откуда':(i===pts.length-1?'Куда':'Остановка '+i);var v=(p&&p.txt?p.txt:'').replace(/"/g,''),dis=actId?'disabled':'',cc=(p&&p.ok)?'#dc2626':'#16a34a';var stB='width:34px;min-width:34px;padding:0;display:inline-flex;align-items:center;justify-content:center;';var plus=(!actId&&i===pts.length-1)?'<button type="button" class="sbtn" style="'+stB+'font-size:20px;font-weight:700;" onclick="addPt()">+</button>':'';var del=(!actId&&i>0&&pts.length>2)?'<button type="button" class="sbtn" style="'+stB+'font-size:15px;" onclick="delPt('+i+')">✕</button>':'';var grip=(!actId)?'<span class="sbtn" style="'+stB+'cursor:grab;touch-action:none;user-select:none;font-size:24px;line-height:1;" ontouchstart="stDrag(event,'+i+')" onmousedown="stDrag(event,'+i+')">≡</span>':'';var dc=i===0?'#16a34a':(i===pts.length-1?'#dc2626':'#f59e0b');r.innerHTML='<span style="width:10px;height:10px;border-radius:50%;background:'+dc+';flex-shrink:0;margin:0 8px 0 4px;"></span><input id="in'+i+'" oninput="onInp('+i+',this)" onblur="onBlurPt('+i+')" onfocus="window.kbLockUntil=Date.now()+700;setPinIdx('+i+')" class="inp" style="flex:1;min-width:0;" placeholder="'+ph+'" value="'+v+'" '+dis+'>'+plus+'<button type="button" class="sbtn" style="'+stB+'color:'+cc+';font-size:16px;" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+del+grip;
    box.appendChild(r);
  });
}
function addPt(){pts.push({lat:0,lon:0,txt:'',ok:false});renderPts();setPinIdx(pts.length-1);}
function delPt(i){if(pts.length>2&&i>0){pts.splice(i,1);if(pinIdx>=pts.length)setPinIdx(pts.length-1);renderPts();draw();calc();}}
function setT(n){tar=Number(n)||1;[1,2,3,4].forEach(function(k){var b=el('t'+k);if(b)b.classList.toggle('on',k===tar);});updPrices();}

function updPrices(){
  var p0=pts[0]||{},fr=(p0.txt||'').toLowerCase(),pol=fr.includes('полевск')||(p0.lat>56.30&&p0.lat<56.62&&p0.lon>59.95&&p0.lon<60.40);var t3=el('t3'),t4=el('t4');if(t3)t3.style.display=pol?'none':'flex';if(t4)t4.style.display=pol?'flex':'none';
  if((!pol&&tar===4)||(pol&&tar===3)){setT(1);return;}
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;}),ic=0;
  if(ok.length>=2&&lastKm>4){
    var hN=ok.some(function(p){return p.lat>=56.475;}),hS=ok.some(function(p){return p.lat<=56.455;});
    var oP=ok.some(function(p){return p.lat>56.595||p.lat<56.38||p.lon<60.08||p.lon>60.38;}),oE=ok.some(function(p){return p.lat>56.98||p.lat<56.70||p.lon<60.35||p.lon>60.85;});
    if(pol){if(oP)ic=Math.max(0,lastKm-4);}else if(oE&&lastKm>12)ic=Math.max(0,lastKm-10);
  }
  var cK=Math.max(0,lastKm-ic),st2=pts.length-2,r5=function(x){return Math.round(x/5)*5;};
  var v1=!pol?Math.max(125,r5(125+Math.max(0,cK-1)*13.9+ic*33+Math.max(0,lastMin-2.5)*3.6+st2*15)):Math.max(110,r5(110+Math.max(0,cK-0.5)*11.5+ic*33+Math.max(0,lastMin-1.5)*5.7+st2*10));
  var v2=!pol?Math.max(145,r5(145+Math.max(0,cK-1)*15+ic*38+Math.max(0,lastMin-2)*3.5+st2*18)):Math.max(125,r5(125+Math.max(0,cK-0.5)*13+ic*38+Math.max(0,lastMin-1.5)*6.4+st2*15));
  var v3=Math.max(195,r5(195+Math.max(0,cK-1)*18+ic*44+Math.max(0,lastMin-2)*8+st2*20)),v4=Math.max(135,r5(v1*1.2)),arr=[v1,v2,v3,v4];var _isKB=ok.some(function(x){var la=Number(x.lat||0),lo=Number(x.lon||0),tx=(x.txt||'').toLowerCase();return (la>56.465&&la<56.500&&lo>60.305&&lo<60.365)||tx.includes('косой брод')||tx.includes('кособрод')||tx.includes('kosoy brod');});if(_isKB&&lastKm>5){v1=Math.max(250,r5(v1*0.70));v2=Math.max(290,r5(v2*0.71));v3=Math.max(380,r5(v3*0.75));v4=Math.max(135,r5(v1*1.2));arr=[v1,v2,v3,v4];}
  [1,2,3,4].forEach(function(k,i){var v=(window._srvFares&&window._srvFares[String(k)])?Number(window._srvFares[String(k)]):arr[i],b=el('p'+k);if(b)b.textContent=v+' ₽';if(k===(tar||1))lastP=v;});if(lastKm>0&&st&&!actId)st.textContent='Маршрут: '+lastKm+' км (~'+lastMin+' мин) · '+lastP+' ₽';var pl=el('cPinLbl');if(pl&&!actId&&pinIdx>0&&lastKm>0)pl.textContent=(pinIdx===pts.length-1?'🔴 Куда едем':'🟡 Остановка')+' · '+lastP+' ₽';
}

async function _old_findAdr(i,keepTxt){
  var inp=el('in'+i),q=(inp?inp.value:(pts[i]?pts[i].txt:'')).trim();if(!q)return;if(st&&!actId)st.textContent='🔍 Ищу...';var ql=q.toLowerCase().replace(/ё/g,'е'),p0=pts[0]||{},fr=(p0.txt||'').toLowerCase();var anyPol=pts.some(function(x){return x&&((x.txt||'').toLowerCase().includes('полевск')||(x.lat>1&&x.lat<56.55));});
  var polLoc=/зелен|ялунин|березов|черемуш|красн\S*\s*горк|станцион|косой|мраморск|курганов|полднев|зюзел|раскуих|северск|южн/.test(ql);
  var ct=(polLoc||anyPol||fr.includes('полевск')||(typeof cLat!=='undefined'&&cLat>1&&cLat<56.55))?'Полевской':'Екатеринбург',altPol=(ct!=='Полевской');
  async function gs(qry,raw){
    try{
  var r=await fetch('https://geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&results=1&ll=60.18,56.44&spn=0.9,0.9&geocode='+encodeURIComponent(qry));
      var j=await r.json(),fm=j.response.GeoObjectCollection.featureMember;
      if(fm&&fm.length){
        var g=fm[0].GeoObject,md=(g.metaDataProperty&&g.metaDataProperty.GeocoderMetaData)||{},kd=md.kind||'',pr=md.precision||'';if(!raw&&qry.includes(',')&&(kd==='locality'||(/\d/.test(qry.split(',').slice(1).join(','))&&pr!=='exact')))return null;var ps=g.Point.pos.split(' ');return {lat:parseFloat(ps[1]),lon:parseFloat(ps[0]),nm:g.name||qry};
      }
    }catch(e){}return null;
  }
  var hasCity=q.toLowerCase().includes('полевск')||q.toLowerCase().includes('екатеринбург');var it=hasCity?await gs(q):(await gs(ct+', '+q)||await gs((altPol?'Полевской':'Екатеринбург')+', '+q)||await gs(q,1));
  if(it){
    var nm=it.nm||q;pts[i].lat=it.lat;pts[i].lon=it.lon;pts[i].ok=!actId;window.kbLockUntil=Date.now()+700;
    if(!keepTxt||document.activeElement!==el('in'+i))pts[i].txt=nm;cLat=pts[i].lat;cLon=pts[i].lon;if(typeof saveLp==='function')saveLp(cLat,cLon);
    setPinIdx(i);renderPts();draw();await calc();
  }else if(st)st.textContent='Адрес не найден';
}

async function _old_revGeo(i){
  if(Date.now()<(window.kbLockUntil||0))return;
  var p=pts[i];if(!p||!p.lat)return;
  var nm='';
  try{
    var r1=await fetch('https://geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+p.lon+','+p.lat,{signal:AbortSignal.timeout(2000)});
    if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length)nm=fm[0].GeoObject.name;}
  }catch(e){}
  if(!nm){
    try{
      var r2=await fetch('https://nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon,{signal:AbortSignal.timeout(2500)});var j2=await r2.json();if(j2&&j2.address){var rd=j2.address.road||'',hn=j2.address.house_number||'';nm=(rd+(hn?', '+hn:''))||'Точка на карте';}
    }catch(e){}
  }
  if(nm){p.txt=nm;renderPts();draw();calc();if(i===0)setPinIdx(1);}
}

window._srvFares = null;
async function calc(){
  var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});
  if(ok.length<2){window._srvFares=null;updPrices();return;}
  try{
    var res=await apiPost({act:'route',pts:ok.map(function(p){return {lat:p.lat,lon:p.lon,txt:p.txt||''};})});
    if(res&&res.ok&&Number(res.km)>0){
      lastKm=Math.round(Number(res.km)*10)/10;
      lastMin=Math.max(1,Math.round(Number(res.min)||Math.round(lastKm*2)));
      window._srvFares=res.fares||null;
      updPrices();
      return;
    }
  }catch(e){}
  var dSum=0;
  for(var k=0;k<ok.length-1;k++) dSum+=distM(ok[k].lat,ok[k].lon,ok[k+1].lat,ok[k+1].lon);
  lastKm=Math.max(0.5,Math.round((dSum/1000)*12.5)/10);
  lastMin=Math.max(2,Math.round(lastKm*2));
  window._srvFares=null;
  updPrices();
}

function setPinIdx(i){
  var cp=el('cPin');if(cp)cp.style.display=actId?'none':'flex';pinIdx=i;var lb=el('cPinLbl');if(!lb)return;
  var last=pts.length-1;
  lb.textContent=i===0?'🟢 Подача сюда':((i===last?'🔴 Куда едем':'🟡 Остановка')+(lastKm>0&&!actId?' · '+lastP+' ₽':''));lb.style.background=i===0?'#ffea00':(i===last?'#fee2e2':'#fef3c7');
}
function onPinMove(){
  if(actId)return;
  if(pinIdx===0&&pts[0]&&pts[0].ok&&pts.length>1)setPinIdx(pts.length-1);
  var p=pts[pinIdx];if(!p)return;
  p.lat=cLat;p.lon=cLon;revGeo(pinIdx);
}

function distM(la1,lo1,la2,lo2){
  if(!la1||!lo1||!la2||!lo2)return 0;
  var R=6371000,d1=(la2-la1)*Math.PI/180,d2=(lo2-lo1)*Math.PI/180;
  var a=Math.sin(d1/2)*Math.sin(d1/2)+Math.cos(la1*Math.PI/180)*Math.cos(la2*Math.PI/180)*Math.sin(d2/2)*Math.sin(d2/2);
  return R*2*Math.atan2(Math.sqrt(a),Math.sqrt(1-a));
}
function canPressOut(r){
  try{
    var lg=JSON.parse(localStorage.getItem('ns_last_gps')||'null');
    if(!lg||!lg.lat||!lg.lon||!r.lat1||!r.lon1)return true;
    return distM(lg.lat,lg.lon,Number(r.lat1),Number(r.lon1))<=300;
  }catch(e){return true;}
}

function calcWaitInfo(t0,tc){
  var s0=Number(t0)||Math.floor(Date.now()/1000),elap=Math.max(0,Math.floor(Date.now()/1000)-s0);
  var freeSec=(tc==='comfort'||tc==='comfort_plus')?180:120;var rate=(tc==='comfort_plus')?7:((tc==='comfort'||tc==='delivery'||tc==='courier')?6:5);
  var pFee=elap>freeSec?Math.floor((elap-freeSec)*rate/60):0;
  return {elap:elap,freeSec:freeSec,rate:rate,paidMins:Math.ceil(pFee/rate),fee:pFee};
}
function stopWaitTimer(){if(_wTmr){clearInterval(_wTmr);_wTmr=null;}var wb=el('waitBox');if(wb)/* keep waitBox */;}
function startWaitTimer(t0,tc){
  stopWaitTimer();var wb=el('waitBox');if(!wb)return;wb.style.display='block';
  if(!Number(t0||0)){wb.innerHTML='⏳ Водитель подъезжает к точке подачи<br>(ожидание запустится при подъезде ближе 200 м)';return;}
  var tick=function(){
    var inf=calcWaitInfo(t0,tc),m=Math.floor(inf.elap/60),sc=inf.elap%60,ts=m+':'+(sc<10?'0':'')+sc;
    if(inf.elap<inf.freeSec){
      var rem=inf.freeSec-inf.elap,rm=Math.floor(rem/60),rs=rem%60;
      wb.innerHTML='⏳ Бесплатное ожидание: '+rm+':'+(rs<10?'0':'')+rs+'<br>(далее '+inf.rate+' ₽/мин)';
    }else{
      wb.innerHTML='⏳ Платное ожидание: '+ts+'<br>(+'+inf.fee+' ₽ · '+inf.rate+' ₽/мин)';
    }
  };
  tick();_wTmr=setInterval(tick,1000);
}

function loadRide(){try{var r=JSON.parse(localStorage.getItem('ns_ride')||'null');return r&&r.oid?r:null;}catch(e){return null;}}function saveRide(r){try{if(r)localStorage.setItem('ns_ride',JSON.stringify(r));else localStorage.removeItem('ns_ride');}catch(e){}}

function clearRideUI(){
  try{ var _fin=loadRide(), _p10=_getPaxPhone().slice(-10); if(_fin && _fin.oid && _fin.st && _fin.st!=='search' && _p10.length===10){ var _k='ns_my_trips_'+_p10, _arr=JSON.parse(localStorage.getItem(_k)||'[]'); if(!_arr.some(function(x){return String(x.oid)===String(_fin.oid);})){ _arr.unshift({oid:_fin.oid, fr:_fin.fr||'', to:_fin.to||'', tar:_fin.tn||'', fare:Number(_fin.p||0), km:Number(_fin.km||0), st:'done', ts:new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})}); localStorage.setItem(_k, JSON.stringify(_arr.slice(0,30))); } } }catch(e){}
  saveRide(null);actId=null;
  if(pollTmr){clearInterval(pollTmr);pollTmr=null;}
  stopWaitTimer();
  var cp=el('cPin');if(cp)cp.style.display='flex';var tr=el('tarRow');if(tr)tr.style.display='flex';var ob=el('obtn');if(ob)ob.style.display='block';var bg=el('actPrc');if(bg)bg.style.display='none';var cb=el('cancBtn');if(cb)cb.style.display='none';var dc=el('drvCard');if(dc)dc.style.display='none';var outB=el('outBtn');if(outB){outB.style.display='none';outB.disabled=false;outB.style.opacity='1';outB.textContent='👋 Выхожу';}var rcb=el('rideCancBtn');if(rcb)rcb.style.display='none';pts=[{lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''}];
  lastKm=0;lastMin=0;setPinIdx(0);updPrices();renderPts();draw();
  if(st)st.textContent='Укажите адреса маршрута';
}

function paintRide(r){
  if(!r){clearRideUI();return;}
  actId=String(r.oid);
  if(pts.length>=2&&!pts[0].txt&&r.fr){
    pts[0].txt=r.fr;pts[0].lat=r.lat1||0;pts[0].lon=r.lon1||0;
    pts[pts.length-1].txt=r.to;pts[pts.length-1].lat=r.lat2||0;pts[pts.length-1].lon=r.lon2||0;
    renderPts();
  }
  var cp=el('cPin');if(cp)cp.style.display='none';var tr=el('tarRow');if(tr)tr.style.display='none';var ob=el('obtn');if(ob)ob.style.display='none';var bg=el('actPrc');if(bg){bg.textContent='🚘 '+(r.tn||'Эконом')+(r.p?' · '+r.p+' ₽':'');bg.style.display='block';}var outB=el('outBtn');
  if(outB){
    if(r.st==='arr'){outB.style.display='block';outB.disabled=false;outB.style.opacity='1';outB.style.pointerEvents='auto';if(!r.outSent)outB.textContent='👋 Выхожу';}else outB.style.display='none';
  }
  var rcb=el('rideCancBtn');if(rcb)rcb.style.display=(r.st==='acc'||r.st==='arr')?'block':'none';if(r.st==='search'){
    stopWaitTimer();
    var dc=el('drvCard');if(dc)dc.style.display='none';var cb=el('cancBtn');if(cb)cb.style.display='block';if(st)st.textContent='🔍 Ищем свободную машину...';
    return;
  }
  var cb=el('cancBtn');if(cb)cb.style.display='none';var dc=el('drvCard');if(dc)dc.style.display='block';var dcar=el('drvCar');if(dcar)dcar.textContent=r.car||'Назначен автомобиль';var dinfo=el('drvInfo');if(dinfo){var sub=r.st==='riding'?'В пути':(r.st==='arr'?'Ожидает':'Едет к вам');dinfo.textContent=(r.dn||'Водитель')+' · '+sub;
  }
  var dtel=el('drvTel');
  if(dtel){
    if(r.dp){dtel.href='tel:+'+String(r.dp).replace(/\D/g,'');dtel.style.display='inline-block';}else dtel.style.display='none';
  }
  if(r.st==='acc'){stopWaitTimer();if(st)st.textContent='🚘 Водитель едет к вам';}else if(r.st==='arr'){if(st)st.textContent='📍 Водитель на месте';startWaitTimer(Number(r.wait_t0||0),r.tc||'econom');}else if(r.st==='riding'){stopWaitTimer();if(st)st.textContent='🛣 Вы в пути'+(r.p?' · '+r.p+' ₽':'');}
}

async function apiPost(pl){
  var r=await fetch('/api_post',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(pl),signal:AbortSignal.timeout(10000)});if(!r.ok)throw new Error('HTTP '+r.status);
  return await r.json();
}

async function pollRide(){
  var r=loadRide();if(!r)return;
  try{
    var res=await fetch('/api_feed?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(5000)});
    if(!res.ok)return;
    var j=await res.json(),oid=String(r.oid);
    var act=(j.active||[]).find(function(x){return String(x.oid)===oid;});
    var opn=(j.open||[]).find(function(x){return String(x.oid)===oid;});
    if(act){
      var mp={taken:'acc',arrived:'arr',riding:'riding'},nst=mp[act.st]||act.st;if(nst==='done'||nst==='canc'){clearRideUI();return;}r.st=nst;r.dn=act.dn||'';r.dp=act.dp||'';r.car=act.car||'';
      if(act.p)r.p=act.p;r.stop_wait_t0=act.stop_wait_t0||0;r.stop_wait_s=act.stop_wait_s||0;
      if(act.wait_t0)r.wait_t0=act.wait_t0;
      saveRide(r);paintRide(r);
    }else if(opn){
      r.st='search';saveRide(r);paintRide(r);
    }else{
      clearRideUI();
    }
  }catch(e){}
}
function startPoll(){if(!pollTmr)pollTmr=setInterval(pollRide,2000);}


window._oldSendChat = async function(preset){
  var inp = document.getElementById('chatInp');
  var txt = String(preset || (inp && inp.value) || '').trim();
  var oid = Number((typeof curOid!=='undefined'&&curOid) || (typeof rideOid!=='undefined'&&rideOid) || window.curOid || 0);
  if(!oid){
    try{ var r0 = JSON.parse(localStorage.getItem('ns_ride')||'{}'); oid = Number(r0.oid||r0.id||0); }catch(e){}
  }
  if(!txt || !oid) return;
  if(!preset && inp) inp.value = '';
  try{
    await apiPost({act:'chat_send', oid:oid, sender:'pax', text:txt});
    if(typeof pollPaxWebChat === 'function') await pollPaxWebChat(oid);
  }catch(e){}
};


window._oldSendChat2=async function(p){var i=document.getElementById('chatInp'),t=String(p||(i&&i.value)||'').trim(),o=Number((typeof curOid!=='undefined'&&curOid)||(typeof rideOid!=='undefined'&&rideOid)||window.curOid||0);if(!o){try{var r=JSON.parse(localStorage.getItem('ns_ride')||'{}');o=Number(r.oid||r.id||0);}catch(e){}}if(!t||!o)return;if(!p&&i)i.value='';try{await apiPost({act:'chat_send',oid:o,sender:'pax',text:t});if(typeof pollPaxWebChat==='function')await pollPaxWebChat(o);}catch(e){}};
async function sendOrder(){
  var _authPh=(localStorage.getItem('ns_ph')||'').replace(/\D/g,'');if(_authPh.length<10){var _st0=document.getElementById('st');if(_st0)_st0.textContent='Сначала войдите по номеру телефона';if(typeof openCab==='function')openCab();return;}
  if(loadRide())return;
  for(var idx=0;idx<pts.length;idx++){
    var inp=el('in'+idx),val=(inp?inp.value:(pts[idx]?pts[idx].txt:'')).trim();
    if(val&&(!pts[idx].lat||pts[idx].txt!==val)){pts[idx].txt=val;await findAdr(idx);}
  }
  var ph=(localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}var ok=pts.filter(function(p){return p&&(p.txt||(p.lat&&p.lon));}).map(function(p){if(!p.txt)p.txt='Точка на карте';return p;});if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}
  var oid=Date.now()%90000+10000,tIdx=(Number(tar)||1)||1;
  var tc=(['econom','comfort','comfort_plus','delivery'][tIdx-1])||'econom';var tn=(['Эконом','Комфорт','Комфорт+','Доставка'][tIdx-1])||'Эконом';
  var pr=Number(lastP)||0,km=Number(lastKm)||0,mn=Number(lastMin)||0;
  var fr=ok[0].txt,to=ok.slice(1).map(function(x){return x.txt;}).join(' -> ');var r={oid:oid,st:'search',fr:fr,to:to,p:pr,km:km,tc:tc,tn:tn,ph:ph,lat1:ok[0].lat||0,lon1:ok[0].lon||0,lat2:ok[ok.length-1].lat||0,lon2:ok[ok.length-1].lon||0};
  saveRide(r);paintRide(r);startPoll();
  try{
    await apiPost({act:'new',oid:oid,fr:fr,to:to,lat1:r.lat1,lon1:r.lon1,lat2:r.lat2,lon2:r.lon2,p:pr,pkm:pr,km:km,min:mn,tc:tc,tn:tn,ph:ph});
    setTimeout(pollRide,400);
  }catch(e){if(st)st.textContent='⚠️ Не ушло: '+(e.message||e);}
}

async function cancelOrder(){
  var r=loadRide();if(!r)return;
  if(!confirm('Отменить заказ?'))return;
  var oid=r.oid;clearRideUI();
  try{await apiPost({act:'canc',oid:oid});}catch(e){}
}
async function sendOut(){
  var r=loadRide();if(!r||r.st!=='arr')return;
  r.outSent=true;saveRide(r);
  var outB=el('outBtn');if(outB){outB.disabled=false;outB.textContent='✅ Водитель уведомлён';}try{await apiPost({act:'out',oid:r.oid});}catch(e){}
}

function syncAuthPhone(){var sv=localStorage.getItem('ns_ph')||'',cb=el('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function _old_openCab(){
  var bg=el('cabBg'),pn=el('cabPane');if(bg)bg.style.display='block';if(pn)setTimeout(function(){pn.style.transform='translateX(0)';},10);var sv=localStorage.getItem('ns_ph')||'',lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(sv){el('cabPh').value=sv;if(lr)lr.style.display='none';if(lo)lo.style.display='block';var cch=JSON.parse(localStorage.getItem('ns_cab')||'null');if(cch&&cch.data)renderCab(cch.data);loadCab();}else{if(lr)lr.style.display='flex';if(lo)lo.style.display='none';}
}
function closeCab(){var bg=el('cabBg'),pn=el('cabPane');if(pn)pn.style.transform='translateX(-105%)';setTimeout(function(){if(bg)bg.style.display='none';},220);syncAuthPhone();}
function renderCab(cb){
  if(!cb)return;
  var d10=(localStorage.getItem('ns_ph')||'').replace(/\D/g,'').slice(-10);localStorage.setItem('ns_cab',JSON.stringify({d10:d10,data:cb}));var lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(lr)lr.style.display='none';if(lo)lo.style.display='block';var b=el('cabBody');if(!b)return;b.innerHTML='';var phf=d10.length>=10?'+7 ('+d10.slice(-10,-7)+') '+d10.slice(-7,-4)+'-'+d10.slice(-4,-2)+'-'+d10.slice(-2):d10;var hdr=document.createElement('div');hdr.style.cssText='padding:8px 10px;margin-bottom:8px;background:#f5f6f8;border-radius:8px;font-size:13px;font-weight:600;';hdr.textContent='📱 '+phf;b.appendChild(hdr);
  if(cb.d){
    var dv=document.createElement('div');dv.style.cssText='background:#111827;color:#fff;padding:10px;border-radius:12px;margin-bottom:8px;font-size:12px';dv.innerHTML='<b>🚘 Водитель: '+(cb.d.n||'')+'</b><div style="color:#d1d5db;margin-top:3px">'+(cb.d.y||'')+': '+(cb.d.ok||0)+' поездок · '+(cb.d.s||0)+' ₽ · '+(cb.d.km||0)+' км</div>';
    b.appendChild(dv);
  }
  if(cb.p&&cb.p.length){
    cb.p.forEach(function(tr){
      var row=document.createElement('div');row.style.cssText='border-bottom:1px solid #eee;padding:6px 0;font-size:13px';row.innerHTML='<div><b>Заказ #'+(tr[0]||'')+'</b> · '+(tr[3]||'')+(tr[5]?' · 📏 '+tr[5]+' км':'')+'</div><div style="color:#555">'+(tr[1]||'')+' → '+(tr[2]||'')+'</div>';var btn=document.createElement('button');btn.type='button';btn.style.cssText='margin-top:6px;padding:5px 10px;border-radius:8px;border:1px solid #eab308;background:#fef9c3;font-weight:700;font-size:12px;';btn.textContent='🔁 Повторить';btn.addEventListener('click',function(){closeCab();pts=[{lat:0,lon:0,txt:tr[1]||''},{lat:0,lon:0,txt:tr[2]||''}];renderPts();if(pts[0].txt)findAdr(0,1);if(pts[1].txt)findAdr(1,1);});
      row.appendChild(btn);b.appendChild(row);
    });
  }else if(!cb.d){
    var emp=document.createElement('div');emp.style.cssText='color:#777;font-size:13px';emp.textContent='История поездок пока пуста';b.appendChild(emp);
  }
}
async function loadCab(){if(typeof openOtpModal==="function"){openOtpModal();return;}
  var elPh=el('cabPh'),ph=(elPh?elPh.value:(localStorage.getItem('ns_ph')||'')).trim(),d10=ph.replace(/\D/g,'').slice(-10);
  if(d10.length<10)return;
  localStorage.setItem('ns_ph',ph);syncAuthPhone();var lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(lr)lr.style.display='none';if(lo)lo.style.display='block';var b=el('cabBody');
  try{
    var res=await apiPost({act:'cab',ph:ph});
    if(res&&res.cab){renderCab(res.cab);return;}
  }catch(e){}
  if(b&&!b.querySelector('b'))b.innerHTML='История поездок пока пуста';
}
function logoutCab(){try{localStorage.removeItem('ns_ph');}catch(e){}localStorage.removeItem('ns_ph');localStorage.removeItem('ns_cab');var lr=el('cabLoginRow'),lo=el('cabLogoutBtn');if(lr)lr.style.display='flex';if(lo)lo.style.display='none';var b=el('cabBody');if(b)b.textContent='Введите номер телефона для просмотра истории поездок.';var ci=el('cabPh');if(ci)ci.value='+7';syncAuthPhone();}

async function updFleet(){return;return;
  try{
    var r=await fetch('/roster?t='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(8000)});
    if(!r.ok)return;
    var j=await r.json(),l=j.drivers||[],seenD={};
    var cnt=l.filter(function(d){if(Number(d.on_line)!==1)return false;var k=String(d.ph||d.phone||d.code||'').replace(/\D/g,'').slice(-10)||String(d.code);if(seenD[k])return false;seenD[k]=1;return true;}).length;var fc=el('fcnt');if(fc)fc.textContent='· 🟢 На линии: '+cnt;
  }catch(e){}
}

renderPts();syncAuthPhone();updPrices();draw();getGps(true);updFleet();setInterval(updFleet,8000);
var initRide=loadRide();if(initRide){paintRide(initRide);startPoll();pollRide();}

var POLEV_D=[
  {re:/ялунина/i,full:'микрорайон Ялунина',lat:56.4475,lon:60.1930},
  {re:/зел[её]ный\s*бор\s*-?\s*1/i,full:'микрорайон Зелёный Бор-1',lat:56.4335,lon:60.1985},
  {re:/зел[её]ный\s*бор\s*-?\s*2/i,full:'микрорайон Зелёный Бор-2',lat:56.4285,lon:60.2010},
  {re:/зел[её]ный\s*бор/i,full:'микрорайон Зелёный Бор-1',lat:56.4335,lon:60.1985},
  {re:/бер[её]зовая\s*роща/i,full:'микрорайон Берёзовая Роща',lat:56.4530,lon:60.1890},
  {re:/чер[её]мушки/i,full:'микрорайон Черёмушки',lat:56.4420,lon:60.1750},
  {re:/южн(?:ый|ом)\s*(?:мкр\.?|микрорайон[еа]?)?|микрорайон\s*южный/i,full:'Южный микрорайон',lat:56.4215,lon:60.1825},
  {re:/(?:второй|2-?й?|2)\s*(?:мкр\.?|микрорайон[еа]?)|микрорайон\s*(?:второй|2-?й?|2)/i,full:'2-й микрорайон',lat:56.4275,lon:60.1865}
];
function _normQ(raw){
  var q=_expandLocalSlang(raw).trim().replace(/\bмкр\.?\s*/gi,'микрорайон ').replace(/\bмаркса\b/gi,'улица Карла Маркса'),fb=null;
  for(var d=0;d<POLEV_D.length;d++){if(POLEV_D[d].re.test(q)){q=q.replace(POLEV_D[d].re,POLEV_D[d].full);fb=POLEV_D[d];break;}}
  q=q.replace(/([а-яё])\s+(\d+[а-яё\/\-]*)$/i,'$1, $2');
  if(!/полевской/i.test(q))q='Полевской, '+q;
  return {q:q,fb:fb};
}
async function findAdr(i, silent){
  var inp=document.getElementById('in'+i),raw=(inp?inp.value:(pts[i]?pts[i].txt:'')).trim();if(!raw)return;
  var stEl=document.getElementById('st');if(stEl&&!silent)stEl.textContent='⏳ Ищем адрес...';
  var b=_normQ(raw),lat=0,lon=0,lbl='';
  try{
    var ry=await fetch('https://geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&results=3&bbox=59.95,56.35~60.35,56.55&geocode='+encodeURIComponent(b.q),{signal:AbortSignal.timeout(4500)});
    if(ry.ok){var jy=await ry.json(),fm=jy.response.GeoObjectCollection.featureMember||[];if(fm.length){var go=fm[0].GeoObject,pos=(go.Point.pos||'').split(' ');if(pos.length===2){lon=parseFloat(pos[0]);lat=parseFloat(pos[1]);var gn=(go.name||'').replace(/^,\s*/,'').trim(),gd=(go.description||'').split(',')[0].trim();lbl=(gn&&!/[а-яё]{3,}/i.test(gn)&&gd&&!/полевской|свердловская/i.test(gd))?(gd+', '+gn):(gn||raw);}}}
  }catch(e){}
  if(!lat){
    try{
      var r1=await fetch('https://photon.komoot.io/api/?limit=5&lat=56.44&lon=60.18&q='+encodeURIComponent(b.q),{signal:AbortSignal.timeout(4500)});
      if(r1.ok){var j1=await r1.json(),ft=j1.features||[];for(var k=0;k<ft.length;k++){var g=ft[k].geometry&&ft[k].geometry.coordinates,pr=ft[k].properties||{};if(g&&g.length===2&&g[1]>56.35&&g[1]<56.55&&g[0]>59.95&&g[0]<60.35){lon=g[0];lat=g[1];var sN=pr.street||pr.district||pr.locality||pr.name||'',hN=pr.housenumber||'';lbl=(sN&&hN&&sN!==hN)?(sN+', '+hN):(sN||raw);break;}}}
    }catch(e){}
  }
  if(!lat){
    try{
      var r2=await fetch('https://nominatim.openstreetmap.org/search?format=json&addressdetails=1&limit=3&q='+encodeURIComponent(b.q),{headers:{'Accept-Language':'ru'},signal:AbortSignal.timeout(4500)});
      if(r2.ok){var j2=await r2.json();if(j2&&j2.length){lat=parseFloat(j2[0].lat);lon=parseFloat(j2[0].lon);var ad=j2[0].address||{},sA=ad.road||ad.suburb||ad.quarter||ad.neighbourhood||'',hA=ad.house_number||'';lbl=(sA&&hA)?(sA+', '+hA):(sA||raw);}}
    }catch(e){}
  }
  if(!lat&&b.fb){lat=b.fb.lat;lon=b.fb.lon;lbl=raw;}
  if(lat&&lon){
    window.kbLockUntil=Date.now()+3000;pts[i].lat=lat;pts[i].lon=lon;pts[i].at=1;pts[i].ok=true;
    if(!silent)pts[i].txt=lbl||raw;
    if(stEl)stEl.textContent='Укажите адреса маршрута';
    setPinIdx((i===0&&pts[1]&&!pts[1].lat)?1:i);renderPts();cLat=lat;cLon=lon;z=16;if(typeof saveLp==='function')saveLp(cLat,cLon);
    if(typeof map!=='undefined'&&map&&typeof map.setCenter==='function')map.setCenter([lat,lon],17);
    draw();if(typeof calc==='function')calc();if(typeof updPrices==='function')updPrices();saveIp(lat,lon);
  }else if(stEl&&!silent)stEl.textContent='Адрес не найден';
}
async function revGeo(i){
  if(Date.now()<(window.kbLockUntil||0))return;
  var p=pts[i];if(!p||!p.lat)return;
  draw();
  var nm='',stF='';
  try{
    var ry=await fetch('https://geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&results=4&geocode='+p.lon+','+p.lat,{signal:AbortSignal.timeout(4500)});
    if(ry.ok){var jy=await ry.json(),fm=jy.response.GeoObjectCollection.featureMember||[];for(var k=0;k<fm.length;k++){var go=fm[k].GeoObject,gn=(go.name||'').replace(/^,\s*/,'').trim();var comps=(go.metaDataProperty&&go.metaDataProperty.GeocoderMetaData&&go.metaDataProperty.GeocoderMetaData.Address&&go.metaDataProperty.GeocoderMetaData.Address.Components)||[];var distN='',houseN='';for(var c=0;c<comps.length;c++){if(comps[c].kind==='district'||comps[c].kind==='street')distN=comps[c].name;if(comps[c].kind==='house')houseN=comps[c].name;}if(!distN&&p.lat>56.444&&p.lat<56.451&&p.lon>60.188&&p.lon<60.198)distN='микрорайон Ялунина';if(distN&&houseN){nm=distN+', '+houseN;break;}if(!nm&&gn)nm=gn;if(/[а-яё]{3,}/i.test(gn)&&!/полевской|свердловская/i.test(gn)){nm=gn;break;}}if(nm&&!/[а-яё]{3,}/i.test(nm)&&p.lat>56.444&&p.lat<56.451&&p.lon>60.188&&p.lon<60.198)nm='микрорайон Ялунина, '+nm;}
  }catch(e){}
  if(!nm||!/[а-яё]{3,}/i.test(nm)){
    try{
      var r1=await fetch('https://photon.komoot.io/reverse?lat='+p.lat+'&lon='+p.lon,{signal:AbortSignal.timeout(4500)});
      if(r1.ok){var j1=await r1.json(),ft=j1.features||[];if(ft.length){var pr=ft[0].properties||{},sN=pr.street||pr.district||pr.locality||pr.name||'',hN=pr.housenumber||'';nm=(sN&&hN&&sN!==hN)?(sN+', '+hN):(sN||hN||nm);}}
    }catch(e){}
  }
  if(!nm||!/[а-яё]{3,}/i.test(nm)){
    try{
      var r2=await fetch('https://nominatim.openstreetmap.org/reverse?format=json&addressdetails=1&lat='+p.lat+'&lon='+p.lon,{headers:{'Accept-Language':'ru'},signal:AbortSignal.timeout(4500)});
      if(r2.ok){var j2=await r2.json(),ad=j2.address||{},sA=ad.road||ad.suburb||ad.quarter||ad.neighbourhood||ad.village||'',hA=ad.house_number||'';if(sA&&hA)nm=sA+', '+hA;else if(sA)nm=sA;}
    }catch(e){}
  }
  if(nm){
    pts[i].txt=nm;pts[i].at=1;
    if(i===0&&pts[1]&&!pts[1].lat&&typeof setPinIdx==='function')setPinIdx(1);
    renderPts();draw();if(typeof calc==='function')calc();if(typeof updPrices==='function')updPrices();saveIp(p.lat,p.lon);
  }
}


// === ЧИСТЫЙ КАБИНЕТ ПАССАЖИРА (С НУЛЯ) ===
function _getPaxPhone(){
  var p = localStorage.getItem('ns_ph') || '';
  if(!p){ try{ var u = JSON.parse(localStorage.getItem('ns_user')||'null'); if(u && u.ph) p = u.ph; }catch(e){} }
  return String(p || '').replace(/\D+/g, '');
}
function _escH(s){
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
function _fmtRuPhone(val){
  var d = String(val||'').replace(/\D+/g, '');
  if(!d) return '+7 ';
  if(d[0] === '8') d = '7' + d.slice(1);
  if(d[0] !== '7') d = '7' + d;
  d = d.slice(0, 11);
  var out = '+7';
  if(d.length > 1) out += ' (' + d.slice(1, 4);
  if(d.length >= 4) out += ') ' + d.slice(4, 7);
  if(d.length >= 7) out += '-' + d.slice(7, 9);
  if(d.length >= 9) out += '-' + d.slice(9, 11);
  return out;
}
function openCab(){
  var ov = document.getElementById('paxCabModal');
  if(!ov){
    ov = document.createElement('div');
    ov.id = 'paxCabModal';
    ov.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:9999;display:flex;justify-content:flex-start;';
    ov.onclick = function(e){ if(e.target === ov) ov.style.display = 'none'; };
    document.body.appendChild(ov);
  }
  ov.style.display = 'flex';
  var ph = _getPaxPhone();
  if(ph.length < 10){
    ov.innerHTML = '<div style="background:#fff;width:86%;max-width:360px;height:100%;padding:20px 16px;box-sizing:border-box;box-shadow:4px 0 24px rgba(0,0,0,.22);display:flex;flex-direction:column;">'
      + '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;"><b style="font-size:18px;">👤 Кабинет</b><button type="button" onclick="document.getElementById(\'paxCabModal\').style.display=\'none\'" style="border:none;background:#f3f4f6;border-radius:50%;width:32px;height:32px;font-size:16px;">✕</button></div>'
      + '<div style="font-size:13px;color:#4b5563;margin-bottom:10px;">Введите номер телефона для просмотра истории и статистики:</div>'
      + '<input id="paxCabPhInp" type="tel" value="+7 " oninput="this.value=_fmtRuPhone(this.value)" style="width:100%;padding:12px;border:1px solid #d1d5db;border-radius:12px;font-size:16px;font-weight:600;box-sizing:border-box;margin-bottom:12px;">'
      + '<button type="button" onclick="savePaxCabPh()" style="width:100%;padding:13px;border:none;border-radius:12px;background:#facc15;font-weight:700;font-size:16px;">Войти</button>'
      + '</div>';
    setTimeout(function(){ var el=document.getElementById('paxCabPhInp'); if(el){ el.focus(); el.setSelectionRange(el.value.length, el.value.length); } }, 50);
    return;
  }
  ov.innerHTML = '<div style="background:#fff;width:86%;max-width:360px;height:100%;padding:24px 16px;box-sizing:border-box;box-shadow:4px 0 24px rgba(0,0,0,.22);">⏳ Загружаем историю...</div>';
  sendCab();
}
function savePaxCabPh(){if(typeof openOtpModal==="function"){openOtpModal();return;}
  var v = (document.getElementById('paxCabPhInp').value || '').replace(/\D+/g, '');
  if(v.length < 11){ alert('Введите полный 10-значный номер после +7'); return; }
  localStorage.setItem('ns_ph', v);
  openCab();
}
function logoutPaxCab(){
  localStorage.removeItem('ns_ph');
  openCab();
}
async function sendCab(){
  var ph = _getPaxPhone();
  if(ph.length < 10) return;
  try{
    var r = await fetch("/api_post", {
      method: 'POST',
      headers: {'Content-Type': 'text/plain;charset=UTF-8'},
      body: JSON.stringify({act: 'cab', ph: ph})
    });
    var j = await r.json();
    var ov = document.getElementById('paxCabModal');
    if(!ov || ov.style.display === 'none') return;
    var rawP = (j && j.cab && Array.isArray(j.cab.p)) ? j.cab.p : [];var locP = []; if(rawP.length === 0){ try{ localStorage.removeItem('ns_my_trips_' + ph.slice(-10)); }catch(e){} }var seenOid = {}, merged = [];rawP.forEach(function(tr){ var id=String(tr[0]||''); if(id && !seenOid[id]){ seenOid[id]=1; merged.push({oid:tr[0], fr:tr[1]||'', to:tr[2]||'', tar:tr[3]||'', fare:Number(tr[4]||0), km:Number(tr[5]||0), st:'done', ts:tr[6]||''}); } });locP.forEach(function(tr){ var id=String(tr.oid||''); if(id && !seenOid[id]){ seenOid[id]=1; merged.unshift(tr); } });var cnt = merged.length, sum = merged.reduce(function(a,x){return a+Number(x.fare||0);},0), km = Math.round(merged.reduce(function(a,x){return a+Number(x.km||0);},0)*10)/10;j.trips = merged;
    var dispPh = j.ph || ('+7' + ph.slice(-10));
    var listHtml = '';
    if(!j.trips || !j.trips.length){
      listHtml = '<div style="text-align:center;color:#6b7280;padding:24px 0;">Поездок пока нет</div>';
    } else {
      listHtml = j.trips.map(function(t){
        var stBadge = t.st === 'done' ? '<span style="color:#16a34a;font-weight:700;">✅ Завершена</span>' : '<span style="color:#dc2626;font-weight:700;">❌ Отменена</span>';
        return '<div style="border:1px solid #e5e7eb;border-radius:12px;padding:10px;margin-bottom:8px;background:#f9fafb;">'
          + '<div style="display:flex;justify-content:space-between;font-size:11px;color:#6b7280;margin-bottom:4px;"><span>' + _escH(t.ts) + ' · #' + t.oid + '</span>' + stBadge + '</div>'
          + '<div style="font-size:13px;font-weight:600;color:#111827;">🟢 ' + _escH(t.fr) + '</div>'
          + '<div style="font-size:13px;font-weight:600;color:#111827;margin-top:2px;">🔴 ' + _escH(t.to) + '</div>'
          + '<div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px;font-size:12px;">'
          + '<span>' + _escH(t.tar) + (t.km ? ' · ' + t.km + ' км' : '') + '</span>'
          + '<b style="font-size:14px;">' + t.fare + ' ₽</b>'
          + '</div>'
          + '<button type="button" onclick="repeatTrip(' + JSON.stringify(t.fr||'') + ',' + JSON.stringify(t.to||'') + ')" style="margin-top:7px;width:100%;padding:7px;border-radius:8px;border:1px solid #eab308;background:#fef9c3;font-weight:700;font-size:12px;cursor:pointer">🔁 Повторить маршрут</button>'
          + '</div>';
      }).join('');
    }
    ov.innerHTML = '<div style="background:#fff;width:86%;max-width:360px;height:100%;display:flex;flex-direction:column;padding:18px 14px;box-sizing:border-box;box-shadow:4px 0 24px rgba(0,0,0,.22);">'
      + '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
      + '<b style="font-size:16px;">👤 ' + _escH(dispPh) + '</b>'
      + '<div style="display:flex;gap:6px;"><button type="button" onclick="logoutPaxCab()" style="border:1px solid #d1d5db;background:#fff;border-radius:10px;padding:5px 9px;font-size:12px;">Выйти</button>'
      + '<button type="button" onclick="document.getElementById(\'paxCabModal\').style.display=\'none\'" style="border:none;background:#f3f4f6;border-radius:50%;width:30px;height:30px;font-size:15px;">✕</button></div>'
      + '</div>'
      + '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;background:#fefce8;border:1px solid #fef08a;border-radius:12px;padding:9px 6px;text-align:center;margin-bottom:12px;">'
      + '<div><div style="font-size:11px;color:#713f12;">Поездок</div><b style="font-size:15px;">' + cnt + '</b></div>'
      + '<div><div style="font-size:11px;color:#713f12;">Потрачено</div><b style="font-size:15px;">' + sum + ' ₽</b></div>'
      + '<div><div style="font-size:11px;color:#713f12;">Пробег</div><b style="font-size:15px;">' + km + ' км</b></div>'
      + '</div>'
      + '<div style="overflow-y:auto;flex:1;">' + listHtml + '</div>'
      + '</div>';
  }catch(e){}
}
window.openCab = openCab;
window.sendCab = sendCab;
window.savePaxCabPh = savePaxCabPh;
window.logoutPaxCab = logoutPaxCab;
window._fmtRuPhone = _fmtRuPhone;


// === ЖИВОЙ СЧЁТЧИК СВОБОДНЫХ МАШИН ===
(function(){
  async function syncFreeFleet(){return;
    try{
      var [r1,r2]=await Promise.all([fetch('/roster?t='+Date.now(),{cache:'no-store'}),fetch('/feed?t='+Date.now(),{cache:'no-store'})]);
      if(!r1.ok)return;var j1=await r1.json(),l=j1.drivers||[],busy={};
      if(r2.ok){var j2=await r2.json();(j2.active||[]).forEach(function(o){if(o.did)busy[String(o.did)]=1;});}
      var cnt=l.filter(function(x){return Number(x.on_line)===1&&!busy[String(x.code)];}).length;
      document.querySelectorAll('div,span,b').forEach(function(n){if(n.children.length===0&&/На линии:/.test(n.textContent))n.textContent='На линии: '+cnt;});
    }catch(e){}
  }
  syncFreeFleet();setInterval(syncFreeFleet,4000);
})();


(function(){
  var _lastSavedOid = 0;
  setInterval(function(){
    var r = null;
    try{ r = JSON.parse(localStorage.getItem('ns_ride') || 'null'); }catch(e){}
    if(r && r.oid && (r.st === 'done' || r.st === 'canc' || r.st === 'noshow') && Number(r.oid) !== _lastSavedOid){
      _lastSavedOid = Number(r.oid);
      var ph = _getPaxPhone();
      if(ph.length >= 10){
        fetch("/api_post", {
          method: 'POST',
          headers: {'Content-Type': 'text/plain;charset=UTF-8'},
          body: JSON.stringify({act: 'pax_save_trip', ph: ph, oid: Number(r.oid), fr: r.fr || '', to: r.to || '', tar: r.tn || '', fare: Number(r.p || 0), km: Number(r.km || 0), st: r.st})
        }).catch(function(){});
      }
    }
  }, 1500);
})();


(function(){
  setInterval(function(){
    var r = null;
    try{ r = JSON.parse(localStorage.getItem('ns_ride') || 'null'); }catch(e){}
    var wb = document.getElementById('waitBox');
    if(wb && (!r || (r.st !== 'arr' && r.st !== 'arrived'))){
      if(typeof stopWaitTimer === 'function') stopWaitTimer();
      wb.style.display = 'none';
    }
    var ob = document.getElementById('outBtn');
    if(ob && r && (r.st === 'arr' || r.st === 'arrived')){
      ob.disabled = false;
      ob.style.opacity = '1';
      ob.style.pointerEvents = 'auto';
    }
  }, 500);
})();

(function(){
  window._sugSeq = 0;
  function _distKmStr(la1, lo1, la2, lo2){
    if(!la1 || !lo1 || !la2 || !lo2) return '';
    var R = 6371, dLa = (la2-la1)*Math.PI/180, dLo = (lo2-lo1)*Math.PI/180;
    var a = Math.sin(dLa/2)*Math.sin(dLa/2) + Math.cos(la1*Math.PI/180)*Math.cos(la2*Math.PI/180)*Math.sin(dLo/2)*Math.sin(dLo/2);
    var km = R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a)) * 1.25;
    return km >= 0.1 ? (km.toFixed(1) + ' км') : '';
  }
  function _ensureSugBox(){
    var box = document.getElementById('adrSuggestBox');
    if(!box){
      box = document.createElement('div'); box.id = 'adrSuggestBox';
      box.style.cssText = 'display:none;background:#fff;border-radius:14px;box-shadow:0 8px 28px rgba(0,0,0,.18);margin-top:6px;max-height:155px;overflow-y:auto;border:1px solid #e5e7eb;position:relative;z-index:500;';
      var ptsBox = document.getElementById('pts') || (document.getElementById('in0') && document.getElementById('in0').parentNode && document.getElementById('in0').parentNode.parentNode);
      if(ptsBox && ptsBox.parentNode) ptsBox.parentNode.insertBefore(box, ptsBox.nextSibling);
      else document.body.appendChild(box);
    }
    return box;
  }
  window.closeAdrSuggest = function(){ window._sugSeq = (window._sugSeq || 0) + 1; var b = document.getElementById('adrSuggestBox'); if(b) b.style.display = 'none'; };
  window.pickAdrSuggest = function(idx){
    window._sugMuteUntil = Date.now() + 1200; clearTimeout(window._sugTm);
    if(document.activeElement && document.activeElement.blur) document.activeElement.blur();
    var item = (window._lastSugList || [])[idx]; if(!item) return;
    var i = item.i; window.kbLockUntil = Date.now() + 3000;
    pts[i].lat = item.lat; pts[i].lon = item.lon; pts[i].txt = item.title; pts[i].at = 1; pts[i].ok = true;
    closeAdrSuggest(); setPinIdx((i === 0 && pts[1] && !pts[1].lat) ? 1 : i); renderPts();
    cLat = item.lat; cLon = item.lon; z = 16;
    if(typeof saveLp === 'function') saveLp(cLat, cLon);
    draw(); if(typeof calc === 'function') calc(); if(typeof updPrices === 'function') updPrices();
  };
  window.fetchAdrSuggest = async function(i, autoPickFirst){
    var inp = document.getElementById('in' + i), raw = (inp ? inp.value : (pts[i] ? pts[i].txt : '')).trim();
    if(raw.length < 2){ closeAdrSuggest(); return; }
    var seq = ++window._sugSeq, rawClean = _expandLocalSlang(raw).replace(/\bекб\b/gi, 'Екатеринбург');
    var hasOther = /(екатеринбург|сысерт|ревд|дегтяр|арамил|кольцово|пышм|бер[её]зовск|косой\s*брод|мраморск|полднев|станционн)/i.test(rawClean);
    var b = hasOther ? {q: rawClean, fb: null} : _normQ(rawClean), items = [], seen = {};
var refLat = (pts[0] && pts[0].lat) ? pts[0].lat : cLat, refLon = (pts[0] && pts[0].lon) ? pts[0].lon : cLon;
    function addItem(title, sub, lat, lon){
      sub = String(sub || 'Полевской').replace(/Polevskoy/gi, 'Полевской').replace(/Sverdlovsk Oblast/gi, 'Свердловская область').replace(/Poldnevaya/gi, 'Полдневая').replace(/Kosoy Brod/gi, 'Косой Брод').replace(/Mramorskoye/gi, 'Мраморское');
      var key = title.toLowerCase() + '|' + sub.toLowerCase(); if(seen[key]) return; seen[key] = 1;
      items.push({i: i, title: title, sub: sub, lat: lat, lon: lon, dist: _distKmStr(refLat, refLon, lat, lon)});
    }
    try{
      var ry = await fetch('https://geocode-maps.yandex.ru/1.x/?apikey=' + YG_KEY + '&format=json&results=6&' + (hasOther ? 'bbox=59.50,56.20~61.20,57.10' : 'bbox=59.95,56.35~60.38,56.56&rspn=1') + '&geocode=' + encodeURIComponent(b.q), {signal: AbortSignal.timeout(4500)});
      if(ry.ok){ var jy = await ry.json(), fm = jy.response.GeoObjectCollection.featureMember || [];
        for(var k = 0; k < fm.length; k++){
          var go = fm[k].GeoObject, pos = (go.Point.pos || '').split(' '); if(pos.length !== 2) continue;
          var lon = parseFloat(pos[0]), lat = parseFloat(pos[1]), gn = (go.name || '').replace(/^,\s*/, '').trim(), gd = (go.description || '').trim();
          var comps = (go.metaDataProperty && go.metaDataProperty.GeocoderMetaData && go.metaDataProperty.GeocoderMetaData.Address && go.metaDataProperty.GeocoderMetaData.Address.Components) || [];
          var distN = '', houseN = '';
          for(var c = 0; c < comps.length; c++){ if(comps[c].kind === 'district' || comps[c].kind === 'street') distN = comps[c].name; if(comps[c].kind === 'house') houseN = comps[c].name; }
          addItem((distN && houseN) ? (distN + ', ' + houseN) : (gn || raw), gd, lat, lon);
        }
      }
    }catch(e){}
    if(items.length < 3){
      try{
        var r1 = await fetch('https://photon.komoot.io/api/?limit=6&lat=56.44&lon=60.18&q=' + encodeURIComponent(b.q), {signal: AbortSignal.timeout(4500)});
        if(r1.ok){ var j1 = await r1.json(), ft = j1.features || [];
          for(var k = 0; k < ft.length; k++){
            var g = ft[k].geometry && ft[k].geometry.coordinates, pr = ft[k].properties || {};
            if(g && g.length === 2 && g[1] > 56.20 && g[1] < 57.10 && g[0] > 59.50 && g[0] < 61.20){
              var sN = pr.street || pr.district || pr.locality || pr.name || '', hN = pr.housenumber || '';
              addItem((sN && hN && sN !== hN) ? (sN + ', ' + hN) : (sN || raw), pr.city || 'Полевской', g[1], g[0]);
            }
          }
        }
      }catch(e){}
    }
    if(items.length < 4){
      try{
        var nomQ = hasOther ? rawClean : ('Полевской, ' + _expandLocalSlang(rawClean));
        var nomUrl = 'https://openstreetmap.org'
          + (hasOther ? '' : '&viewbox=59.95,56.56,60.38,56.35&bounded=1')
          + '&q=' + encodeURIComponent(nomQ);
        var rn = await fetch(nomUrl, {headers: {'Accept-Language': 'ru'}, signal: AbortSignal.timeout(4000)});
        if(rn.ok){
          var jn = await rn.json();
          for(var m = 0; m < jn.length; m++){
            var itn = jn[m], ad = itn.address || {};
            var nm0 = itn.name || ad.shop || ad.amenity || ad.mall || '';
            var rd0 = ad.road || ad.suburb || ad.quarter || ad.neighbourhood || '';
            var hn0 = ad.house_number || '';
            var adrStr = (rd0 && hn0) ? (rd0 + ', ' + hn0) : (rd0 || '');
            var titleN = (nm0 && adrStr && nm0 !== rd0) ? (nm0 + ' (' + adrStr + ')') : (nm0 || adrStr || itn.display_name.split(',')[0]);
            var subN = ad.city || ad.town || ad.village || 'Полевской';
            addItem(titleN, subN, parseFloat(itn.lat), parseFloat(itn.lon));
          }
        }
      }catch(e){}
    }
    if(!items.length && b.fb) addItem(b.fb.full, 'Полевской', b.fb.lat, b.fb.lon);
    if(seq !== window._sugSeq || Date.now() < (window._sugMuteUntil || 0)) return;
    window._lastSugList = items;
    if(autoPickFirst && items.length === 1){ pickAdrSuggest(0); return; }
    var box = _ensureSugBox();
    if(!items.length){ box.innerHTML = '<div style="padding:10px 12px;color:#6b7280;font-size:13px;">Адрес не найден</div>'; box.style.display = 'block'; return; }
    box.innerHTML = items.map(function(it, idx){
      return '<div onpointerdown="event.preventDefault();pickAdrSuggest(' + idx + ')" onclick="pickAdrSuggest(' + idx + ')" style="display:flex;align-items:center;justify-content:space-between;padding:8px 12px;border-bottom:1px solid #f3f4f6;cursor:pointer;"><div style="display:flex;align-items:center;gap:10px;min-width:0;flex:1;"><span style="color:#9ca3af;font-size:16px;">📍</span><div style="min-width:0;flex:1;"><div style="font-size:14px;font-weight:600;color:#111827;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + it.title + '</div><div style="font-size:12px;color:#6b7280;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + it.sub + '</div></div></div>' + (it.dist ? '<div style="font-size:12px;color:#6b7280;margin-left:8px;white-space:nowrap;">' + it.dist + '</div>' : '') + '</div>';
    }).join('');
    box.style.display = 'block';
    var _ai = document.getElementById('in' + i); if(_ai && _ai.scrollIntoView) _ai.scrollIntoView({block: 'nearest'});
  };
  window.findAdr = function(i){ fetchAdrSuggest(i, true); };
  document.addEventListener('click', function(e){ var b = document.getElementById('adrSuggestBox'); if(b && !b.contains(e.target) && !/^in\d+$/.test((e.target && e.target.id) || '')) b.style.display = 'none'; });
})();
window.repeatTrip=function(fr,to){var m=document.getElementById("paxCabModal");if(m)m.style.display="none";pts=[{lat:0,lon:0,txt:fr||""},{lat:0,lon:0,txt:to||""}];if(typeof renderPts==="function")renderPts();if(fr&&typeof findAdr==="function")findAdr(0);if(to&&typeof findAdr==="function")setTimeout(function(){findAdr(1);},350);};

async function pollFleet(){
  try{
    var res=await fetch("/api_feed?t="+Date.now(),{cache:"no-store"});
    if(!res.ok)return;
    var j=await res.json();
    var cars=Array.isArray(j.cars)?j.cars:(Array.isArray(j.fleet)?j.fleet:[]);
    var cnt=cars.length;
    var el=document.getElementById("drvCnt")||document.getElementById("onlineCnt")||document.getElementById("lineCnt");
    if(el){el.textContent=cnt;}
    else{
      var sp=document.querySelectorAll("span,div,b");
      for(var i=0;i<sp.length;i++){
        var tx=(sp[i].textContent||"").trim();
        if(/^На линии:\s*(\.\.\.|…|\d+)$/.test(tx)){sp[i].textContent="На линии: "+cnt;break;}
      }
    }
    var r=null;try{r=JSON.parse(localStorage.getItem("ns_ride")||"null");}catch(e){}
    var act=(r&&r.oid&&Array.isArray(j.active))?j.active.find(function(x){return String(x.oid)===String(r.oid);}):null;
    if(typeof setLiveCars==="function")setLiveCars(cars,act);
    if(typeof draw==="function")draw();
  }catch(e){}
}
setInterval(pollFleet,4000);setTimeout(pollFleet,300);
