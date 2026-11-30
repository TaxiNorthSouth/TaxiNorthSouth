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
