(function(){
  if(window._syChatOk) return; window._syChatOk = true;
  var lastId = 0, isOpen = false, curOid = 0;
  function beep(){ try{ var C = window.AudioContext || window.webkitAudioContext; if(C){ var c = window._pCtx || (window._pCtx = new C()); if(c.state === 'suspended') c.resume(); var g = c.createGain(), o = c.createOscillator(); o.connect(g); g.connect(c.destination); o.frequency.value = 960; g.gain.value = 0.25; o.start(); o.stop(c.currentTime + 0.22); } if(navigator.vibrate) navigator.vibrate([180,90,180]); }catch(e){} }
  var st = document.createElement('style'); st.textContent = '#syChatBtn{position:fixed;right:12px;top:165px;z-index:9500;background:#2563eb;color:#fff;border:2px solid #fff;border-radius:24px;padding:10px 14px;font-weight:700;font-size:13px;box-shadow:0 4px 14px rgba(0,0,0,.35);cursor:pointer;display:none;touch-action:none;user-select:none}#syChatPop{display:none;position:fixed;inset:0;background:rgba(2,6,23,.82);z-index:99998;padding:12px}#syChatWin{max-width:460px;margin:18px auto;background:#fff;color:#0f172a;border-radius:14px;padding:12px;display:flex;flex-direction:column;height:74vh}#syChatMsgs{flex:1;overflow-y:auto;border:1px solid #e2e8f0;border-radius:10px;padding:8px;margin:8px 0;background:#f8fafc;display:flex;flex-direction:column;gap:6px}.sy-m1{align-self:flex-end;background:#2563eb;color:#fff;padding:8px 11px;border-radius:12px 12px 2px 12px;max-width:82%;font-size:14px}.sy-m2{align-self:flex-start;background:#e2e8f0;color:#0f172a;padding:8px 11px;border-radius:12px 12px 12px 2px;max-width:82%;font-size:14px}'; document.head.appendChild(st);
  var btn = document.createElement('button'); btn.id = 'syChatBtn'; btn.type = 'button'; btn.textContent = '💬 Чат'; document.body.appendChild(btn);
  var pop = document.createElement('div'); pop.id = 'syChatPop'; pop.innerHTML = '<div id="syChatWin"><div style="display:flex;justify-content:space-between;align-items:center"><b>💬 Чат по заказу #<span id="syChatOid"></span></b><button type="button" id="syChatCls" style="background:#e2e8f0;border:none;border-radius:8px;padding:6px 12px;font-weight:700">✕</button></div><div id="syChatMsgs"></div><div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:6px"><button type="button" class="sy-q" style="font-size:12px;padding:6px 9px;border-radius:8px;border:1px solid #cbd5e1;background:#f1f5f9">Уже выхожу</button><button type="button" class="sy-q" style="font-size:12px;padding:6px 9px;border-radius:8px;border:1px solid #cbd5e1;background:#f1f5f9">У подъезда</button><button type="button" class="sy-q" style="font-size:12px;padding:6px 9px;border-radius:8px;border:1px solid #cbd5e1;background:#f1f5f9">Подождите 2 мин</button></div><div style="display:flex;gap:6px"><input id="syChatInp" type="text" placeholder="Сообщение водителю..." style="flex:1;padding:10px;border:1px solid #cbd5e1;border-radius:10px;font-size:15px"><button type="button" id="syChatSnd" style="background:#16a34a;color:#fff;border:none;border-radius:10px;padding:0 16px;font-weight:700">➤</button></div></div>'; document.body.appendChild(pop);
  var sx = 0, sy = 0, bx = 0, by = 0, mv = false;
  btn.addEventListener('touchstart', function(e){ var t = e.touches[0], r = btn.getBoundingClientRect(); sx = t.clientX; sy = t.clientY; bx = r.left; by = r.top; mv = false; }, {passive:true});
  btn.addEventListener('touchmove', function(e){ var t = e.touches[0], dx = t.clientX - sx, dy = t.clientY - sy; if(Math.abs(dx) > 6 || Math.abs(dy) > 6) mv = true; if(mv){ btn.style.left = Math.max(6, Math.min(window.innerWidth - btn.offsetWidth - 6, bx + dx)) + 'px'; btn.style.top = Math.max(50, Math.min(window.innerHeight - btn.offsetHeight - 10, by + dy)) + 'px'; btn.style.right = 'auto'; } }, {passive:true});
  btn.onclick = function(){ if(mv){ mv = false; return; } isOpen = true; pop.style.display = 'block'; btn.style.background = '#2563eb'; btn.textContent = '💬 Чат'; loadMsgs(); };
  document.getElementById('syChatCls').onclick = function(){ isOpen = false; pop.style.display = 'none'; };
  pop.onclick = function(e){ if(e.target === pop){ isOpen = false; pop.style.display = 'none'; } };
  async function sendTxt(t){ t = String(t || '').trim(); if(!t || !curOid) return; document.getElementById('syChatInp').value = ''; try{ var r = await fetch('/chat_send?oid=' + Number(curOid) + '&sender=pax&text=' + encodeURIComponent(t) + '&t=' + Date.now(), {cache:'no-store'}); if(r.ok) await loadMsgs(); }catch(e){} }
  document.getElementById('syChatSnd').onclick = function(){ sendTxt(document.getElementById('syChatInp').value); };
  document.getElementById('syChatInp').onkeydown = function(e){ if(e.key === 'Enter') sendTxt(this.value); };
  pop.querySelectorAll('.sy-q').forEach(function(b){ b.onclick = function(){ sendTxt(b.textContent); }; });
  async function loadMsgs(){
    if(!curOid) return;
    try{
      var r = await fetch('/chat_get?oid=' + Number(curOid) + '&t=' + Date.now(), {cache:'no-store'});
      if(!r.ok) return;
      var j = await r.json(), list = (j && j.msgs) || [], box = document.getElementById('syChatMsgs');
      box.innerHTML = list.length ? list.map(function(m){ var tm = new Date(m.ts * 1000).toLocaleTimeString('ru-RU', {hour:'2-digit', minute:'2-digit'}); return '<div class="' + (m.sender === 'pax' ? 'sy-m1' : 'sy-m2') + '">' + String(m.text).replace(/</g,'&lt;') + ' <span style="font-size:10px;opacity:.7">' + tm + '</span></div>'; }).join('') : '<div style="color:#64748b;text-align:center;margin-top:20px;font-size:13px">Напишите водителю, если нужно уточнить место подачи</div>';
      box.scrollTop = box.scrollHeight;
      if(list.length){ var last = list[list.length - 1]; if(last.id > lastId){ if(lastId > 0 && last.sender === 'drv'){ beep(); if(!isOpen){ btn.style.background = '#dc2626'; btn.textContent = '💬 Сообщение!'; } } lastId = last.id; } }
    }catch(e){}
  }
  function normPh(v){ var d = String(v||'').replace(/\D+/g,''); return d.length >= 10 ? d.slice(-10) : d; }
  setInterval(async function(){
    try{
      var ph10 = normPh(localStorage.getItem('ns_ph') || localStorage.getItem('ph') || '');
      var r = await fetch('/api_feed?t=' + Date.now(), {cache:'no-store'});
      if(!r.ok) return;
      var f = await r.json(), act = Array.isArray(f.active) ? f.active : [];
      var my = ph10 ? act.find(function(x){ return x && normPh(x.ph || x.phone) === ph10; }) : null;
      if(!my && act.length) my = act[0];
      if(my && my.oid){ if(curOid !== Number(my.oid)){ curOid = Number(my.oid); lastId = 0; document.getElementById('syChatOid').textContent = curOid; } btn.style.display = 'block'; loadMsgs(); }
      else { curOid = 0; btn.style.display = 'none'; if(isOpen){ isOpen = false; pop.style.display = 'none'; } }
    }catch(e){}
  }, 1500);
})();