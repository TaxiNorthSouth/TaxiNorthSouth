var TG_BASE='https://'+'api.telegram.org/bot8303393179:AAHgL4Q9C5N0-3g-p8qH3vT2rK9xW1mZ4yL/';
var SYNC_CH='-1002530541928';
async function tgFetch(p){
  var u=TG_BASE+p;
  try{var r=await fetch(u,{signal:AbortSignal.timeout(1500)});if(r.ok)return await r.json();}catch(e){}
  var g=['https://'+'://codetabs.com'];
  for(var i=0;i<g.length;i++){try{var r2=await fetch(g[i]+encodeURIComponent(u),{signal:AbortSignal.timeout(2500)});if(r2.ok)return await r2.json();}catch(e){}}
  return null;
}
async function sendCh(obj){return await tgFetch('sendMessage?chat_id='+SYNC_CH+'&text='+encodeURIComponent(JSON.stringify(obj)));}
async function syncChannel(){
  try{
    var curObj=null;
    try{var r0=await fetch('./state.json?t='+Date.now(),{signal:AbortSignal.timeout(2000)});if(r0.ok)curObj=await r0.json();}catch(e){}
    if(!curObj){var j=await tgFetch('getChat?chat_id='+SYNC_CH+'&t='+Date.now());if(j&&j.ok&&j.result&&j.result.description)curObj=JSON.parse(j.result.description);}
    if(!curObj)return;
    if(curObj.fleet){
      var fc=document.getElementById('fcnt');if(fc)fc.textContent='· 🟢 На линии: '+(curObj.fleet.cnt??0);
      freeCars=curObj.fleet.cars||[];if(!actId)draw();
    }
    if(actId){
      var od=curObj['o'+actId]||curObj['taxi_ns_out_'+actId];
      if(od){
        var sc=od.s||od.st,tx=od.t||od.text||'',la=od.la||od.lat,lo=od.lo||od.lon;
        setRideUI(['acc','arr','riding'].includes(sc),od);
        var ob=document.getElementById('outBtn');if(ob)ob.style.display=(sc==='acc'||sc==='arr')?'block':'none';
        if(la&&lo){carPt={lat:la,lon:lo};var tp=(sc==='riding'&&pts.length>1)?pts[pts.length-1]:pts;if(tp&&tp.lat)fitPair(la,lo,tp.lat,tp.lon);else{cLat=la;cLon=lo;}draw();}
        if(tx&&st)st.textContent=tx;
        if(sc==='done'||sc==='canc')setTimeout(()=>resetOrderUI(tx||'Поездка завершена'),1800);
      }
    }else setRideUI(false,null);
  }catch(e){}
}
renderPts();syncAuthPhone();draw();getGps(false);syncChannel();setInterval(syncChannel,2500);
