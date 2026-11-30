var YK='a6c6d2c9-9513-45f3-b431-44a2a25755bd',TK='wUg6pi861j8cWxds';
var pts=new Array({lat:0,lon:0,txt:'',ok:false},{lat:0,lon:0,txt:'',ok:false});
var pinIdx=0,tar=1,lastKm=0,lastMin=0,lastP=100,actId=null,rideSt='',paxGreeted=false;
var st=document.getElementById('st'),waitT0=0,waitIv=null,lastNotifTxt='';
function renderPts(){
  var box=document.getElementById('ptsBox');if(!box)return;box.innerHTML='';
  pts.forEach(function(p,i){
    var r=document.createElement('div');r.className='ir';
    var ph=i===0?'🟢 Откуда':(i===pts.length-1?'🔴 Куда':'🟡 Остановка');
    var v=(p&&p.txt?p.txt:'').split(String.fromCharCode(34)).join('');
    var dis=(actId&&i===0)?'disabled':'',cc=(p&&p.ok)?'#dc2626':'#16a34a';
    var noDel=(rideSt==='riding'&&i===pts.length-1&&pts.length<=2);
    var del=(i>0&&pts.length>2&&!noDel)?'<button type="button" class="sbtn" onclick="delPt('+i+')">✕</button>':'';
    r.innerHTML='<input id="in'+i+'" oninput="if(pts.at('+i+'))pts.at('+i+').ok=false;" onfocus="setPinIdx('+i+')" class="inp" placeholder="'+ph+'" value="'+v+'" '+dis+'><button type="button" class="sbtn" style="color:'+cc+';font-weight:900;font-size:18px" onclick="confirmPt('+i+')" '+dis+'>✓</button>'+del;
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
  var pl=document.getElementById('cPinLbl');if(pl&&!actId&&pinIdx>0&&lastKm>0)pl.textContent=(pinIdx===pts.length-1?'🔴 Куда едем':'🟡 Остановка')+' · '+lastP+' ₽';
}
async function confirmPt(i){await findAdr(i);if(actId&&i>0&&pts.at(i)&&pts.at(i).lat)await sendReroute();}
async function findAdr(i){
  var el=document.getElementById('in'+i),q=(el?el.value:(pts.at(i)?pts.at(i).txt:'')).trim();if(!q)return;
  var p0=pts.at(0)||{},f0=(p0.txt||'').toLowerCase(),ct=(f0.includes('полевск')||(p0.lat>1&&p0.lat<56.55))?'Полевской':'Екатеринбург';
  var ql=q.toLowerCase(),qq=(ql.includes('полевск')||ql.includes('екатеринбург'))?q:(ct+', '+q);
  try{var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YK+'&format=json&results=1&geocode='+encodeURIComponent(qq)),j=await r.json(),fm=j.response.GeoObjectCollection.featureMember.at(0);if(fm){var ps=fm.GeoObject.Point.pos.split(' ');pts.at(i).lon=parseFloat(ps.at(0));pts.at(i).lat=parseFloat(ps.at(1));pts.at(i).txt=fm.GeoObject.name;pts.at(i).ok=!actId;cLat=pts.at(i).lat;cLon=pts.at(i).lon;if(!actId&&i===0&&pts.length>1)setPinIdx(1);renderPts();draw();await calc();}}catch(e){}
}
async function revGeo(idx){var p=pts.at(idx);if(!p||!p.lat||!p.lon)return;try{var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YK+'&format=json&results=1&geocode='+p.lon+','+p.lat),j=await r.json(),fm=j.response.GeoObjectCollection.featureMember.at(0);if(fm){p.txt=fm.GeoObject.name;p.ok=true;if(!actId&&idx===0&&pts.length>1)setPinIdx(1);renderPts();updPrices();await calc();}}catch(e){}}
function setPinIdx(i){pinIdx=i;var l=document.getElementById('cPinLbl');if(l)l.textContent=i===0?'🟢 Подача сюда':(i===pts.length-1?'🔴 Куда едем':'🟡 Остановка');}
function onPinMove(){if(actId)return;if(pinIdx===0&&pts.at(0)&&pts.at(0).ok&&pts.length>1)setPinIdx(pts.length-1);var p=pts.at(pinIdx);if(!p)return;p.lat=cLat;p.lon=cLon;p.txt='';p.ok=false;revGeo(pinIdx);}
async function calc(){var ok=pts.filter(function(p){return p&&p.lat&&p.lon;});if(ok.length<2){lastKm=0;lastMin=0;updPrices();return;}var loc=ok.map(function(p){return p.lat+','+p.lon;}).join(':');try{var r=await fetch('https://'+'://tomtom.com),j=await r.json(),sm=j.routes.at(0).summary;lastKm=Math.round(sm.lengthInMeters/100)/10;lastMin=Math.max(1,Math.round(sm.travelTimeInSeconds/60));}catch(e){var d=0;for(var k=1;k<ok.length;k++)d+=Math.hypot(ok.at(k).lat-ok.at(k-1).lat,ok.at(k).lon-ok.at(k-1).lon)*111;lastKm=Math.max(1,Math.round(d*13)/10);lastMin=Math.max(2,Math.round(lastKm*2));}updPrices();}
function setSearchUI(on){var tr=document.getElementById('tarRow'),ob=document.getElementById('obtn'),cb=document.getElementById('cancBtn');if(tr)tr.style.display=on?'none':'flex';if(ob)ob.style.display=on?'none':'block';if(cb)cb.style.display=on?'block':'none';}
function setRideUI(on,d){var cb=document.getElementById('cancBtn');if(cb)cb.style.display='none';var tr=document.getElementById('tarRow'),ob=document.getElementById('obtn'),dc=document.getElementById('drvCard');if(tr)tr.style.display=on?'none':'flex';if(ob)ob.style.display=on?'none':'block';if(dc)dc.style.display=on?'block':'none';if(on&&d){var cEl=document.getElementById('drvCar'),iEl=document.getElementById('drvInfo'),tEl=document.getElementById('drvTel');if(cEl)cEl.textContent=d.car||d.c||'Машина';if(iEl)iEl.textContent=(d.drv||d.d||'Водитель')+(d.tn?' · '+d.tn:'');if(tEl&&d.ph){tEl.href='tel:'+d.ph;tEl.style.display='inline-block';}}}
