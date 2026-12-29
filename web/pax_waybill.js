(function(){
  if(document.getElementById('paxWbModal')) return;
  var m = document.createElement('div');
  m.id = 'paxWbModal';
  m.style.cssText = 'display:none;position:fixed;inset:0;background:rgba(2,6,23,.88);z-index:99999;padding:12px;overflow-y:auto;';
  m.innerHTML = '<div style="max-width:500px;margin:14px auto;background:#fff;color:#0f172a;border-radius:12px;padding:14px;font-size:13px;line-height:1.45;">' +
    '<h3 id="pWbTitle" style="margin:0 0 4px;text-align:center;border-bottom:2px solid #0f172a;padding-bottom:6px">ЗАКАЗ-НАРЯД</h3>' +
    '<div style="text-align:center;font-size:11px;color:#475569">Договор фрахтования ТС по заказу (ст. 27 259-ФЗ, ПП РФ № 1586)</div>' +
    '<table id="pWbTbl" style="width:100%;border-collapse:collapse;margin-top:8px"></table>' +
    '<button type="button" id="pWbCls" style="margin-top:10px;width:100%;padding:11px;background:#0f172a;color:#fff;border:none;border-radius:8px;font-weight:700;cursor:pointer">Закрыть</button>' +
    '</div>';
  document.body.appendChild(m);
  document.getElementById('pWbCls').onclick = function(){ m.style.display = 'none'; };
  m.onclick = function(e){ if(e.target === m) m.style.display = 'none'; };
  function normPh(v){ var d = String(v||'').replace(/\D+/g,''); return d.length >= 10 ? d.slice(-10) : d; }
  window.openPaxWaybill = async function(){
    var phRaw = localStorage.getItem('ns_ph') || '';
    var ph10 = normPh(phRaw);
    var o = null, drvObj = null;
    try{
      var r = await fetch('/api_feed?t=' + Date.now(), {cache:'no-store'});
      if(r.ok){
        var f = await r.json();
        var all = [].concat(f.active || [], f.open || []);
        if(ph10) o = all.find(function(x){ return x && normPh(x.ph || x.phone) === ph10; }) || null;
        if(!o && all.length === 1) o = all[0];
      }
      if(o && o.did){
        var rr = await fetch('/roster?t=' + Date.now(), {cache:'no-store'});
        if(rr.ok){
          var rj = await rr.json();
          drvObj = (rj.drivers || []).find(function(d){ return String(d.code) === String(o.did); }) || null;
        }
      }
    }catch(e){}
    var oid = o ? (o.oid || o.id || 'Б/Н') : 'ОЖИДАНИЕ ЗАЯВКИ';
    var fr = o ? (o.fr || 'г. Полевской') : ((document.getElementById('in0')||{}).value || 'г. Полевской');
    var to = o ? (o.to || 'По маршруту') : ((document.getElementById('in1')||{}).value || 'По маршруту');
    var pr = o ? ((o.p || '—') + ' ₽') : 'По согласованию';
    var drvName = drvObj ? ((drvObj.name || 'Перевозчик') + (drvObj.phone ? ' (' + drvObj.phone + ')' : '')) : (o && o.did ? 'Назначен (' + o.did + ')' : 'Назначается при подтверждении');
    var drvCar = (drvObj && drvObj.car) ? drvObj.car : (o && o.car ? o.car : 'Автомобиль фрахтовщика');
    var rows = [
      ['Дата и время', new Date().toLocaleString('ru-RU')],
      ['Инф. система', 'Сервис «Север-Юг» (Родионов Р.В., ИНН 662600756950)'],
      ['Фрахтовщик', drvName],
      ['Автомобиль', drvCar],
      ['Фрахтователь', phRaw || 'Заказчик'],
      ['Пункт подачи', fr],
      ['Пункт назначения', to],
      ['Стоимость фрахта', pr],
      ['Основание', 'Договор фрахтования (ст. 27 259-ФЗ, ПП РФ № 1586)']
    ];
    document.getElementById('pWbTitle').textContent = 'ЭЛЕКТРОННЫЙ ЗАКАЗ-НАРЯД № ' + oid;
    document.getElementById('pWbTbl').innerHTML = rows.map(function(r){
      return '<tr><td style="border:1px solid #cbd5e1;padding:6px;font-weight:700;width:38%;background:#f8fafc">' + r[0] + '</td><td style="border:1px solid #cbd5e1;padding:6px">' + r[1] + '</td></tr>';
    }).join('');
    m.style.display = 'block';
  };
  setInterval(function(){
    var bar = document.getElementById('syLegalBar');
    if(bar && !document.getElementById('paxWbLink')){
      var sp = document.createElement('div');
      sp.id = 'paxWbLink';
      sp.style.marginTop = '4px';
      sp.innerHTML = '<a href="javascript:void(0)" onclick="openPaxWaybill()" style="color:#2563eb;font-weight:600;text-decoration:underline">📄 Открыть мой Заказ-наряд (259-ФЗ)</a>';
      bar.appendChild(sp);
    }
  }, 600);
})();