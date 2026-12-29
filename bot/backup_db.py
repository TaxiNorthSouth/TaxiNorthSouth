import os, sqlite3, shutil, datetime, telebot

bot_code = open("/opt/taxi/bot.py", encoding="utf-8").read()
import re
tok = re.search(r'BOT_TOKEN\s*=\s*["\']([^"\']+)["\']', bot_code).group(1)
ch = re.search(r'SYNC_CH\s*=\s*(-?\d+)', bot_code).group(1)

bak = f"/tmp/taxi_bak_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.db"
src = sqlite3.connect("/opt/taxi/web/taxi.db")
dst = sqlite3.connect(bak)
src.backup(dst)
dst.close(); src.close()

b = telebot.TeleBot(tok)
with open(bak, "rb") as f:
    b.send_document(int(ch), f, caption=f"💾 Автобэкап базы VPS ({datetime.datetime.now().strftime('%d.%m.%Y %H:%M')})")
os.remove(bak)
print("✅ Бэкап базы успешно отправлен в Telegram!")
