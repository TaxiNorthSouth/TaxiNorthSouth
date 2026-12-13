import py_compile

bp_p = '/opt/taxi/bot.py'
bp = open(bp_p, encoding='utf-8').read()
if '/app' not in bp:
    tg_cmd = '''
@bot.message_handler(commands=['app'])
def cmd_drv_app(m):
    c = dbc()
    try:
        r = c.execute("SELECT code FROM drivers WHERE uid=? AND approved=1", (m.from_user.id,)).fetchone()
        if not r: return bot.reply_to(m, "Вы не найдены среди активных водителей.")
        otp = issue_drv_otp(r[0])
        bot.reply_to(m, f"🚕 Код входа: <b>{otp}</b> (постоянный: <b>{r[0]}</b>)\\nhttps://magasin.su{otp}", parse_mode="HTML")
    finally:
        c.close()
'''
    bp = bp.replace('bot.infinity_polling', tg_cmd + '\nbot.infinity_polling', 1)
    open(bp_p, 'w', encoding='utf-8').write(bp)
py_compile.compile(bp_p, doraise=True)

mb_p = '/opt/taxi/max_bridge.py'
mb = open(mb_p, encoding='utf-8').read()
if '/app' not in mb:
    mx_cmd = '''        if txt == "/app":
            c = dbc()
            try:
                r = c.execute("SELECT code FROM drivers WHERE uid=? AND approved=1", (uid,)).fetchone()
                if not r: return await msg.send("Вы не найдены среди активных водителей.")
                from bot import issue_drv_otp
                otp = issue_drv_otp(r[0])
                return await msg.send(f"🚕 Код входа: {otp} (постоянный: {r[0]})\\nhttps://magasin.su{otp}")
            finally:
                c.close()
'''
    mb = mb.replace('        if txt == "/id":', mx_cmd + '        if txt == "/id":', 1)
    open(mb_p, 'w', encoding='utf-8').write(mb)
py_compile.compile(mb_p, doraise=True)
print('Шаг 2А (/app в ботах) готов!')
