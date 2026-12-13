import os, re, shutil

dl = '/opt/taxi/web/'
bak = dl + 'bak_work/prod_v220/'
os.makedirs(bak, exist_ok=True)
for fn in ('index.html', 'map.js', 'order.js', 'sync.js'):
    shutil.copyfile(dl + fn, bak + fn)

mp = open(dl + 'map.js', encoding='utf-8').read()
url_hook = (
    "var _qp=new URLSearchParams(location.search);"
    "var _qlat=parseFloat(_qp.get('lat')),_qlon=parseFloat(_qp.get('lon'));"
    "if(!isNaN(_qlat)&&!isNaN(_qlon)){window.uPos=[_qlat,_qlon];clat=_qlat;clon=_qlon;z=17;saveLp(clat,clon);"
    "try{localStorage.setItem('ns_tg_geo_ok','1');localStorage.setItem('ns_last_gps',JSON.stringify({lat:clat,lon:clon}));}catch(e){}}\n"
)
if '_qp=new URLSearchParams' not in mp:
    mp = url_hook + mp

a1 = 'catch(e){}return;}'
st = mp.find(a1)
en = mp.find('userDragged=false;')
if st != -1 and en > st and 'if(window.uPos){clat=' not in mp:
    st += len(a1)
    fast_ret = (
        "\nif(window.uPos){clat=window.uPos[0];clon=window.uPos[1];z=17;saveLp(clat,clon);"
        "if((typeof actId==='undefined'||!actId)&&typeof pts!=='undefined'&&pts[0]){pts[0].lat=clat;pts[0].lon=clon;pts[0].txt='';var i0=document.getElementById('in0');if(i0)i0.value='';if(typeof setPinIdx==='function')setPinIdx(0);if(typeof revGeo==='function')revGeo(0);if(typeof renderPts==='function')renderPts();}"
        "draw();return;}\n"
    )
    mp = mp[:st] + fast_ret + mp[en:]

mp = re.sub(r'v2\.\d+', 'v2.53', mp)
open(dl + 'map.js', 'w', encoding='utf-8').write(mp)

op = open(dl + 'order.js', encoding='utf-8').read()
mig = "try{if(!localStorage.getItem('ns_v253')){localStorage.removeItem('ns_ords');localStorage.setItem('ns_v253','1');}}catch(e){}\n"
if 'ns_v253' not in op:
    op = mig + op

op = op.replace('},1100);', '},1600);', 1)
if 'ae.id.indexOf("in")===0' not in op:
    op = op.replace(
        'var box=document.getElementById(\'ptsBox\');if(!box)return;box.innerHTML="";',
        'var ae=document.activeElement;if(ae&&ae.id&&ae.id.indexOf("in")===0)return;var box=document.getElementById(\'ptsBox\');if(!box)return;box.innerHTML="";',
        1
    )

op = re.sub(r"var icTag=ic>0\?[^;]+;", "var icTag='';", op, count=1)

op = op.replace(
    "var cb=document.getElementById('cancelBtn');if(cb)cb.style.display='none';",
    "var cb=document.getElementById('cancelBtn');if(cb)cb.style.display=(on&&(st==='new'||st==='acc'||st==='arr'||!st))?'block':'none';",
    1
)
op = op.replace(
    "setSearchUI(true);f.txt.textContent=",
    "setSearchUI(true);setRideUI(true,'new');f.txt.textContent=",
    1
)

clean_fn = (
    "function cleanGhostOrds(){try{"
    "var now=Date.now();"
    "actOrds=(actOrds||[]).filter(function(x){return x&&x.id&&x.st!=='canc'&&x.st!=='done'&&x.ts&&(now-Number(x.ts))<1800000;});"
    "if(actId&&!actOrds.some(function(x){return String(x.id)===String(actId);})){actId=actOrds.length?String(actOrds[0].id):null;}"
    "saveOrds();"
    "}catch(e){}}\n"
)
if 'function cleanGhostOrds' not in op:
    op = op.replace('function saveOrds(){', clean_fn + 'function saveOrds(){', 1)
    op = op.replace('renderOrdsBar();', 'cleanGhostOrds();renderOrdsBar();', 1)
    op = op.replace('if(actOrds.length>=2)', 'cleanGhostOrds();if(actOrds.length>=2)', 1)
    op = op.replace('id:oid,', 'id:oid,ts:Date.now(),', 1)

old_sel_block = re.search(r"function selOrd\(id\)\{[\s\S]*?syncChannel\(\);\}", op)
assert old_sel_block, "selOrd block not found"
new_sel_block = (
    "function selOrd(id){"
    "var cur=actOrds.find(function(x){return String(x.id)===String(id);});"
    "if(!cur)return;"
    "actId=String(cur.id);"
    "var _st=cur.st||'new';"
    "pts=JSON.parse(JSON.stringify(cur.pts));"
    "if(cur.prc)lastP=cur.prc;"
    "if(cur.tar)tar=cur.tar;"
    "saveOrds();"
    "var stEl=document.getElementById('stTxt');"
    "if(stEl)stEl.textContent=(_st==='acc'?'🚕 Водитель едет к вам':(_st==='arr'?'📍 Водитель на месте':(_st==='ride'?'🛣 Вы в пути':'⏳ Ищем свободную машину...')));"
    "if(typeof setSearchUI==='function')setSearchUI(true);"
    "if(typeof setRideUI==='function')setRideUI(true,_st);"
    "var oo=document.getElementById('ordOk');if(oo&&cur.prc)oo.textContent='🚕 '+(cur.tar||'Эконом')+' · '+cur.prc+' ₽';"
    "var dc=document.getElementById('drvCard');if(dc)dc.style.display=(_st==='acc'||_st==='arr'||_st==='ride')?'block':'none';"
    "var cb=document.getElementById('cancelBtn');if(cb)cb.style.display=(_st==='new'||_st==='acc'||_st==='arr')?'block':'none';"
    "renderPts();draw();syncChannel();"
    "}"
)
op = op[:old_sel_block.start()] + new_sel_block + op[old_sel_block.end():]
open(dl + 'order.js', 'w', encoding='utf-8').write(op)

hp = open(dl + 'index.html', encoding='utf-8').read()
hp = re.sub(r'\?v=\d+', '?v=253', hp)
hp = re.sub(r'v2\.\d+', 'v2.53', hp)
open(dl + 'index.html', 'w', encoding='utf-8').write(hp)

gp = '/opt/taxi/geo_ext.py'
gs = open(gp, encoding='utf-8').read()
gs = re.sub(r"BASE_TEST\s*=\s*[^\n]+", "BASE_TEST = 'https://taxi' + chr(46) + 'magasin' + chr(46) + 'su/?v=253'", gs, count=1)
open(gp, 'w', encoding='utf-8').write(gs)
print("Боевая версия v2.53 подготовлена, бэкап в prod_v220 сохранён!")
