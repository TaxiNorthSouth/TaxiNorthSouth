var pts=new Array({lat:null,lon:null,txt:''},{lat:null,lon:null,txt:''});
var actId=null,tar=1,lastKm=0,lastMin=0,lastP=80,pinIdx=0,curCabRid='';
var YG_KEY='e0c62c89-9513-49f3-b431-44a2f25755bd',TT_KEY='5hyOFoUuoVROVRk3kpiJBBUrhp7sPqM8';
var st=document.getElementById('st');
function renderPts(){var box=document.getElementById('ptsBox');if(!box)return;box.innerHTML='';pts.forEach((p,i)=>{var r=document.createElement('div');r.className='ir';var ph=i===0?'🟢 Откуда':(i===pts.length-1?'🔴 Куда':'🟡 Остановка');var v=(p&&p.txt?p.txt:'').split('"').join('');var dis=(actId&&i===0)?'disabled':'';var delBtn=(i>0&&pts.length>2)?'<button type="button" class="sbtn" onclick="delPt('+i+')">✕</button>':'';r.innerHTML='<input id="in'+i+'" onfocus="setPinIdx('+i+')" class="inp" placeholder="'+ph+'" value="'+v+'" '+dis+'><button type="button" class="sbtn" onclick="findAdr('+i+')" '+dis+'>🔍</button>'+delBtn+(i===pts.length-1&&!actId?"<button type='button' class='sbtn' onclick='swapPts()'>⇅</button>":"");box.appendChild(r);});if(actId){var rb=document.createElement('button');rb.type='button';rb.className='go';rb.style.cssText='background:#e0f2fe;color:#0369a1;font-size:13px;padding:9px;margin-bottom:7px';rb.textContent='📨 Отправить изменение маршрута водителю';rb.onclick=sendReroute;box.appendChild(rb);}}
function swapPts(){if(actId||pts.length<2)return;var t=pts.at(0);pts.splice(0,1,pts.at(-1));pts.splice(-1,1,t);if(pts.at(0).lat){cLat=pts.at(0).lat;cLon=pts.at(0).lon;}renderPts();draw();calc();}
function addPt(){if(pts.length<5){pts.splice(pts.length-1,0,{lat:null,lon:null,txt:''});renderPts();}}
function delPt(i){if(pts.length>2){pts.splice(i,1);renderPts();calc();}}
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
async function findAdr(i){
  var el=document.getElementById('in'+i),q=(el?el.value:(pts.at(i)?pts.at(i).txt:'')).trim();if(!q)return;
  var p0=pts.at(0)||{},f0=(p0.txt||'').toLowerCase(),pol=f0.includes('полевск')||(p0.lat>1&&p0.lat<56.55);
  var ct=pol?'Полевской':'Екатеринбург',alt=pol?'Екатеринбург':'Полевской',ql=q.toLowerCase(),hasC=ql.includes('полевск')||ql.includes('екатеринбург');
  async function gq(s){var r=await fetch('https://'+'geocode-maps.yandex.ru/1.x/?apikey='+YK+'&format=json&results=1&geocode='+encodeURIComponent(s)),j=await r.json();return j.response.GeoObjectCollection.featureMember.at(0);}
  try{var fm=await gq(hasC?q:(ct+', '+q)),kd=fm?fm.GeoObject.metaDataProperty.GeocoderMetaData.kind:'';if(!hasC&&(!fm||kd==='locality'||kd==='province'))fm=await gq(alt+', '+q);if(fm){var ps=fm.GeoObject.Point.pos.split(' ');pts.at(i).lon=parseFloat(ps.at(0));pts.at(i).lat=parseFloat(ps.at(1));pts.at(i).txt=fm.GeoObject.name;pts.at(i).ok=!actId;cLat=pts.at(i).lat;cLon=pts.at(i).lon;if(!actId&&i===0&&pts.length>1)setPinIdx(1);renderPts();draw();await calc();}}catch(e){}
}
