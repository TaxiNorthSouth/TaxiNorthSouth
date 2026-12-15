if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
try{if(!localStorage.getItem('ns_v259')){localStorage.removeItem('ns_ords');localStorage.setItem('ns_v259','1');}}catch(e){}
if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=110,pinIdx=0,curCabRid='';
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd',TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
var dragIdx=-1;
var typTmr=null;
var typTmr=null;
function onInp(i,el){
if(pts.at(i)){pts.at(i).ok=false;window.kbLockUntil=Date.now()+700;pts.at(i).txt=el.value;pts.at(i).manual=true;}
if(i===pts.length-1){var pb=document.getElementById('pl'+i);if(pb)pb.style.display=el.value.trim()?'inline-flex':'none';}
clearTimeout(typTmr);
if(el.value.trim().length>=4){typTmr=setTimeout(function(){if(pts.at(i))findAdr(i,true);},1600);}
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
var ph=i===0?'Откуда':(i===pts.length-1?'Куда':'Остановка '+i);
var _co0=actId?actOrds.find(function(x){return String(x.id)===String(actId);}):null;var _canEd0=!actId||(_co0&&(!_co0.st||_co0.st==='new'||_co0.st==='search'));var v=(p&&p.txt?p.txt:'').split(String.fromCharCode(34)).join(''),dis=(!_canEd0&&i===0)?'disabled':'',cc=(p&&p.ok)?'#dc2626':'#16a34a';
var stB='width:34px;min-width:34px;padding:0;display:inline-flex;align-items:center;justify-content:center;';
var plus=(!actId&&i===pts.length-1)?'<button type="button" class="sbtn" style="'+stB+'font-size:20px;font-weight:700;" onclick="addPt()">+</button>':'';
var noDel=(actId&&i===pts.length-1&&pts.length<=2);
var del=(i>0&&pts.length>2&&!noDel)?'<button type="button" class="sbtn" style="'+stB+'font-size:15px;" onclick="delPt('+i+')">✕</button>':'';
var grip=(!actId)?'<span class="sbtn" style="'+stB+'cursor:grab;touch-action:none;user-select:none;font-size:24px;line-height:1;" ontouchstart="stDrag(event,'+i+')" onmousedown="stDrag(event,'+i+')">≡</span>':'';
var dc=i===0?'#16a34a':(i===pts.length-1?'#dc2626':'#f59e0b');r.innerHTML='<span style="width:10px;height:10px;border-radius:50%;background:'+dc+';flex-shrink:0;margin:0 8px 0 4px;"></span><input id="in'+i+'" oninput="onInp('+i+',this)" onblur="onBlurPt('+i+')" onblur="onBlurPt('+i+')" onblur="onBlurPt('+i+')" onfocus="window.kbLockUntil=Date.now()+700;setPinIdx('+i+')" class="inp" style="flex:1;min-width:0;" placeholder="'+ph+'" value="'+v+'" '+dis+'>'+plus+'<button type="button" class="sbtn" style="'+stB+'color:'+cc+';font-size:16px;" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+del+grip;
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
if(ok.length>=2&&lastKm>4){var hN=ok.some(function(p){return p.lat>=56.475;}),hS=ok.some(function(p){return p.lat<=56.455;}),oP=ok.some(function(p){return p.lat>56.54||p.lat<56.39||p.lon<60.12||p.lon>60.31;}),oE=ok.some(function(p){return p.lat>56.98||p.lat<56.70||p.lon<60.35||p.lon>60.85;});if(pol){if(oP)ic=Math.max(0,lastKm-4);else if(hN&&hS)ic=4;}else if(oE&&lastKm>12)ic=Math.max(0,lastKm-10);}
var cK=Math.max(0,lastKm-ic),st2=(pts.length-2),r5=function(x){return Math.round(x/5)*5;};
var v1=!pol?Math.max(125,r5(125+Math.max(0,cK-1)*13.9+ic*33+Math.max(0,lastMin-2.5)*3.6+st2*15)):Math.max(110,r5(110+Math.max(0,cK-0.5)*11.5+ic*33+Math.max(0,lastMin-1.5)*5.7+st2*10));
var v2=!pol?Math.max(145,r5(145+Math.max(0,cK-1)*15+ic*38+Math.max(0,lastMin-2)*3.5+st2*18)):Math.max(125,r5(125+Math.max(0,cK-0.5)*13+ic*38+Math.max(0,lastMin-1.5)*6.4+st2*15));
var v3=Math.max(195,r5(195+Math.max(0,cK-1)*18+ic*44+Math.max(0,lastMin-2)*8+st2*20)),v4=Math.max(135,r5(v1*1.2)),arr=new Array(v1,v2,v3,v4);
'1,2,3,4'.split(',').forEach(function(k,i){var v=arr.at(i),el=document.getElementById('p'+k);if(el)el.textContent=v+' ₽';if(Number(k)===(tar||1))lastP=v;});
var icTag='';if(lastKm>0&&st&&!actId)st.textContent='Маршрут: '+lastKm+' км'+icTag+' (~'+lastMin+' мин) · '+lastP+' ₽';if(lastKm>0&&actId){var _co=actOrds.find(function(x){return String(x.id)===String(actId);});if(_co&&(!_co.st||_co.st==='new')){_co.pts=JSON.parse(JSON.stringify(pts));_co.prc=lastP;saveOrds();var _oo=document.getElementById('actPrc');if(_oo)_oo.textContent='🚕 '+(_co.tar||'Эконом')+' · '+lastP+' ₽';if(typeof sendCh==='function')sendCh({act:'edit',oid:Number(actId),p:lastP,fr:(ok.at(0)||{}).txt||'',to:ok.slice(1).map(function(x){return x.txt;}).join(' -> '),km:lastKm,min:lastMin,lat1:(ok.at(0)||{}).lat,lon1:(ok.at(0)||{}).lon,lat2:(ok.at(-1)||{}).lat,lon2:(ok.at(-1)||{}).lon});if(typeof syncChannel==='function')syncChannel();}}
var pl=document.getElementById('cPinLbl');if(pl&&!actId&&pinIdx>0&&lastKm>0)pl.textContent=(pinIdx===pts.length-1?'🔴 Куда едем':'🟡 Остановка')+' · '+(lastKm>0?lastP+' ₽':'от '+[110,125,145,195][(tar||1)-1]+' ₽');
}
async function findAdr(i,keepTxt){
var el=document.getElementById('in'+i),q=(el?el.value:(pts.at(i)?pts.at(i).txt:'')).trim();if(!q)return;
if(st&&!actId)st.textContent='🔍 Ищу...';
var ql=q.toLowerCase().replace(/ё/g,'е'),p0=pts.at(0)||{},fr=(p0.txt||'').toLowerCase();var anyPol=pts.some(function(x){return x&&((x.txt||'').toLowerCase().includes('полевск')||(x.lat>1&&x.lat<56.55));});var polLoc=/зелен|ялунин|березов|черемуш|красн\S*\s*горк|станцион|косой|мраморск|курганов|полднев|зюзел|раскуих|северск|южн/.test(ql);var ct=(polLoc||anyPol||fr.includes('полевск')||(typeof cLat!=='undefined'&&cLat>1&&cLat<56.55))?'Полевской':'Екатеринбург',altPol=(ct!=='Полевской');
async function gs(qry,raw){try{var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&results=1&ll=60.18,56.44&spn=0.9,0.9&geocode='+encodeURIComponent(qry));
var j=await r.json(),fm=j.response.GeoObjectCollection.featureMember;if(fm&&fm.length){
var g=fm.at(0).GeoObject,md=(g.metaDataProperty&&g.metaDataProperty.GeocoderMetaData)||{},kd=md.kind||'',pr=md.precision||'';
if(!raw&&qry.includes(',')&&(kd==='locality'||(/\d/.test(qry.split(',').slice(1).join(','))&&pr!=='exact')))return null;
var ps=g.Point.pos.split(' ');return {lat:parseFloat(ps.at(1)),lon:parseFloat(ps.at(0)),nm:g.name||qry};}}catch(e){}return null;}
var hasCity=q.toLowerCase().includes('полевск')||q.toLowerCase().includes('екатеринбург');
var it=hasCity?await gs(q):(await gs(ct+', '+q)||await gs((altPol?'Полевской':'Екатеринбург')+', '+q)||await gs(q,1));
if(it){var nm=it.nm||q;pts.at(i).lat=it.lat;pts.at(i).lon=it.lon;pts.at(i).ok=!actId;window.kbLockUntil=Date.now()+700;if(!keepTxt||document.activeElement!==document.getElementById('in'+i))pts.at(i).txt=nm;cLat=pts.at(i).lat;cLon=pts.at(i).lon;if(typeof saveLp==='function')saveLp(cLat,cLon);pts.at(i).act=true;if(typeof setPinIdx==='function')setPinIdx(i);renderPts();if(typeof map!=='undefined'&&map.setCenter)map.setCenter(new Array(cLat,cLon));draw();await calc();}else if(st)st.textContent='Адрес не найден';
}
async function revGeo(i){if(Date.now()<(window.kbLockUntil||0))return;var p=pts.at(i);if(!p||!p.lat)return;var nm='';try{var r1=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YG_KEY+'&format=json&geocode='+p.lon+','+p.lat,{signal:AbortSignal.timeout(1500)});if(r1.ok){var j1=await r1.json(),fm=j1.response.GeoObjectCollection.featureMember;if(fm&&fm.length)nm=fm.at(0).GeoObject.name;}}catch(e){}if(!nm){try{var r2=await fetch('https://'+'nominatim.openstreetmap.org/reverse?format=json&lat='+p.lat+'&lon='+p.lon,{signal:AbortSignal.timeout(2500)});var j2=await r2.json();if(j2&&j2.address){var rd=j2.address.road||'',hn=j2.address.house_number||'';nm=(rd+(hn?', '+hn:''))||'Точка на карте';}}catch(e){}}if(nm){p.txt=nm;renderPts();draw();calc();if(i===0)setPinIdx(1);}}
async function calc(){var ok=pts.filter(p=>p&&p.lat&&p.lon);if(ok.length<2){updPrices();return;}var locs=ok.map(p=>p.lat+','+p.lon).join(':');var dom='api'+String.fromCharCode(46)+'tomtom'+String.fromCharCode(46)+'com';try{var r=await fetch('https://'+dom+'/routing/1/calculateRoute/'+locs+'/json?key='+TT_KEY,{signal:AbortSignal.timeout(3000)});var j=await r.json(),sm=j.routes.at(0).summary;lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));}catch(e){var dx=Math.hypot(ok.at(0).lat-ok.at(-1).lat,ok.at(0).lon-ok.at(-1).lon)*111;lastKm=Math.max(1,Math.round(dx*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));}updPrices();}
function setPinIdx(i){var cp=document.getElementById('cPin');if(cp)cp.style.display=actId?'none':'flex';pinIdx=i;var lb=document.getElementById('cPinLbl');if(!lb)return;var last=pts.length-1;lb.textContent=i===0?'🟢 Подача сюда':((i===last?'🔴 Куда едем':'🟡 Остановка')+(lastKm>0&&!actId?' · '+lastP+' ₽':''));lb.style.background=i===0?'#ffea00':(i===last?'#fee2e2':'#fef3c7');}
function onPinMove(){if(actId)return;if(pinIdx===0&&pts.at(0)&&pts.at(0).ok&&pts.length>1)setPinIdx(pts.length-1);var p=pts.at(pinIdx);if(!p)return;p.lat=cLat;p.lon=cLon;revGeo(pinIdx);}
function updActBadge(){var cp=document.getElementById('cPin');if(cp)cp.style.display=actId?'none':'flex';
var bg=document.getElementById('actPrc');if(!bg)return;if(!actId){bg.style.display='none';return;}
var cur=actOrds.find(function(x){return String(x.id)===String(actId);})||{};
var tn=cur.tar||(tar===2?'Комфорт':(tar===3?'Комфорт+':(tar===4?'Доставка':'Эконом')));
var pr=(cur.prc&&Number(cur.prc)<20000)?cur.prc:(lastP||'');
bg.textContent=pr?('🚕 '+tn+' · '+pr+' ₽'):('🚕 '+tn);bg.style.display='block';}
function setSearchUI(on){var tr=document.getElementById('tarRow'),pr=document.getElementById('phRow'),ob=document.getElementById('obtn'),cb=document.getElementById('cancBtn');if(tr)tr.style.display=on?'none':'flex';if(pr&&!localStorage.getItem('ns_ph'))pr.style.display=on?'none':'flex';if(ob)ob.style.display=on?'none':'block';if(cb)cb.style.display=on?'block':'none';updActBadge();}
function cancelOrder(){if(actId&&typeof sendCh==='function')sendCh({act:'canc',oid:Number(actId)});resetOrderUI('Заказ отменён');}
function setRideUI(on, d) {
  var st = (typeof on === 'object' && on) ? (on.st || 'new') : (typeof on === 'string' ? on : (on ? 'new' : ''));
  var cur = null; try { cur = JSON.parse(localStorage.getItem('ns_ride') || 'null'); } catch(e) {}
  if (typeof on === 'object' && on) cur = on;
  if (cur && cur.st && on) st = cur.st;
  var active = !!on;

  var cb = document.getElementById('cancBtn'); if (cb) cb.style.display = active ? 'block' : 'none';
  var tr = document.getElementById('tarRow');  if (tr) tr.style.display = active ? 'none' : 'flex';
  var pb = document.getElementById('ptsBox');  if (pb) pb.style.display = active ? 'none' : 'block';
  var ob = document.getElementById('obtn');    if (ob) ob.style.display = active ? 'none' : 'block';
  var ap = document.getElementById('actPrc');  if (ap) ap.style.display = active ? 'block' : 'none';

  // Кнопка "👋 Выхожу" при статусе arrived
  var oBtn = document.getElementById('paxOutBtn');
  if (active && st === 'arrived' && cb) {
    if (!oBtn) {
      oBtn = document.createElement('button');
      oBtn.id = 'paxOutBtn';
      oBtn.type = 'button';
      oBtn.style.cssText = 'width:100%;padding:13px;margin-bottom:8px;border:none;border-radius:12px;background:#16a34a;color:#fff;font-size:16px;font-weight:700;cursor:pointer;';
      cb.parentNode.insertBefore(oBtn, cb);
    }
    var sent = window._outSent && cur && window._outSent[cur.oid];
    oBtn.textContent = sent ? '✅ Водитель предупреждён' : '👋 Выхожу';
    oBtn.disabled = !!sent;
    oBtn.style.opacity = sent ? '0.7' : '1';
    oBtn.onclick = function() {
      if (!cur || !cur.oid) return;
      window._outSent = window._outSent || {};
      if (window._outSent[cur.oid]) return;
      window._outSent[cur.oid] = 1;
      oBtn.textContent = '✅ Водитель предупреждён'; oBtn.disabled = true; oBtn.style.opacity = '0.7';
      fetch('https://api.magasin.su/', {method:'POST', headers:{'Content-Type':'text/plain;charset=UTF-8'}, body:JSON.stringify({act:'pax_out', oid:Number(cur.oid)})}).catch(function(){});
    };
  } else if (oBtn) {
    oBtn.remove();
  }

  var dc = document.getElementById('drvCard');
  if (dc) dc.style.display = (active && d && d.name) ? 'block' : 'none';
  if (active && d && d.name) {
    var dn = document.getElementById('drvName'); if (dn) dn.textContent = d.name;
    var dcr = document.getElementById('drvCar'); if (dcr) dcr.textContent = d.car || '';
    var dst = document.getElementById('drvSt');
    if (dst) dst.textContent = st === 'riding' ? 'В пути' : (st === 'arrived' ? 'Ожидает' : 'Едет к вам');
    var dcl = document.getElementById('drvCall');
    if (dcl && d.ph) dcl.href = 'tel:+' + String(d.ph).replace(/\D+/g, '');
  }
}
function sendOut(){if(!actId)return;var b=document.getElementById('outBtn');if(b){b.textContent='✅ Водитель уведомлён';b.disabled=true;}if(typeof sendCh==='function')sendCh({act:'out',oid:Number(actId)});}
var actOrds=JSON.parse(localStorage.getItem('ns_ords')||'null')||new Array();
if(!actOrds.length&&actId){actOrds=new Array({id:String(actId),ts:Date.now(),pts:pts});}
function cleanGhostOrds(){try{var now=Date.now();actOrds=(actOrds||[]).filter(function(x){return x&&x.id&&x.st!=='canc'&&x.st!=='done'&&x.ts&&(now-Number(x.ts))<1800000;});if(actId&&!actOrds.some(function(x){return String(x.id)===String(actId);})){actId=actOrds.length?String(actOrds[0].id):null;}saveOrds();}catch(e){}}
function saveOrds(){localStorage.setItem('ns_ords',JSON.stringify(actOrds));
var cur=actOrds.find(function(x){return String(x.id)===String(actId);});
if(cur)localStorage.setItem('ns_ord',JSON.stringify(cur));else localStorage.removeItem('ns_ord');cleanGhostOrds();renderOrdsBar();var _gc=actId?actOrds.find(function(x){return String(x.id)===String(actId);}):null;var _gs=_gc?(_gc.st||'new'):'';if(_gc&&(_gs==='new'||_gs==='acc'||_gs==='arr')){document.querySelectorAll('#cancBtn,#cancelBtn').forEach(function(b){b.style.display='block';});}if(typeof updActBadge==='function')updActBadge();}
function renderOrdsBar(){var bar=document.getElementById('ordsBar');
if(!bar)return;if(!actOrds.length){bar.style.display='none';return;}
bar.style.display='flex';var h='',q=String.fromCharCode(39);
actOrds.forEach(function(it,i){var on=String(it.id)===String(actId);
var bg=on?'#facc15':'#f3f4f6',bd=on?'#ca8a04':'#d1d5db';
h+='<button type="button" onclick="selOrd('+q+it.id+q+')" ';
h+='style="padding:6px 10px;border-radius:10px;border:1px solid '+bd;
h+=';background:'+bg+';font-weight:700;font-size:13px;">🚕 #'+(i+1)+'</button>';});
if(actOrds.length<2){h+='<button type="button" onclick="new2ndOrd()" ';
h+='style="padding:6px 10px;border-radius:10px;border:1px solid #d1d5db;';
h+='background:#fff;font-weight:700;font-size:13px;">+ Ещё машину</button>';}
bar.innerHTML=h;}
function selOrd(id){var cur=actOrds.find(function(x){return String(x.id)===String(id);});if(!cur)return;actId=String(cur.id);var _st=cur.st||'new';pts=JSON.parse(JSON.stringify(cur.pts));if(cur.prc)lastP=cur.prc;if(cur.tar)tar=cur.tar;saveOrds();var stEl=document.getElementById('st');if(stEl)stEl.textContent=(_st==='acc'?'🚕 Водитель едет к вам':(_st==='arr'?'📍 Водитель на месте':(_st==='ride'?'🛣 Вы в пути':'⏳ Ищем свободную машину...')));if(typeof setSearchUI==='function')setSearchUI(true);if(typeof setRideUI==='function')setRideUI(true,_st);var oo=document.getElementById('actPrc');if(oo&&cur.prc)oo.textContent='🚕 '+(cur.tar||'Эконом')+' · '+cur.prc+' ₽';var dc=document.getElementById('drvCard');if(dc)dc.style.display=(_st==='acc'||_st==='arr'||_st==='ride')?'block':'none';document.querySelectorAll('#cancBtn,#cancelBtn').forEach(function(b){b.style.display=(_st==='new'||_st==='acc'||_st==='arr')?'block':'none';});renderPts();draw();if(typeof calc==='function')calc();syncChannel();}
function new2ndOrd(){cleanGhostOrds();if(actOrds.length>=2){alert('Максимум 2 заказа');return;}
actId=null;carPt=null;if(typeof stopWait==='function')stopWait();setSearchUI(false);setRideUI(false,null);
var cb=document.getElementById('chatBox');if(cb){cb.innerHTML='';cb.style.display='none';}
pts=new Array({lat:0,lon:0,txt:'',ok:false},{lat:0,lon:0,txt:'',ok:false});
lastKm=0;lastMin=0;lastP=110;setPinIdx(0);updPrices();renderPts();draw();renderOrdsBar();
if(st)st.textContent='Новый заказ (2-я машина): укажите адреса';}
function resetOrderUI(msg){var rm=String(actId||'');
actOrds=actOrds.filter(function(x){return String(x.id)!==rm;});
if(actOrds.length>0){selOrd(actOrds.at(0).id);if(st&&msg)st.textContent=msg;return;}
actId=null;carPt=null;saveOrds();if(typeof stopWait==='function')stopWait();setSearchUI(false);setRideUI(false,null);
var cb=document.getElementById('chatBox');if(cb){cb.innerHTML='';cb.style.display='none';}
pts=new Array({lat:0,lon:0,txt:'',ok:false},{lat:0,lon:0,txt:'',ok:false});
lastKm=0;lastMin=0;lastP=110;setPinIdx(0);updPrices();renderPts();draw();
if(st)st.textContent=msg||'Укажите адреса маршрута';}
async function sendOrder(){var st=document.getElementById('ordSt')||document.getElementById('st');
cleanGhostOrds();
if(actOrds.length>=2){if(st)st.textContent='Максимум 2 заказа';return;}
for(var idx=0;idx<pts.length;idx++){var inp=document.getElementById('in'+idx),val=(inp?inp.value:(pts.at(idx)?pts.at(idx).txt:'')).trim();if(val&&!pts.at(idx).lat){if(pts.at(idx))pts.at(idx).txt=val;await findAdr(idx);}}
var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});if(ok.length<2){if(st)st.textContent='Укажите адреса Откуда и Куда';return;}
var ph=(localStorage.getItem('ns_ph')||'').trim();if(ph.replace(/\D/g,'').length<10){if(st)st.textContent='Войдите по номеру телефона';openCab();return;}
localStorage.setItem('ns_ph',ph);syncAuthPhone();
var oid=Date.now()%90000+10000;
var tn=(['Эконом','Комфорт','Комфорт+','Доставка'][(tar||1)-1])||'Эконом';
var tc=(['econom','comfort','comfort_plus','delivery'][(tar||1)-1])||'econom';
var pl={act:'new',oid:oid,p:lastP,ph:ph,fr:ok.at(0).txt,to:ok.slice(1).map(function(x){return x.txt;}).join(' -> '),tn:tn,tc:tc,pkm:lastP,km:lastKm,min:lastMin,lat1:ok.at(0).lat,lon1:ok.at(0).lon,lat2:ok.at(-1).lat,lon2:ok.at(-1).lon};
if(st)st.textContent='⏳ Отправляю заказ...';
var dirOk=false,errTxt='';
try{var dr=await fetch('https://api.magasin.su/order',{method:'POST',headers:{'Content-Type':'text/plain;charset=UTF-8'},body:JSON.stringify(pl),signal:AbortSignal.timeout(15000)});dirOk=dr.ok;if(!dr.ok)errTxt='HTTP '+dr.status;}catch(e){errTxt=String(e&&e.message||e);}
if(!dirOk){if(st)st.textContent='Не ушло: '+(errTxt||'нет связи');return;}
actId=String(oid);
actOrds=actOrds.filter(function(x){return String(x.id)!==actId;});
actOrds.push({id:actId,ts:Date.now(),tar:tn,prc:lastP,pts:JSON.parse(JSON.stringify(pts))});
saveOrds();renderPts();setSearchUI(true);if(st)st.textContent='⏳ Ищем свободную машину...';
}
function syncAuthPhone(){var sv=localStorage.getItem('ns_ph')||'',pi=document.getElementById('phInp'),pr=document.getElementById('phRow');if(pi&&sv)pi.value=sv;if(pr&&!actId)pr.style.display=sv?'none':'flex';var cb=document.getElementById('cabBtn');if(cb)cb.textContent=sv?'👤 '+sv.slice(-4):'👤 Кабинет';}
function openCab(){
var bg=document.getElementById('cabBg');
var pn=document.getElementById('cabPane');
if(bg)bg.style.display='block';
if(pn)setTimeout(()=>{pn.style.transform='translateX(0)';},10);
var sv=localStorage.getItem('ns_ph')||'',lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');
if(sv){document.getElementById('cabPh').value=sv;if(lr)lr.style.display='none';if(lo)lo.style.display='block';
var cch=JSON.parse(localStorage.getItem('ns_cab')||'null');if(cch&&typeof renderCab==='function')renderCab(cch);loadCab();}
else{if(lr)lr.style.display='flex';if(lo)lo.style.display='none';}
}
function closeCab(){
var bg=document.getElementById('cabBg');
var pn=document.getElementById('cabPane');
if(pn)pn.style.transform='translateX(-105%)';
setTimeout(()=>{if(bg)bg.style.display='none';},220);
syncAuthPhone();
}
async function loadCab(){
var ph=document.getElementById('cabPh').value.trim(),d10=ph.replace(/\D/g,'').slice(-10);
if(d10.length<10)return;
localStorage.setItem('ns_ph',ph);syncAuthPhone();
var lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');
if(lr)lr.style.display='none';if(lo)lo.style.display='block';
var body=document.getElementById('cabBody');
var cch=JSON.parse(localStorage.getItem('ns_cab')||'null');
if(cch&&cch.d10===d10&&typeof renderCab==='function')renderCab(cch.data);
else if(body)body.textContent='⏳ Загружаем данные...';
try{
var r=await fetch('/cabs.json?t='+Date.now());
if(r.ok){var all=await r.json(),hit=Reflect.get(all,d10);if(hit){renderCab(hit);return;}}
}catch(e){}
curCabRid=String(Date.now()%9000+1000);
await sendCh({act:'cab',rid:curCabRid,ph:ph});
setTimeout(()=>{if(curCabRid){if(body&&!body.querySelector('div'))body.textContent='Поездок по номеру не найдено';curCabRid='';}},6000);
}
function logoutCab(){
localStorage.removeItem('ns_ph');localStorage.removeItem('ns_cab');curCabRid='';
var lr=document.getElementById('cabLoginRow'),lo=document.getElementById('cabLogoutBtn');
if(lr)lr.style.display='flex';if(lo)lo.style.display='none';
var body=document.getElementById('cabBody');if(body)body.textContent='Введите номер телефона для просмотра истории поездок.';
var ci=document.getElementById('cabPh');if(ci)ci.value='+7';
var pi=document.getElementById('phInp');if(pi)pi.value='';
var pr=document.getElementById('phRow');if(pr)pr.style.display='flex';
syncAuthPhone();
}
function liftCard(f){var bx=document.getElementById('ptsBox'),cd=bx?bx.parentElement:null;if(!cd)return;
var k=window.visualViewport?Math.max(0,window.innerHeight-window.visualViewport.height):0;
var h=f?Math.max(k,Math.round(window.screen.height*0.36)):(k>80?k:0);cd.style.bottom=h+'px';
if(h>0&&document.activeElement&&document.activeElement.scrollIntoView)document.activeElement.scrollIntoView({block:'center'});}
if(window.visualViewport)window.visualViewport.addEventListener('resize',function(){liftCard(document.activeElement&&document.activeElement.tagName==='INPUT');});
document.addEventListener('focusin',function(e){if(e.target&&e.target.tagName==='INPUT')setTimeout(function(){liftCard(true);},180);});
document.addEventListener('focusout',function(){setTimeout(function(){if(!document.activeElement||document.activeElement.tagName!=='INPUT')liftCard(false);},180);});
