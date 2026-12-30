(function(){
  if(window._paxChatBound) return; window._paxChatBound = true;
  var _lastId = 0, _curOid = 0;
  function _getOid(){ var o = Number(window.curOid || window._curOid || (window._curOrd && window._curOrd.oid) || 0); if(!o){ try{ var r = JSON.parse(localStorage.getItem("ns_ride")||"{}"); o = Number(r.oid||r.id||0); }catch(e){} } return o; }
  window.sendChat = async function(presetTxt){
    var inp = document.getElementById('chatInp');
    var txt = String(presetTxt || (inp && inp.value) || '').trim();
    var oid = _getOid();
    if(!txt || !oid) return;
    if(!presetTxt && inp) inp.value = '';
    try{
      if(typeof apiPost === 'function'){
        await apiPost({act:'chat_send', oid:oid, sender:'pax', text:txt});
        await window.pollPaxWebChat(oid);
      }
    }catch(e){}
  };
  var inpEl = document.getElementById('chatInp');
  if(inpEl) inpEl.onkeydown = function(e){ if(e.key === 'Enter'){ e.preventDefault(); window.sendChat(); } };
  window.pollPaxWebChat = async function(oid){
    var box = document.getElementById('chatBox');
    if(!box || !oid || typeof apiPost !== 'function') return;
    try{
      var j = await apiPost({act:'chat_get', oid:Number(oid)});
      var list = (j && j.msgs) || [];
      box.style.display = 'block';
      box.innerHTML = list.length ? list.map(function(m){
        var tm = new Date(m.ts * 1000).toLocaleTimeString('ru-RU', {hour:'2-digit', minute:'2-digit'});
        return "<div style='padding:5px 9px;border-radius:9px;margin:3px 0;font-size:12px;" + (m.sender === 'pax' ? "background:#dcfce7;color:#14532d;margin-left:18%" : "background:#f1f5f9;color:#0f172a;margin-right:18%") + "'>" + String(m.text).replace(/</g,'&lt;') + " <span style='font-size:10px;opacity:.65'>" + tm + "</span></div>";
      }).join("") : "<div style='font-size:11px;color:#64748b'>Чат с водителем открыт</div>";
      box.scrollTop = box.scrollHeight;
      if(list.length){ var last = list[list.length - 1]; if(_lastId > 0 && last.id > _lastId && last.sender === "drv"){ try{ var st=document.getElementById("st"); if(st) st.textContent="💬 Водитель: "+last.text; }catch(e){} } _lastId = last.id; }
    }catch(e){}
  };
  setInterval(function(){
    var oid = _getOid();
    if(oid){ if(_curOid !== oid){ _curOid = oid; _lastId = 0; } window.pollPaxWebChat(oid); }
    else { _curOid = 0; _lastId = 0; }
  }, 2000);
})();