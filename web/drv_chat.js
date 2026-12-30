(function(){
  if(window._drvChatInit) return; window._drvChatInit = true;
  var _lastId = 0, _curOid = 0, slot = document.createElement('div');
  slot.id = 'drvChatSlot'; slot.style.display = 'none';
  var ab = document.getElementById('actBox');
  if(ab && ab.parentNode) ab.parentNode.insertBefore(slot, ab.nextSibling);
  slot.innerHTML = "<div class='card' style='border:1px solid #3b82f6;margin-top:8px;background:#0f172a;padding:8px;border-radius:10px'><div style='font-size:13px;font-weight:700;color:#93c5fd;margin-bottom:6px'>💬 Чат с пассажиром</div><div id='drvChatBox' style='max-height:140px;overflow-y:auto;margin-bottom:8px;background:#0b1220;padding:8px;border-radius:10px'></div><div style='display:flex;gap:5px;margin-bottom:8px'><button type='button' class='gy' style='padding:6px;margin:0;font-size:12px' onclick='sendDrvChat(_drvCurOid(),this.textContent)'>Подъезжаю</button><button type='button' class='gy' style='padding:6px;margin:0;font-size:12px' onclick='sendDrvChat(_drvCurOid(),this.textContent)'>Я на месте</button><button type='button' class='gy' style='padding:6px;margin:0;font-size:12px' onclick='sendDrvChat(_drvCurOid(),this.textContent)'>Где вы?</button></div><div style='display:flex;gap:6px'><input id='drvChatInp' type='text' placeholder='Написать пассажиру...' style='margin:0;padding:10px;font-size:15px'><button type='button' class='b' style='width:auto;margin:0;padding:10px 16px' onclick='sendDrvChatInp()'>➤</button></div></div>";
  window._drvCurOid = function(){ return window._myOrder ? Number(window._myOrder.oid) : 0; };
  function _cApi(body){ return fetch('/api_post', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)}).then(function(r){ return r.json(); }); }
  window.sendDrvChat = async function(oid, txt){
    txt = String(txt || '').trim(); if(!txt || !oid) return;
    var inp = document.getElementById('drvChatInp'); if(inp) inp.value = '';
    try{ await _cApi({act:'chat_send', oid:Number(oid), sender:'drv', text:txt}); await pollDrvChat(oid); }catch(e){}
  };
  window.sendDrvChatInp = function(){ var inp = document.getElementById('drvChatInp'), oid = window._drvCurOid(); if(oid && inp) sendDrvChat(oid, inp.value); };
  var inpEl = document.getElementById('drvChatInp'); if(inpEl) inpEl.onkeydown = function(e){ if(e.key === 'Enter') window.sendDrvChatInp(); };
  window.pollDrvChat = async function(oid){
    var box = document.getElementById('drvChatBox'); if(!box || !oid) return;
    try{
      var j = await _cApi({act:'chat_get', oid:Number(oid)});
      var list = (j && j.msgs) || [];
      box.innerHTML = list.length ? list.map(function(m){
        var tm = new Date(m.ts * 1000).toLocaleTimeString('ru-RU', {hour:'2-digit', minute:'2-digit'});
        return "<div style='padding:6px 10px;border-radius:10px;margin:4px 0;font-size:13px;" + (m.sender === 'drv' ? "background:#1d4ed8;color:#fff;margin-left:18%" : "background:#334155;color:#f8fafc;margin-right:18%") + "'>" + String(m.text).replace(/</g,'&lt;') + " <span style='font-size:10px;opacity:.7'>" + tm + "</span></div>";
      }).join("") : "<div class='muted' style='font-size:12px'>Сообщений пока нет</div>";
      box.scrollTop = box.scrollHeight;
      if(list.length){ var last = list[list.length - 1]; if(last.id > _lastId){ if(_lastId > 0 && last.sender === 'pax' && typeof chimeAndSpeak==='function') chimeAndSpeak("Сообщение от пассажира: " + last.text); _lastId = last.id; } }
    }catch(e){}
  };
  setInterval(function(){ var oid = window._drvCurOid(); if(oid){ if(_curOid !== oid){ _curOid = oid; _lastId = 0; } slot.style.display = 'block'; pollDrvChat(oid); } else { _curOid = 0; _lastId = 0; slot.style.display = 'none'; } }, 1500);
})();