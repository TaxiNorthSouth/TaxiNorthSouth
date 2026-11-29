var cLat=56.444,cLon=60.185,z=15,tileMap=new Map(),freeCars=[],carPt=null,pinMode=0;
var w=document.getElementById('w'),ly=document.getElementById('ly'),pins=document.getElementById('pins');
var U1='https://'+'tile.openstreetmap.org/';
function l2t(la,lo,zm){var n=1<<zm,r=la*Math.PI/180;return{x:(lo+180)/360*n,y:(1-Math.log(Math.tan(r)+1/Math.cos(r))/Math.PI)/2*n};}
function t2l(x,y,zm){var n=1<<zm,r=Math.atan(Math.sinh(Math.PI*(1-2*y/n)));return{lat:r*180/Math.PI,lon:x/n*360-180};}
function fitPair(la1,lo1,la2,lo2){
  cLat=(la1+la2)/2;cLon=(lo1+lo2)/2;
  var df=Math.max(Math.abs(la1-la2),Math.abs(lo1-lo2));
  z=df>0.08?11:(df>0.04?12:(df>0.02?13:(df>0.009?14:15)));
}
function zm(d){z=Math.max(10,Math.min(18,z+d));draw();}
function draw(){
  if(!w||!ly||!pins)return;
  w.style.background='#ebe8e1';
  var W=w.clientWidth||360,H=w.clientHeight||640,c=l2t(cLat,cLon,z);
  var x0=c.x-W/512,y0=c.y-H/512,tx0=Math.floor(x0),ty0=Math.floor(y0);
  var tx1=Math.floor(c.x+W/512),ty1=Math.floor(c.y+H/512);
  var keep=new Set();
  for(var tx=tx0;tx<=tx1;tx++)for(var y=ty0;y<=ty1;y++){
    if(y<0||y>=(1<<z))continue;
    var wx=((tx%(1<<z))+(1<<z))%(1<<z),k=z+'/'+wx+'/'+y;
    keep.add(k);var img=tileMap.get(k);
    if(!img){
      img=document.createElement('img');
      img.src=U1+z+'/'+wx+'/'+y+'.png';
      img.style.cssText='position:absolute;width:256px;height:256px;pointer-events:none';
      ly.appendChild(img);tileMap.set(k,img);
    }
    img.style.left=Math.round((tx-x0)*256)+'px';
    img.style.top=Math.round((y-y0)*256)+'px';
  }
  tileMap.forEach((im,k)=>{if(!keep.has(k)){im.remove();tileMap.delete(k);}});
  pins.innerHTML='';
  var addPin=(la,lo,htm)=>{
    var p=l2t(la,lo,z);
    var px=Math.round((p.x-x0)*256);
    var py=Math.round((p.y-y0)*256);
    var el=document.createElement('div');
    var dot='🟢🔴🟡'.includes(htm);
    if(dot){
      var c=htm==='🟢'?'#22c55e':(htm==='🔴'?'#ef4444':'#f59e0b');
      el.style.cssText='position:absolute;left:'+px+'px;top:'+py+'px;transform:translate(-50%,-50%);width:14px;height:14px;border-radius:50%;background:'+c+';border:3px solid #fff';
    }else{
      el.style.cssText='position:absolute;left:'+px+'px;top:'+py+'px;transform:translate(-50%,-50%);font-size:20px';
      el.innerHTML=htm;
    }
    pins.appendChild(el);
  };
  pts.forEach((p,i)=>{if(p&&p.lat)addPin(p.lat,p.lon,i===0?'🟢':'🔴');});
  freeCars.forEach(fc=>{if(fc.lat)addPin(fc.lat,fc.lon,'🚕');});
  if(carPt&&carPt.lat)addPin(carPt.lat,carPt.lon,'🚖');
  var s2=document.getElementById('st2');if(s2)s2.textContent='v1.10 z'+z;
}
function getGps(move){
  if(!navigator.geolocation)return;
  navigator.geolocation.getCurrentPosition(pos=>{
    cLat=pos.coords.latitude;cLon=pos.coords.longitude;
    if(move&&pts&&pts.at(0)&&!pts.at(0).txt){pts.at(0).lat=cLat;pts.at(0).lon=cLon;if(typeof revGeo==='function')revGeo(0);}
    draw();
  });
}
var drag=false,sx=0,sy=0,pD0=0;
if(w){
  w.style.touchAction='none';
  w.addEventListener('pointerdown',e=>{if(e.target.tagName!=='BUTTON'&&e.target.tagName!=='INPUT'){drag=true;sx=e.clientX;sy=e.clientY;}});
  window.addEventListener('pointermove',e=>{if(!drag)return;var c=l2t(cLat,cLon,z);var nl=t2l(c.x-(e.clientX-sx)/256,c.y-(e.clientY-sy)/256,z);cLat=nl.lat;cLon=nl.lon;sx=e.clientX;sy=e.clientY;draw();});
  window.addEventListener('pointerup',()=>{if(drag){drag=false;if(typeof onPinMove==='function')onPinMove();}});
  w.addEventListener('touchstart',e=>{if(e.touches.length===2){drag=false;pD0=Math.hypot(e.touches.item(0).clientX-e.touches.item(1).clientX,e.touches.item(0).clientY-e.touches.item(1).clientY);}});
  w.addEventListener('touchmove',e=>{if(e.touches.length===2&&pD0>0){var d2=Math.hypot(e.touches.item(0).clientX-e.touches.item(1).clientX,e.touches.item(0).clientY-e.touches.item(1).clientY);if(d2/pD0>1.25){zm(1);pD0=d2;}else if(d2/pD0<0.8){zm(-1);pD0=d2;}}});
}
