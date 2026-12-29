(function(){
  if(window._syDrvOtpProd) return; window._syDrvOtpProd = true;

  function normPh(v){
    var d = String(v || '').replace(/\D+/g, '');
    if(d.length === 11 && (d[0] === '7' || d[0] === '8')) return '7' + d.slice(1);
    if(d.length === 10 && d[0] === '9') return '7' + d;
    return d;
  }

  // При нажатии кнопки "Выйти" удаляем токен подтверждения этого водителя
  document.addEventListener('click', function(e){
    var btn = e.target.closest ? e.target.closest('button') : null;
    if(!btn) return;
    var txt = (btn.textContent || '').trim();
    if(txt.indexOf('Выйти') !== -1 || txt.indexOf('Сменить') !== -1){
      var cur = normPh(localStorage.getItem('drv_ph') || (document.getElementById('phInp')||{}).value || '');
      if(cur) localStorage.removeItem('ns_drv_tok_' + cur);
      var oldBox = document.getElementById('otpDrvBox');
      if(oldBox) oldBox.remove();
    }
  }, true);

  var origDoLogin = window.doLogin;
  window.doLogin = async function(silent){
    var phInp = document.getElementById('phInp');
    var err = document.getElementById('errMsg');
    var ph = normPh((phInp ? phInp.value : '') || localStorage.getItem('drv_ph') || '');

    if(ph.length < 11){
      if(!silent && err){ err.textContent = '⚠️ Введите полный номер телефона'; err.style.display = 'block'; }
      return;
    }

    var tok = localStorage.getItem('ns_drv_tok_' + ph) || '';
    if(tok){
      try{
        var cr = await fetch('/auth_check?token=' + encodeURIComponent(tok) + '&t=' + Date.now(), {cache:'no-store'});
        var cj = await cr.json();
        if(cj && cj.ok && normPh(cj.phone) === ph){
          return origDoLogin ? origDoLogin(silent) : null;
        }
      }catch(e){}
      localStorage.removeItem('ns_drv_tok_' + ph);
    }

    // Если подтверждения нет — сбрасываем авто-вход и запрашиваем 4-значный код
    localStorage.removeItem('drv_ph');
    if(silent) return;

    if(err){ err.textContent = '⏳ Отправляем 4-значный код в Telegram / MAX...'; err.style.display = 'block'; }
    var rr = await fetch('/auth_req?ph=' + ph + '&t=' + Date.now(), {cache:'no-store'});
    var rj = await rr.json();
    if(!rj || !rj.ok){
      if(err){ err.textContent = '❌ ' + ((rj && rj.err) || 'Ошибка запроса кода'); err.style.display = 'block'; }
      return;
    }

    var authBox = document.getElementById('authBox') || document.body;
    var box = document.getElementById('otpDrvBox');
    if(!box){
      box = document.createElement('div');
      box.id = 'otpDrvBox';
      box.style.cssText = 'box-sizing:border-box;width:100%;margin-top:14px;padding:14px;background:#0f172a;border:1px solid #3b82f6;border-radius:14px;text-align:center';
      authBox.appendChild(box);
    }

    var tgUrl = rj.tg_bot ? ('https://' + 't.me/' + rj.tg_bot + '?start=auth') : '';
    var maxUrl = rj.max_bot ? ('https://' + 'max.ru/' + rj.max_bot) : '';
    var linksHtml = '';
    if(!rj.sent){
      linksHtml = '<div style="background:#1e293b;color:#fbbf24;padding:10px;border-radius:10px;font-size:12px;margin-bottom:12px;line-height:1.4;text-align:left">' +
        'Чтобы получить код, откройте нашего бота в Telegram или MAX, нажмите «Старт» и отправьте свой контакт:' +
        '<div style="display:flex;gap:8px;margin-top:8px">' +
        (tgUrl ? '<a href="' + tgUrl + '" target="_blank" style="flex:1;text-align:center;padding:9px;background:#2563eb;color:#fff;border-radius:9px;text-decoration:none;font-weight:700;font-size:13px">📲 Telegram</a>' : '') +
        (maxUrl ? '<a href="' + maxUrl + '" target="_blank" style="flex:1;text-align:center;padding:9px;background:#7c3aed;color:#fff;border-radius:9px;text-decoration:none;font-weight:700;font-size:13px">💬 MAX</a>' : '') +
        '</div></div>';
    }

    if(err) err.style.display = 'none';
    box.innerHTML = linksHtml +
      '<div style="font-size:14px;font-weight:700;margin-bottom:4px;color:#93c5fd">' +
      (rj.sent ? '✅ Код отправлен в мессенджер!' : 'Подтверждение номера водителя') +
      '</div>' +
      '<div style="font-size:12px;color:#94a3b8;margin-bottom:10px">Введите 4 цифры из сообщения бота:</div>' +
      '<input id="otpDrvCode" type="tel" inputmode="numeric" maxlength="4" placeholder="••••" style="box-sizing:border-box;width:100%;max-width:190px;margin:0 auto 10px;display:block;padding:11px;font-size:24px;font-weight:800;text-align:center;letter-spacing:8px;border:2px solid #3b82f6;border-radius:12px;background:#1e293b;color:#fff">' +
      '<button type="button" id="otpDrvBtn" class="gr" style="box-sizing:border-box;width:100%;margin:0;padding:12px;font-size:15px">Подтвердить и войти</button>';

    var cInp = document.getElementById('otpDrvCode');
    if(cInp) cInp.focus();

    document.getElementById('otpDrvBtn').onclick = async function(){
      var cVal = (document.getElementById('otpDrvCode').value || '').trim();
      var vr = await fetch('/auth_verify?ph=' + ph + '&code=' + encodeURIComponent(cVal) + '&t=' + Date.now(), {cache:'no-store'});
      var vj = await vr.json();
      if(vj && vj.ok && vj.token){
        localStorage.setItem('ns_drv_tok_' + ph, vj.token);
        box.remove();
        if(origDoLogin) origDoLogin(false);
      } else {
        if(err){ err.textContent = '❌ ' + ((vj && vj.err) || 'Неверный код'); err.style.display = 'block'; }
      }
    };
  };
})();