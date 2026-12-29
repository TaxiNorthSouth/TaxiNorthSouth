from telebot import types

BASE_TEST = 'https://' + 'taxi.magasin.su/?v=273'

def init_geo(bot, main_kb):
    try:
        main_kb.add(types.KeyboardButton('🗺 Заказать на карте', web_app=types.WebAppInfo(url=BASE_TEST)))
    except Exception:
        pass

    @bot.message_handler(func=lambda m: getattr(m, 'text', '') in ('🗺 Заказать на карте', '🌐 Открыть карту'))
    def _open_map(m):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton('🗺 Открыть карту заказа', web_app=types.WebAppInfo(url=BASE_TEST)))
        bot.send_message(m.chat.id, 'Нажмите кнопку ниже, чтобы открыть карту:', reply_markup=kb)


def has_loc(uid, plat='tg'):
    return bool(globals().get('driver_locs', {}).get(f'{plat}_{uid}') or globals().get('driver_locs', {}).get(uid))
