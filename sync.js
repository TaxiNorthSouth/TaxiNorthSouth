if(!/(^|\.)magasin\.su$/i.test(location.hostname))throw 0;
var _wTmr=null;
function stopWaitTimer(){if(_wTmr){clearInterval(_wTmr);_wTmr=null;}var wb=document.getElementById('waitBox');if(wb)wb.style.display='none';}
function startWaitTimer(t0){stopWaitTimer();var wb=document.getElementById('waitBox');if(!wb)return;wb.style.display='block';var s0=Number(t0)||Math.floor(Date.now()/1000);var tick=function(){var d=Math.max(0,Math.floor(Date.now()/1000)-s0),m=Math.floor(d/60),sc=d%60;wb.textContent='⏳ Ожидание: '+m+':'+(sc<10?'0':'')+sc;};tick();_wTmr=setInterval(tick,1000);}
function addChatMsg(who,txt){var cb=document.getElementById('chatBox');if(!cb||!txt)return;cb.style.display='block';var d=document.createElement('div');d.textContent=who+': '+txt;cb.appendChild(d);cb.scrollTop=cb.scrollHeight;}
function notifyPax(t){try{if(navigator.vibrate)navigator.vibrate(150);}catch(e){}}




var API_BASE = 'https://api.magasin.su';
async function sendCh(obj) {
  try {
    const r = await fetch(API_BASE, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(obj),
      signal: AbortSignal.timeout(6000)
    });
    if (r.ok) return await r.json();
  } catch (e) {}
  return null;
}
async function syncChannel() {
  try {
    const r = await fetch(API_BASE + '/state?t=' + Date.now(), { signal: AbortSignal.timeout(5000) });
    if (r.ok) {
      const st = await r.json();
      if (st && typeof applyState === 'function') applyState(st);
      return st;
    }
  } catch (e) {}
  return null;
}
async function loadCab() {
  const box = document.getElementById('cabBody');
  const ph = localStorage.getItem('web_ph') || '';
  if (!box || !ph) return;
  box.innerHTML = '⏳ Загружаем данные...';
  const rid = 'c' + Math.random().toString(36).slice(2, 8);
  await sendCh({ act: 'cab', ph: ph, rid: rid });
  for (let i = 0; i < 12; i++) {
    await new Promise(r => setTimeout(r, 800));
    const st = await syncChannel();
    if (st && st[rid]) {
      const d = st[rid];
      let h = `<div style="margin-bottom:10px"><b>Телефон:</b> ${ph}</div>`;
      if (d.name) h += `<div style="margin-bottom:10px"><b>Имя:</b> ${d.name}</div>`;
      h += `<div style="margin-bottom:12px"><b>Поездок:</b> ${(d.hist || []).length}</div>`;
      if (d.hist && d.hist.length) {
        h += d.hist.map(x => `<div style="padding:8px;border:1px solid #eee;border-radius:10px;margin-bottom:6px;font-size:13px"><b>${x[0]}</b><br>${x[1]} → ${x[2]}<br><b>${x[3]}</b></div>`).join('');
      } else {
        h += '<div style="color:#888;font-size:13px">История поездок пока пуста</div>';
      }
      box.innerHTML = h;
      return;
    }
  }
  box.innerHTML = `<div style="margin-bottom:10px"><b>Телефон:</b> ${ph}</div><div style="color:#888;font-size:13px">Нет сохранённой истории или сервер обновляется</div>`;
}
