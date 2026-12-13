p = '/opt/taxi/web/test/driver.html'
s = open(p, encoding='utf-8').read()
s = s.replace('<div class="muted">Телефон, код из бота (/app) или SMS</div>', '<div class="muted">Вход по номеру телефона из базы</div>')
s = s.replace('<input id="pinInp" type="text" placeholder="Код водителя или код из бота / SMS">\n', '')
s = s.replace('<button class="gr" onclick="reqSms()">📩 Получить код по SMS</button>', '')
s = s.replace('pin=document.getElementById("pinInp").value.trim()', 'pin=""')
s = s.replace('var r2=await fetch(RAW+"drv_roster.json?t="+Date.now(),{cache:"no-store"});', 'var ru=RAW+"drv_roster.json?t="+Date.now(),r2=await fetch(ru,{cache:"no-store",signal:AbortSignal.timeout(2500)}).catch(function(){return{ok:false};});if(!r2.ok)r2=await fetch(PX+encodeURIComponent(ru),{signal:AbortSignal.timeout(3500)});')
open(p, 'w', encoding='utf-8').write(s)
print('Оставлен чистый вход только по телефону!')
