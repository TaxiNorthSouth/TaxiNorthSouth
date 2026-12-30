(function(){
  function patchUi(){
    var allBtns = Array.from(document.querySelectorAll('button'));
    var statusText = document.body ? document.body.innerText : '';
    var hasActive = /Ищем свободную машину|Водитель едет|Водитель на месте|Вы в пути|Ожидание/.test(statusText);
    allBtns.forEach(function(b){
      var t = (b.textContent || '').trim();
      if(t.indexOf('Заказать такси') !== -1 || t.indexOf('Заказать авто') !== -1){
        if(b.innerHTML.indexOf('🚘') === -1 || b.innerHTML.indexOf('repeating-conic-gradient') !== -1){
          b.innerHTML = '🚘 Заказать авто';
        }
        b.style.display = hasActive ? 'none' : '';
      }
      if(/^(Эконом|Комфорт|Доставка)\s*·\s*\d+\s*₽$/.test(t)){
        b.style.display = 'none';
      }
    });
    var bar = document.getElementById('syLegalBar');
    if(!bar){
      var sh = document.getElementById('sh');
      if(sh){
        var d = document.createElement('div');
        d.id = 'syLegalBar';
        d.style.cssText = 'text-align:center;font-size:11px;color:#64748b;margin-top:8px;line-height:1.35';
        d.innerHTML = '<div id="syAgreeTxt">Нажимая «Заказать авто», вы принимаете условия <a href="/legal.html" target="_blank" style="color:#2563eb;text-decoration:underline">Договора фрахтования (259-ФЗ)</a> и <a href="/legal.html" target="_blank" style="color:#2563eb;text-decoration:underline">Политики ПДн (152-ФЗ)</a></div>';
        sh.appendChild(d);
        bar = d;
      }
    }
    var agr = document.getElementById('syAgreeTxt');
    if(agr) agr.style.display = hasActive ? 'none' : '';
  }
  setInterval(patchUi, 350);
})();