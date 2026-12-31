var actId = null;
var _qp=new URLSearchParams(location.search);var _qlat=parseFloat(_qp.get('lat')),_qlon=parseFloat(_qp.get('lon'));if(!isNaN(_qlat)&&!isNaN(_qlon)){window.uPos=[_qlat,_qlon];clat=_qlat;clon=_qlon;z=17;saveLp(clat,clon);try{localStorage.setItem('ns_tg_geo_ok','1');localStorage.setItem('ns_last_gps',JSON.stringify({lat:clat,lon:clon}));}catch(e){}}
var yxBlocked=false;
var lp=JSON.parse(localStorage.getItem('ns_lp')||'null');var cLat=lp?lp.lat:56.4450,cLon=lp?lp.lon:60.1850,z=15;function saveLp(la,lo){if(la>1&&lo>1)localStorage.setItem('ns_lp',JSON.stringify({lat:la,lon:lo}));}
var freeCars=new Array(),carPt=null;
var w=document.getElementById('w');
var ly=document.getElementById('ly');
var pins=document.getElementById('pins');
var U1='https://'+'core-renderer-tiles.'+
'maps.yandex.net/tiles?l=map&v=23.07.12-0&lang=ru_RU&scale=1';
var U2='https://'+'tile.openstreetmap.org/';
function getEY(){return yxBlocked?0:0.0818191908426;}
function l2t(la,lo,zm){
var n=Math.pow(2,zm),x=(lo+180)/360*n;
var r=la*Math.PI/180,es=getEY()*Math.sin(r);
var t=Math.tan(Math.PI/4+r/2)*Math.pow((1-es)/(1+es),getEY()/2);
var y=(1-Math.log(t)/Math.PI)/2*n;
return{x:x,y:y};
}
function t2l(x,y,zm){
var n=Math.pow(2,zm),lo=x/n*360-180;
var ts=Math.exp((1-2*y/n)*Math.PI);
var r=2*Math.atan(ts)-Math.PI/2;
for(var k=0;k<6;k++){
var es=getEY()*Math.sin(r);
r=2*Math.atan(ts*Math.pow((1+es)/(1-es),getEY()/2))-Math.PI/2;
}
return{lat:r*180/Math.PI,lon:lo};
}
function draw(){
if(!w||!ly)return;
var W=w.clientWidth||window.innerWidth;
var H=w.clientHeight||320;
var c=l2t(cLat,cLon,z);
var x0=c.x-W/512,y0=c.y-H/512;
var x1=c.x+W/512,y1=c.y+H/512;
var vKey=cLat.toFixed(6)+"_"+cLon.toFixed(6)+"_"+z+"_"+W+"_"+H+"_"+(yxBlocked?1:0);
if(window._lastView!==vKey){
window._lastView=vKey;
ly.innerHTML='';var maxT=Math.pow(2,z);
for(var tx=Math.floor(x0);tx<=Math.floor(x1);tx++){
for(var ty=Math.floor(y0);ty<=Math.floor(y1);ty++){
if(ty<0||ty>=maxT)continue;
var wx=((tx%maxT)+maxT)%maxT;
var im=document.createElement('img');
var px=Math.round((tx-x0)*256);
var py=Math.round((ty-y0)*256);
im.style.position='absolute';
im.style.width='256px';
im.style.height='256px';
im.style.left=px+'px';
im.style.top=py+'px';
if(yxBlocked){im.src=U2+z+'/'+wx+'/'+ty+'.png';}else{im.src=U1+'&x='+wx+'&y='+ty+'&z='+z;im.onerror=function(){window._yxErr=(window._yxErr||0)+1;if(window._yxErr>=4)yxBlocked=true;this.onerror=null;this.src=U2+z+'/'+wx+'/'+ty+'.png';};}
ly.appendChild(im);
}
}
}
if(pins){
pins.innerHTML='';
var addPin=function(la,lo,htm){
var p=l2t(la,lo,z);
var px=Math.round((p.x-x0)*256);
var py=Math.round((p.y-y0)*256);
var el=document.createElement('div');
el.style.position='absolute';
el.style.left=px+'px';
el.style.top=py+'px';
el.style.transform='translate(-50%,-50%)';
el.innerHTML=htm;
pins.appendChild(el);
};
if(typeof pts!=='undefined')
pts.forEach(function(p,i){
if(p&&p.lat&&p.lon)
addPin(p.lat,p.lon,i===0?'🟢':'🔴');
});
if(!actId&&freeCars)
freeCars.forEach(function(c){
if(c&&c.lat&&c.lon)addPin(c.lat,c.lon,'<span style="font-size:26px;filter:drop-shadow(0 2px 4px rgba(0,0,0,.45))">🚘</span>');
});
if(carPt&&carPt.lat)
addPin(carPt.lat,carPt.lon,'<span style="font-size:28px;filter:drop-shadow(0 2px 4px rgba(0,0,0,.45))">🚘</span>');
}
var s2=document.getElementById('st2');
if(s2)s2.textContent='v2.73 z'+z;
}
function zm(d){
z=Math.max(10,Math.min(18,z+d));draw();
}
function fitPair(a1,o1,a2,o2){
cLat=(a1+a2)/2;cLon=(o1+o2)/2;
var d=Math.hypot(a1-a2,o1-o2);
z=d>0.12?11:(d>0.05?12:(d>0.02?13:14));
}
var drag=false,moved=false,userDragged=false,sx=0,sy=0,pDist=0,gpsWid=null;
w.addEventListener('pointerdown',function(e){
if(e.target.closest('button'))return;
drag=true;moved=false;sx=e.clientX;sy=e.clientY;
});
window.addEventListener('pointermove',function(e){
if(!drag)return;
var dx=e.clientX-sx,dy=e.clientY-sy;
if(Math.hypot(dx,dy)>4){moved=true;userDragged=true;}
var c=l2t(cLat,cLon,z);
var nl=t2l(c.x-dx/256,c.y-dy/256,z);
cLat=nl.lat;cLon=nl.lon;sx=e.clientX;sy=e.clientY;draw();
});
window.addEventListener('pointerup',function(){
if(drag){drag=false;
if(moved&&typeof onPinMove==='function')onPinMove();}
});
w.addEventListener('touchstart',function(e){
if(e.touches.length===2){drag=false;
pDist=Math.hypot(
e.touches.item(0).clientX-e.touches.item(1).clientX,
e.touches.item(0).clientY-e.touches.item(1).clientY);}
},{passive:true});
w.addEventListener('touchmove',function(e){
if(e.touches.length===2&&pDist>0){
var nd=Math.hypot(
e.touches.item(0).clientX-e.touches.item(1).clientX,
e.touches.item(0).clientY-e.touches.item(1).clientY);
if(nd/pDist>1.25){zm(1);pDist=nd;}
else if(nd/pDist<0.8){zm(-1);pDist=nd;}
}
},{passive:true});
function getGps(move,man){if(typeof actId!=='undefined'&&actId)move=false;
if(!navigator.geolocation)return;
var tg=window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.initData;
if(!man&&!localStorage.getItem('ns_tg_geo_ok')){try{var lg=JSON.parse(localStorage.getItem('ns_last_gps')||'null');if(lg&&lg.lat&&lg.lon){cLat=lg.lat;cLon=lg.lon;if(move&&!actId&&typeof pts!=='undefined'&&pts.at(0)){pts.at(0).lat=cLat;pts.at(0).lon=cLon;if(typeof revGeo==='function')revGeo(0);}draw();}}catch(e){}return;}
if(window.uPos){clat=window.uPos[0];clon=window.uPos[1];z=17;saveLp(clat,clon);if((typeof actId==='undefined'||!actId)&&typeof pts!=='undefined'&&pts[0]){pts[0].lat=clat;pts[0].lon=clon;pts[0].txt='';var i0=document.getElementById('in0');if(i0)i0.value='';if(typeof setPinIdx==='function')setPinIdx(0);if(typeof revGeo==='function')revGeo(0);if(typeof renderPts==='function')renderPts();}draw();return;}
userDragged=false;var done=false,best=99999,t0=Date.now();
gpsWid=navigator.geolocation.watchPosition(function(p){
var acc=p.coords.accuracy||999;
if(!done||(acc<best&&!userDragged)){
best=acc;cLat=p.coords.latitude;cLon=p.coords.longitude;try{localStorage.setItem('ns_tg_geo_ok','1');localStorage.setItem('ns_last_gps',JSON.stringify({lat:cLat,lon:cLon}));}catch(e){}
if(move&&!actId&&typeof pts!=='undefined'&&pts.at(0)){
pts.at(0).lat=cLat;pts.at(0).lon=cLon;
if(!done){pts.at(0).txt='';if(typeof setPinIdx==='function')setPinIdx(1);}
if(typeof revGeo==='function')revGeo(0);
}done=true;draw();
}
if(acc<50||Date.now()-t0>5000){navigator.geolocation.clearWatch(gpsWid);gpsWid=null;}
},function(){draw();},{enableHighAccuracy:true,maximumAge:0,timeout:10000});
}
window.addEventListener('resize',draw);
setTimeout(draw,100);setTimeout(draw,500);
window.setLiveCars=function(list,actCar){freeCars=Array.isArray(list)?list:[];carPt=(actCar&&actCar.lat&&actCar.lon)?actCar:null;if(typeof draw==='function')draw();};