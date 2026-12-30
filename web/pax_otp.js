(function(){
  if(window._syPaxCabOtpV3) return; window._syPaxCabOtpV3 = true;

  function normPh(v){
    var d = String(v || '').replace(/\D+/g, '');
    if(d.length === 11 && (d[0] === '7' || d[0] === '8')) return '7' + d.slice(1);
    if(d.length === 10 && d[0] === '9') return '7' + d;
    return d;
  }

  // 1. Очищаем неподтверждённый номер и следим, чтобы на кнопке вверху не горели чужие цифры
  function syncTopBtn(){
    var saved = normPh(localStorage.getItem('ns_ph') || localStorage.getItem('ph') || '');
    var tok = saved ? (localStorage.getItem('ns_pax_tok_' + saved) || '') : '';
    if(!tok){
      localStorage.removeItem('ns_ph');
      localStorage.removeItem('ph');
      var topBtn = document.getElementById('cabTopBtn') || document.querySelector('[onclick*="openCab"]');
      if(topBtn && /7172|\d{4}/.test(topBtn.textContent || '')){
        topBtn.innerHTML = '👤 Войти';
      }
    }
  }
  syncTopBtn();
  setInterval(syncTopBtn, 600);

  // 2. Запрет заказа без подтверждённого телефона
  var _origSendOrder = window.sendOrder;
  window.sendOrder = function(){
    var ph = normPh(localStorage.getItem('ns_ph') || localStorage.getItem('ph') || '');
    var tok = ph ? (localStorage.getItem('ns_pax_tok_' + ph) || '') : '';
    if(ph.length < 11 || ph === '70000000000' || tok.length < 5){
      localStorage.removeItem('ns_ph'); localStorage.removeItem('ph');
      var st = document.getElementById('st');
      if(st) st.textContent = '🔒 Сначала подтвердите номер телефона';
      if(typeof openCab === 'function') openCab();
      return;
    }
    return _origSendOrder ? _origSendOrder.apply(this, arguments) : null;
  };
  // 3. При нажатии "Выйти" удаляем токен подтверждения
  var _origLogout = window.logoutPaxCab;
  window.logoutPaxCab = function(){
    var cur = normPh(localStorage.getItem('ns_ph') || '');
    if(cur) localStorage.removeItem('ns_pax_tok_' + cur);
    localStorage.removeItem('ns_ph');
    localStorage.removeItem('ph');
    if(_origLogout) _origLogout.apply(this, arguments);
    syncTopBtn();
  };

  // 4. Аккуратная проверка кода в paxCabModal
  var _origSendCab = window.sendCab;
  window.sendCab = async function(){
    var ov = document.getElementById('paxCabModal');
    var inp = ov ? ov.querySelector('input') : null;
    var ph = normPh((inp ? inp.value : '') || localStorage.getItem('ns_ph') || '');

    if(ph.length < 11 || ph === '70000000000'){
      localStorage.removeItem('ns_ph');
      localStorage.removeItem('ph');
      return;
    }

    var tok = localStorage.getItem('ns_pax_tok_' + ph) || '';
    if(tok){
      try{
        var cr = await fetch('/auth_check?token=' + encodeURIComponent(tok) + '&t=' + Date.now(), {cache:'no-store'});
        var cj = await cr.json();
        if(cj && cj.ok && normPh(cj.phone) === ph){
          localStorage.setItem('ns_ph', '+' + ph);
          if(_origSendCab) return _origSendCab.apply(this, arguments);
          return;
        }
      }catch(e){}
      localStorage.removeItem('ns_pax_tok_' + ph);
    }

    localStorage.removeItem('ns_ph');
    localStorage.removeItem('ph');
    if(!ov) return;

    var card = ov.firstElementChild || ov;
    // Убираем надпись "Загружаем историю..."
    Array.from(card.childNodes).forEach(function(n){
      if(n.nodeType === 3 && n.textContent.indexOf('Загружаем') !== -1) n.textContent = '';
      if(n.nodeType === 1 && n.id !== 'syPaxOtpBox' && (n.textContent || '').indexOf('Загружаем') !== -1 && !n.querySelector('button')) n.style.display = 'none';
    });

    var box = document.getElementById('syPaxOtpBox');
    if(!box){
      box = document.createElement('div');
      box.id = 'syPaxOtpBox';
      box.style.cssText = 'box-sizing:border-box;width:100%;margin-top:14px;padding:14px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:14px;text-align:center';
      card.appendChild(box);
    }

    box.innerHTML = '<div style="color:#2563eb;font-size:14px;font-weight:600">⏳ Отправляем код в мессенджер...</div>';

    var rr = await fetch('/auth_req?ph=' + ph + '&t=' + Date.now(), {cache:'no-store'});
    var rj = await rr.json();
    if(!rj || !rj.ok){
      box.innerHTML = '<div style="color:#dc2626;font-size:13px">' + ((rj && rj.err) || 'Ошибка запроса кода') + '</div>';
      return;
    }

    var tgUrl = rj.tg_bot ? ('https://' + 't.me/' + rj.tg_bot + '?start=auth') : '';
    var maxUrl = rj.max_bot ? ('https://' + 'max.ru/' + rj.max_bot) : '';
    var linksHtml = '';
    if(!rj.sent){
      linksHtml = '<div style="background:#fef3c7;color:#92400e;padding:10px;border-radius:10px;font-size:12px;margin-bottom:12px;line-height:1.4;text-align:left">' +
        'Чтобы получить код, откройте нашего бота в Telegram или MAX, нажмите «Старт» и отправьте свой контакт:' +
        '<div style="display:flex;gap:8px;margin-top:8px">' +
        (tgUrl ? '<a href="' + tgUrl + '" target="_blank" style="flex:1;text-align:center;padding:9px;background:#2563eb;color:#fff;border-radius:9px;text-decoration:none;font-weight:700;font-size:13px">📲 Telegram</a>' : '') +
        (maxUrl ? '<a href="' + maxUrl + '" target="_blank" style="flex:1;text-align:center;padding:9px;background:#7c3aed;color:#fff;border-radius:9px;text-decoration:none;font-weight:700;font-size:13px">💬 MAX</a>' : '') +
        '</div></div>';
    }

    box.innerHTML = linksHtml +
      '<div style="font-size:14px;font-weight:700;margin-bottom:4px;color:#0f172a">' +
      (rj.sent ? '✅ Код отправлен в мессенджер!' : 'Подтверждение номера') +
      '</div>' +
      '<div style="font-size:12px;color:#64748b;margin-bottom:10px">Введите 4 цифры из сообщения бота:</div>' +
      '<input id="otpPaxCode" type="tel" inputmode="numeric" maxlength="4" placeholder="••••" style="box-sizing:border-box;width:100%;max-width:190px;margin:0 auto 10px;display:block;padding:11px;font-size:24px;font-weight:800;text-align:center;letter-spacing:8px;border:2px solid #cbd5e1;border-radius:12px;background:#fff;color:#0f172a">' +
      '<button type="button" id="otpPaxBtn" style="box-sizing:border-box;width:100%;padding:12px;background:#16a34a;color:#fff;border:none;border-radius:12px;font-size:15px;font-weight:700;cursor:pointer">Подтвердить и войти</button>' +
      '<button type="button" id="otpResendBtn" style="box-sizing:border-box;width:100%;margin-top:8px;padding:9px;background:#f1f5f9;color:#334155;border:1px solid #cbd5e1;border-radius:10px;font-size:13px;font-weight:600;cursor:pointer">🔄 Отправить код повторно</button>' + '<div id="otpPaxErr" style="color:#dc2626;font-size:12px;margin-top:8px;font-weight:600"></div>';

    var cInp = document.getElementById('otpPaxCode');
    if(cInp) cInp.focus();

    document.getElementById('otpResendBtn').onclick = function(){ localStorage.setItem('ns_ph', '+' + ph); sendCab(); };
    document.getElementById('otpPaxBtn').onclick = async function(){
      var cVal = (document.getElementById('otpPaxCode').value || '').trim();
      var vr = await fetch('/auth_verify?ph=' + ph + '&code=' + encodeURIComponent(cVal) + '&t=' + Date.now(), {cache:'no-store'});
      var vj = await vr.json();
      if(vj && vj.ok && vj.token){
        localStorage.setItem('ns_pax_tok_' + ph, vj.token);
        localStorage.setItem('ns_ph', '+' + ph);
        box.remove();
        if(_origSendCab) _origSendCab();
      } else {
        document.getElementById('otpPaxErr').textContent = (vj && vj.err) || 'Неверный код';
      }
    };
  };
})();