var cLat=56.8389,cLon=60.6057,z=15,freeCars=new Array(),carPt=null;
var w=document.getElementById('w'),ly=document.getElementById('ly'),pins=document.getElementById('pins');
var U1='https://'+'core-renderer-tiles.maps.yandex.net/tiles?l=map&v=21.06.10-0&scale=1&lang=ru_RU';
var U2='https://'+'tile.openstreetmap.org/';
function l2t(la,lo,zm){var n=Math.pow(2,zm),x=(lo+180)/360*n,r=la*Math.PI/180,y=(1-Math.log(Math.tan(r)+1/Math.cos(r))/Math.PI)/2*n;return{x:x,y:y};}
function t2l(x,y,zm){var n=Math.pow(2,zm),lo=x/n*360-180,r=Math.atan(Math.sinh(Math.PI*(1-2*y/n)));return{lat:r*180/Math.PI,lon:lo};}
function draw(){
  if(!w||!ly)return;var W=w.clientWidth||window.innerWidth,H=w.clientHeight||320;
  var c=l2t(cLat,cLon,z),x0=c.x-W/512,y0=c.y-H/512,x1=c.x+W/512,y1=c.y+H/512;
  ly.innerHTML='';var maxT=Math.pow(2,z);
  for(var tx=Math.floor(x0);tx<=Math.floor(x1);tx++){
    for(var ty=Math.floor(y0);ty<=Math.floor(y1);ty++){
      if(ty<0||ty>=maxT)continue;var wx=((tx%maxT)+maxT)%maxT;
      var im=document.createElement('img');
      im.style.cssText='position:absolute;width:256px;height:256px;left:'+Math.round((tx-x0)*256)+'px;top:'+Math.round((ty-y0)*256)+'px';
      im.src=U1+'&x='+wx+'&y='+ty+'&z='+z;
      im.onerror=(function(el,ux,uy,uz){return function(){el.onerror=null;el.src=U2+uz+'/'+ux+'/'+uy+'.png';};})(im,wx,ty,z);
      ly.appendChild(im);
    }
  }
  if(pins){
    pins.innerHTML='';
    var addPin=(la,lo,htm)=>{var p=l2t(la,lo,z),px=Math.round((p.x-x0)*256),py=Math.round((p.y-y0)*256),el=document.createElement('div');if('🟢🔴🟡'.includes(htm)){var bg=htm==='🟢'?'#22c55e':(htm==='🔴'?'#ef4444':'#f59e0b');el.style.cssText='position:absolute;left:'+px+'px;top:'+py+'px;transform:translate(-50%,-50%);width:14px;height:14px;border-radius:50%;background:'+bg+';border:3px solid #fff';}else{el.style.cssText='position:absolute;left:'+px+'px;top:'+py+'px;transform:translate(-50%,-50%);font-size:20px';el.innerHTML=htm;}pins.appendChild(el);};
    if(typeof pts!=='undefined')pts.forEach((p,i)=>{if(p&&p.lat&&p.lon)addPin(p.lat,p.lon,i===0?'🟢':(i===pts.length-1?'🔴':'🟡'));});
    if(!actId&&freeCars)freeCars.forEach(c=>{if(c&&c.lat&&c.lon)addPin(c.lat,c.lon,'🚕');});
    if(carPt&&carPt.lat)addPin(carPt.lat,carPt.lon,'🚖');
  }
  var s2=document.getElementById('st2');if(s2)s2.textContent='v1.14 z'+z;
}
function zm(d){z=Math.max(10,Math.min(18,z+d));draw();}
function fitPair(a1,o1,a2,o2){cLat=(a1+a2)/2;cLon=(o1+o2)/2;var d=Math.hypot(a1-a2,o1-o2);z=d>0.12?11:(d>0.05?12:(d>0.02?13:(d>0.008?14:15)));}
var drag=false,sx=0,sy=0,pDist=0;
w.addEventListener('pointerdown',e=>{if(e.target.closest('button'))return;drag=true;sx=e.clientX;sy=e.clientY;});
window.addEventListener('pointermove',e=>{if(!drag)return;var c=l2t(cLat,cLon,z),nl=t2l(c.x-(e.clientX-sx)/256,c.y-(e.clientY-sy)/256,z);cLat=nl.lat;cLon=nl.lon;sx=e.clientX;sy=e.clientY;draw();});
window.addEventListener('pointerup',()=>{if(drag){drag=false;if(typeof onPinMove==='function')onPinMove();}});
w.addEventListener('touchstart',e=>{if(e.touches.length===2){drag=false;pDist=Math.hypot(e.touches.item(0).clientX-e.touches.item(1).clientX,e.touches.item(0).clientY-e.touches.item(1).clientY);}},{passive:true});
w.addEventListener('touchmove',e=>{if(e.touches.length===2&&pDist>0){var nd=Math.hypot(e.touches.item(0).clientX-e.touches.item(1).clientX,e.touches.item(0).clientY-e.touches.item(1).clientY);if(nd/pDist>1.25){zm(1);pDist=nd;}else if(nd/pDist<0.8){zm(-1);pDist=nd;}}},{passive:true});
function getGps(move){if(!navigator.geolocation)return;navigator.geolocation.getCurrentPosition(p=>{cLat=p.coords.latitude;cLon=p.coords.longitude;if(move&&typeof pts!=='undefined'&&pts.at(0)){pts.at(0).lat=cLat;pts.at(0).lon=cLon;pts.at(0).txt='';if(typeof setPinIdx==='function')setPinIdx(0);if(typeof revGeo==='function')revGeo(0);}draw();},()=>{draw();},{enableHighAccuracy:true,timeout:5000});}
window.addEventListener('resize',draw);setTimeout(draw,100);setTimeout(draw,500);
