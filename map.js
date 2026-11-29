var yxBlocked=false,cLat=56.8389,cLon=60.6057;
var z=15,fleet=[],carPt=null;
var w=document.getElementById('w');
var ly=document.getElementById('ly');
var rt=document.getElementById('rt');
var U1='https://'+'core-renderer-tiles.'+
  'maps.yandex.net/tiles?l=map&'+
  'v=21.06.10-0&scale=1&lang=ru_RU';
var U2='https://'+'tile.openstreetmap.org/';
function getEY(){return yxBlocked?0:0.0818191908426;}
function l2t(la,lo,zm){
  var n=Math.pow(2,zm),r=la*Math.PI/180;
  var e=getEY(),s=e*Math.sin(r);
  var k=Math.pow((1-s)/(1+s),e/2);
  var lg=Math.log(Math.tan(Math.PI/4+r/2)*k);
  return {x:(lo+180)/360*n,y:(1-lg/Math.PI)/2*n};
}
function t2l(tx,ty,zm){
  var n=Math.pow(2,zm),lo=tx/n*360-180,e=getEY();
  var g=Math.exp(Math.PI*(1-2*ty/n));
  var r=2*Math.atan(g)-Math.PI/2;
  for(var i=0;i<6;i++){
    var s=e*Math.sin(r);
    var k=Math.pow((1-s)/(1+s),e/2);
    r=2*Math.atan(g/k)-Math.PI/2;
  }
  return {lat:r*180/Math.PI,lon:lo};
}
function t2px(la,lo){
  var c=l2t(cLat,cLon,z),p=l2t(la,lo,z);
  return {
    x:w.clientWidth/2+(p.x-c.x)*256,
    y:w.clientHeight/2+(p.y-c.y)*256
  };
}
function zm(d){z=Math.max(10,Math.min(18,z+d));draw();}
function draw(){
  if(!w||!ly)return;
  var W=w.clientWidth,H=w.clientHeight;
  var c=l2t(cLat,cLon,z),n=Math.pow(2,z);
  var x0=Math.floor(c.x-W/512)-1;
  var x1=Math.floor(c.x+W/512)+1;
  var y0=Math.floor(c.y-H/512)-1;
  var y1=Math.floor(c.y+H/512)+1;
  ly.innerHTML='';
  for(var tx=x0;tx<=x1;tx++){
    for(var ty=y0;ty<=y1;ty++){
      if(ty<0||ty>=n)continue;
      var wx=((tx%n)+n)%n;
      var im=document.createElement('img');
      var lx=Math.round(W/2+(tx-c.x)*256);
      var ty2=Math.round(H/2+(ty-c.y)*256);
      im.style.cssText='position:absolute;'+
        'width:256px;height:256px;'+
        'left:'+lx+'px;top:'+ty2+'px';
      if(yxBlocked)im.src=U2+z+'/'+wx+'/'+ty+'.png';
      else{
        im.src=U1+'&x='+wx+'&y='+ty+'&z='+z;
        im.onerror=function(){
          yxBlocked=true;this.onerror=null;
          this.src=U2+z+'/'+wx+'/'+ty+'.png';
        };
      }
      ly.appendChild(im);
    }
  }
  if(!rt)return;var sh='',ap=new Array();
  if(typeof pts!=='undefined')pts.forEach(function(p,i){
    if(p&&p.lat&&p.lon){
      var q=t2px(p.lat,p.lon);ap.push(q.x+','+q.y);
      var cl=i===0?'#16a34a':
        (i===pts.length-1?'#dc2626':'#eab308');
      sh+='<circle cx="'+q.x+'" cy="'+q.y+
        '" r="8" fill="'+cl+
        '" stroke="#fff" stroke-width="3"/>';
    }
  });
  if(ap.length>1)sh='<polyline points="'+ap.join(' ')+
    '" fill="none" stroke="#2563eb" '+
    'stroke-width="4" stroke-linecap="round"/>'+sh;
  if(Array.isArray(fleet))fleet.forEach(function(f){
    if(f&&f.la&&f.lo){var q=t2px(f.la,f.lo);
      sh+='<text x="'+q.x+'" y="'+q.y+
        '" font-size="18" text-anchor="middle">🚕</text>';}
  });
  if(carPt&&carPt.la&&carPt.lo){
    var q2=t2px(carPt.la,carPt.lo);
    sh+='<text x="'+q2.x+'" y="'+q2.y+
      '" font-size="22" text-anchor="middle">🚖</text>';
  }
  rt.innerHTML=sh;
}
var drag=false,moved=false,userDragged=false;
var sx=0,sy=0,gpsWid=null;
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
  cLat=nl.lat;cLon=nl.lon;sx=e.clientX;sy=e.clientY;
  draw();
});
window.addEventListener('pointerup',function(){
  if(drag){drag=false;
    if(moved&&typeof onPinMove==='function')onPinMove();}
});
var pDist=0;
w.addEventListener('touchstart',function(e){
  if(e.touches.length===2){drag=false;
    pDist=Math.hypot(
      e.touches.item(0).clientX-e.touches.item(1).clientX,
      e.touches.item(0).clientY-e.touches.item(1).clientY);
  }
},{passive:true});
w.addEventListener('touchmove',function(e){
  if(e.touches.length===2&&pDist>0){
    var nd=Math.hypot(
      e.touches.item(0).clientX-e.touches.item(1).clientX,
      e.touches.item(0).clientY-e.touches.item(1).clientY);
    if(nd/pDist>1.2){zm(1);pDist=nd;}
    else if(nd/pDist<0.82){zm(-1);pDist=nd;}
  }
},{passive:true});
function applyGpsPos(la,lo,move,first){
  cLat=la;cLon=lo;
  if(move&&typeof pts!=='undefined'&&pts.at(0)){
    pts.at(0).lat=la;pts.at(0).lon=lo;
    if(first){pts.at(0).txt='';
      if(typeof setPinIdx==='function')setPinIdx(1);}
    if(typeof updPrices==='function')updPrices();
    if(typeof revGeo==='function')revGeo(0);
  }
  draw();
}
function getGps(move){
  if(typeof actId!=='undefined'&&actId)move=false;
  if(!navigator.geolocation)return;
  userDragged=false;var fastDone=false;
  navigator.geolocation.getCurrentPosition(function(p){
    fastDone=true;
    applyGpsPos(p.coords.latitude,p.coords.longitude,move,true);
  },function(){},{enableHighAccuracy:false,maximumAge:60000,timeout:2500});
  navigator.geolocation.getCurrentPosition(function(p){
    if(!userDragged)
      applyGpsPos(p.coords.latitude,p.coords.longitude,move,!fastDone);
  },function(){draw();},{enableHighAccuracy:true,maximumAge:0,timeout:8000});
}
window.addEventListener('resize',draw);draw();
