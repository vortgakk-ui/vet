import telebot
from telebot import types
import random
import time
import json
import os
from threading import Timer, Lock
from datetime import datetime, timedelta
import string
import hashlib
import hmac
from collections import defaultdict

# Токен бота
TOKEN = '8019174987:AAFd_qG434htnd94mnCOZfd2ejD0hgTGUJk'
bot = telebot.TeleBot(TOKEN)

# Владелец и канал
OWNER_USERNAME = '@kyniks'
CHANNEL_USERNAME = '@werdoxz_wiinere'

# Файлы для хранения данных
DATA_FILE = 'bot_data.json'
USERNAME_CACHE_FILE = 'username_cache.json'
PROMO_FILE = 'promocodes.json'
MARKET_FILE = 'market_data.json'
BUSINESS_FILE = 'business_data.json'
CLAN_FILE = 'clan_data.json'
ACHIEVEMENTS_FILE = 'achievements.json'
DUEL_FILE = 'duel_data.json'
LOGS_FILE = 'logs_data.json'
QUESTS_FILE = 'quests_data.json'
EVENT_FILE = 'event_data.json'

# Максимальная ставка
MAX_BET = 100000000  # 100 млн (100кк)
GAME_TIMEOUT = 300
ADMIN_PASSWORD = '18472843'

# Банковские параметры
BANK_INTEREST_RATE = 0.001
BANK_INTEREST_INTERVAL = 24 * 60 * 60

users = {}
username_cache = {}
game_timers = {}
crash_update_timers = {}
crash_locks = {}  # Блокировки для краша
admin_users = set()
promocodes = {}
used_promocodes = {}
logs = {}

# ====================== СИСТЕМА ЕЖЕДНЕВНЫХ ЗАДАНИЙ ======================
DAILY_QUESTS = {
    'play_3_games': {
        'name': '🎮 Игрок',
        'desc': 'Сыграть 3 любые игры',
        'reward': 5000,
        'target': 3,
        'icon': '🎲',
        'type': 'play'
    },
    'win_2_games': {
        'name': '🏆 Победитель',
        'desc': 'Выиграть 2 игры',
        'reward': 8000,
        'target': 2,
        'icon': '🏅',
        'type': 'win'
    },
    'earn_15000': {
        'name': '💰 Добытчик',
        'desc': 'Заработать 15,000 кредиксов',
        'reward': 12000,
        'target': 15000,
        'icon': '💵',
        'type': 'earn'
    },
    'play_crash_2': {
        'name': '🚀 Космонавт',
        'desc': 'Сыграть в Краш 2 раза',
        'reward': 6000,
        'target': 2,
        'icon': '🚀',
        'type': 'crash'
    },
    'play_mines_2': {
        'name': '💣 Сапёр',
        'desc': 'Сыграть в Мины 2 раза',
        'reward': 6000,
        'target': 2,
        'icon': '💣',
        'type': 'mines'
    },
    'play_slots_3': {
        'name': '🎰 Однорукий',
        'desc': 'Сыграть в Слоты 3 раза',
        'reward': 7000,
        'target': 3,
        'icon': '🎰',
        'type': 'slots'
    },
    'play_blackjack_2': {
        'name': '🃏 Картёжник',
        'desc': 'Сыграть в Очко 2 раза',
        'reward': 6500,
        'target': 2,
        'icon': '🃏',
        'type': 'blackjack'
    },
    'play_roulette_3': {
        'name': '🎰 Рулеточник',
        'desc': 'Сыграть в Рулетку 3 раза',
        'reward': 7500,
        'target': 3,
        'icon': '🎯',
        'type': 'roulette'
    },
    'play_tower_2': {
        'name': '🏰 Скалолаз',
        'desc': 'Сыграть в Башню 2 раза',
        'reward': 5500,
        'target': 2,
        'icon': '🏰',
        'type': 'tower'
    },
    'play_dice_2': {
        'name': '🎲 Кости',
        'desc': 'Сыграть в Кости 2 раза',
        'reward': 5000,
        'target': 2,
        'icon': '🎲',
        'type': 'dice'
    }
}

# ====================== СИСТЕМА ИВЕНТОВ ======================
# Ивент в честь релиза
RELEASE_EVENT = {
    'active': True,
    'name': '🎉 РЕЛИЗ БОТА!',
    'start_time': time.time(),
    'end_time': time.time() + 7 * 24 * 60 * 60,  # 7 дней
    'multiplier': 1.5,  # x1.5 ко всем выигрышам
    'bonus_quest_reward': 2,  # x2 награда за задания
    'special_shop': {
        'event_beaver': {
            'name': '🎉 Релизный бобёр',
            'price': 50000,
            'total': 50,
            'sold': 0,
            'rarity': 'Ивентовый',
            'description': 'Особый бобёр в честь релиза!',
            'bonus': '+50% к доходу от ивентов'
        }
    }
}

event_data = {
    'active': True,
    'participants': {},  # {user_id: {'points': 0, 'games_played': 0}}
    'leaderboard': [],
    'last_update': time.time()
}

# ====================== СИСТЕМЫ ======================
# Достижения
achievements = {
    'first_game': {'name': '🎮 Первый шаг', 'desc': 'Сыграть первую игру', 'reward': 1000},
    'millionaire': {'name': '💰 Миллионер', 'desc': 'Накопить 1,000,000 кредиксов', 'reward': 50000},
    'beaver_collector': {'name': '🦫 Коллекционер', 'desc': 'Собрать всех видов бобров', 'reward': 100000},
    'high_roller': {'name': '🎲 Хайроллер', 'desc': 'Сделать ставку 100,000', 'reward': 25000},
    'lucky_winner': {'name': '🍀 Счастливчик', 'desc': 'Выиграть 10 игр подряд', 'reward': 50000},
    'clan_leader': {'name': '👑 Лидер клана', 'desc': 'Создать клан 5 уровня', 'reward': 200000},
    'business_tycoon': {'name': '💼 Магнат', 'desc': 'Купить все виды бизнесов', 'reward': 150000},
    'duel_master': {'name': '⚔️ Мастер дуэлей', 'desc': 'Выиграть 50 дуэлей', 'reward': 75000},
    'daily_streak': {'name': '📅 Марафонец', 'desc': 'Получить ежедневный бонус 30 дней подряд', 'reward': 200000},
    'jackpot_winner': {'name': '🎰 Джекпот', 'desc': 'Сорвать джекпот', 'reward': 250000},
    'referral_master': {'name': '🤝 Реферал', 'desc': 'Пригласить 10 друзей', 'reward': 100000},
    'game_master': {'name': '🎯 Мастер игр', 'desc': 'Сыграть во все игры', 'reward': 100000},
    'event_participant': {'name': '🎉 Участник ивента', 'desc': 'Принять участие в ивенте', 'reward': 15000},
    'quest_master': {'name': '📋 Квестер', 'desc': 'Выполнить 50 заданий', 'reward': 75000}
}

# Достижения пользователей
user_achievements = {}

# Ежедневный бонус
daily_bonus = {}

# Джекпот
jackpot = {
    'total': 0,
    'last_winner': None,
    'last_win_time': None,
    'history': []
}

# Дуэли
duels = {}

# Кланы
clans = {}

CLAN_LEVELS = {
    1: {'exp_needed': 1000, 'max_members': 5, 'bonus': 1.05},
    2: {'exp_needed': 5000, 'max_members': 10, 'bonus': 1.10},
    3: {'exp_needed': 15000, 'max_members': 15, 'bonus': 1.15},
    4: {'exp_needed': 30000, 'max_members': 20, 'bonus': 1.20},
    5: {'exp_needed': 50000, 'max_members': 25, 'bonus': 1.30}
}

# Бизнесы
businesses = {}

BUSINESSES_DATA = {
    'lime': {
        'name': '🍋 Ларёк с лимонадом',
        'price': 5000,
        'income': 500,
        'cooldown': 3600,
        'max_level': 10,
        'upgrade_price': 3000,
        'image': '🏪'
    },
    'kiosk': {
        'name': '📰 Газетный киоск',
        'price': 15000,
        'income': 2000,
        'cooldown': 7200,
        'max_level': 10,
        'upgrade_price': 8000,
        'image': '🏬'
    },
    'cafe': {
        'name': '☕ Кафе',
        'price': 50000,
        'income': 8000,
        'cooldown': 14400,
        'max_level': 10,
        'upgrade_price': 25000,
        'image': '🏨'
    },
    'shop': {
        'name': '🛒 Магазин',
        'price': 150000,
        'income': 30000,
        'cooldown': 28800,
        'max_level': 10,
        'upgrade_price': 75000,
        'image': '🏪'
    },
    'restaurant': {
        'name': '🍽️ Ресторан',
        'price': 500000,
        'income': 120000,
        'cooldown': 43200,
        'max_level': 10,
        'upgrade_price': 250000,
        'image': '🍷'
    },
    'hotel': {
        'name': '🏨 Отель',
        'price': 1000000,
        'income': 300000,
        'cooldown': 86400,
        'max_level': 10,
        'upgrade_price': 500000,
        'image': '🏰'
    }
}

# Маркет бобров
BEAVERS_DATA = {
    'las': {
        'name': 'bober las',
        'price': 125000,
        'total': 100,
        'sold': 0,
        'rarity': 'Обычный',
        'description': 'Простой, но стильный бобёр.',
        'bonus': '+5% к доходу от рефералов'
    },
    'tuntun': {
        'name': 'bober tuntun',
        'price': 300000,
        'total': 75,
        'sold': 0,
        'rarity': 'Редкий',
        'description': 'Музыкальный бобёр.',
        'bonus': '+10% к выигрышу в слотах'
    },
    'lotlot': {
        'name': 'boberlotlot',
        'price': 500000,
        'total': 50,
        'sold': 0,
        'rarity': 'Эпический',
        'description': 'Бобёр-путешественник.',
        'bonus': '+15% к шансу в русской рулетке'
    },
    'kredi': {
        'name': 'bober kredi',
        'price': 750000,
        'total': 35,
        'sold': 0,
        'rarity': 'Легендарный',
        'description': 'Банкир среди бобров.',
        'bonus': '+20% к банковским процентам'
    },
    'vanddos': {
        'name': 'bober vanddos',
        'price': 1000000,
        'total': 15,
        'sold': 0,
        'rarity': 'Мифический',
        'description': 'Древний бобёр-маг.',
        'bonus': '+25% к максимальной ставке и +30% к множителю краша'
    }
}

# Ивентовый бобёр
if RELEASE_EVENT['active']:
    BEAVERS_DATA['event_beaver'] = RELEASE_EVENT['special_shop']['event_beaver']

# Коэффициенты для игр
TOWER_MULTIPLIERS = {
    1: 1.3,
    2: 2.1,
    3: 3.7,
    4: 4.55,
    5: 5.4
}

BLACKJACK_MULTIPLIER = 1.87
SLOTS_SYMBOLS = ['🍒', '🍋', '🍊', '🍇', '7️⃣', 'BAR']
SLOTS_PAYOUTS = {
    ('BAR', 'BAR', 'BAR'): 10,
    ('7️⃣', '7️⃣', '7️⃣'): 7,
    ('🍇', '🍇', '🍇'): 5,
    ('🍊', '🍊', '🍊'): 3,
    ('🍋', '🍋', '🍋'): 2,
    ('🍒', '🍒', '🍒'): 1.5
}

# Данные для рулетки
ROULETTE_NUMBERS = list(range(0, 37))
RED_NUMBERS = [1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36]
BLACK_NUMBERS = [2, 4, 6, 8, 10, 11, 13, 15, 17, 20, 22, 24, 26, 28, 29, 31, 33, 35]

ROULETTE_MULTIPLIERS = {
    'straight': 36,
    'red': 2,
    'black': 2,
    'color': 2,
    'even': 2,
    'odd': 2,
    '1-18': 2,
    '19-36': 2,
    'dozen': 3
}

# Мины
MINES_FIELD_SIZE = 5
MINES_MULTIPLIERS = {
    1: {1: 1.05, 2: 1.10, 3: 1.15, 4: 1.20, 5: 1.25, 6: 1.30, 7: 1.35, 8: 1.40, 9: 1.45, 10: 1.50,
        11: 1.55, 12: 1.60, 13: 1.65, 14: 1.70, 15: 1.75, 16: 1.80, 17: 1.85, 18: 1.90, 19: 1.95, 20: 2.00,
        21: 2.05, 22: 2.10, 23: 2.15, 24: 2.20},
    2: {1: 1.10, 2: 1.20, 3: 1.30, 4: 1.40, 5: 1.50, 6: 1.60, 7: 1.70, 8: 1.80, 9: 1.90, 10: 2.00,
        11: 2.10, 12: 2.20, 13: 2.30, 14: 2.40, 15: 2.50, 16: 2.60, 17: 2.70, 18: 2.80, 19: 2.90, 20: 3.00,
        21: 3.10, 22: 3.20, 23: 3.30},
    3: {1: 1.15, 2: 1.30, 3: 1.45, 4: 1.60, 5: 1.75, 6: 1.90, 7: 2.05, 8: 2.20, 9: 2.35, 10: 2.50,
        11: 2.65, 12: 2.80, 13: 2.95, 14: 3.10, 15: 3.25, 16: 3.40, 17: 3.55, 18: 3.70, 19: 3.85, 20: 4.00,
        21: 4.15, 22: 4.30},
    4: {1: 1.20, 2: 1.40, 3: 1.60, 4: 1.80, 5: 2.00, 6: 2.20, 7: 2.40, 8: 2.60, 9: 2.80, 10: 3.00,
        11: 3.20, 12: 3.40, 13: 3.60, 14: 3.80, 15: 4.00, 16: 4.20, 17: 4.40, 18: 4.60, 19: 4.80, 20: 5.00,
        21: 5.20},
    5: {1: 1.25, 2: 1.50, 3: 1.75, 4: 2.00, 5: 2.25, 6: 2.50, 7: 2.75, 8: 3.00, 9: 3.25, 10: 3.50,
        11: 3.75, 12: 4.00, 13: 4.25, 14: 4.50, 15: 4.75, 16: 5.00, 17: 5.25, 18: 5.50, 19: 5.75, 20: 6.00}
}

# ====================== ДАННЫЕ ЗАДАНИЙ ======================
user_quests = {}

# ====================== ФУНКЦИИ ЗАГРУЗКИ/СОХРАНЕНИЯ ======================
def safe_json_load(file_path, default_value=None):
    """Безопасная загрузка JSON из файла"""
    if default_value is None:
        default_value = {} if not file_path.endswith('.json') else {}
    
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
                else:
                    os.rename(file_path, file_path + '.bak')
                    return default_value
        except (json.JSONDecodeError, FileNotFoundError) as e:
            print(f"Ошибка загрузки {file_path}: {e}")
            if os.path.exists(file_path):
                os.rename(file_path, file_path + '.error.bak')
            return default_value
    return default_value

def load_data():
    global users, username_cache, promocodes, used_promocodes, clans, businesses
    global user_achievements, daily_bonus, jackpot, duels, logs, user_quests, event_data
    
    # Загрузка пользователей
    users_data = safe_json_load(DATA_FILE, {})
    if users_data:
        users = {str(k): v for k, v in users_data.items()}
        for uid in users:
            if 'banned' not in users[uid]:
                users[uid]['banned'] = False
            if 'bank' not in users[uid]:
                users[uid]['bank'] = {'balance': 0, 'last_interest': time.time(), 'history': []}
            if 'beavers' not in users[uid]:
                users[uid]['beavers'] = {}
            if 'used_promos' not in users[uid]:
                users[uid]['used_promos'] = []
            if 'clan' not in users[uid]:
                users[uid]['clan'] = None
            if 'total_wins' not in users[uid]:
                users[uid]['total_wins'] = 0
            if 'total_losses' not in users[uid]:
                users[uid]['total_losses'] = 0
            if 'total_bets' not in users[uid]:
                users[uid]['total_bets'] = 0
            if 'games_played' not in users[uid]:
                users[uid]['games_played'] = 0
            if 'win_streak' not in users[uid]:
                users[uid]['win_streak'] = 0
            if 'max_win_streak' not in users[uid]:
                users[uid]['max_win_streak'] = 0
            if 'total_lost' not in users[uid]:
                users[uid]['total_lost'] = 0
            if 'quests_completed' not in users[uid]:
                users[uid]['quests_completed'] = 0
            if 'event_points' not in users[uid]:
                users[uid]['event_points'] = 0
    
    # Загрузка кэша юзернеймов
    username_cache = safe_json_load(USERNAME_CACHE_FILE, {})
    
    # Загрузка промокодов
    promocodes = safe_json_load(PROMO_FILE, {})
    
    # Загрузка данных маркета
    market_data = safe_json_load(MARKET_FILE, {})
    if market_data and 'beavers_sold' in market_data:
        for beaver_id, data in market_data['beavers_sold'].items():
            if beaver_id in BEAVERS_DATA:
                BEAVERS_DATA[beaver_id]['sold'] = data
    
    # Загрузка кланов
    clans = safe_json_load(CLAN_FILE, {})
    
    # Загрузка бизнесов
    businesses = safe_json_load(BUSINESS_FILE, {})
    
    # Загрузка достижений
    user_achievements = safe_json_load(ACHIEVEMENTS_FILE, {})
    
    # Загрузка ежедневного бонуса
    daily_bonus = safe_json_load('daily_bonus.json', {})
    
    # Загрузка джекпота
    jackpot_data = safe_json_load('jackpot.json', {'total': 0, 'last_winner': None, 'last_win_time': None, 'history': []})
    if jackpot_data:
        jackpot.update(jackpot_data)
    
    # Загрузка дуэлей
    duels = safe_json_load(DUEL_FILE, {})
    
    # Загрузка логов
    logs = safe_json_load(LOGS_FILE, {})
    
    # Загрузка заданий
    user_quests = safe_json_load(QUESTS_FILE, {})
    
    # Загрузка данных ивента
    event_data = safe_json_load(EVENT_FILE, {
        'active': RELEASE_EVENT['active'],
        'participants': {},
        'leaderboard': [],
        'last_update': time.time()
    })

def save_data():
    # Сохраняем пользователей
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)
    
    # Сохраняем кэш юзернеймов
    with open(USERNAME_CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(username_cache, f, ensure_ascii=False, indent=2)
    
    # Сохраняем промокоды
    with open(PROMO_FILE, 'w', encoding='utf-8') as f:
        json.dump(promocodes, f, ensure_ascii=False, indent=2)
    
    # Сохраняем кланы
    with open(CLAN_FILE, 'w', encoding='utf-8') as f:
        json.dump(clans, f, ensure_ascii=False, indent=2)
    
    # Сохраняем бизнесы
    with open(BUSINESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(businesses, f, ensure_ascii=False, indent=2)
    
    # Сохраняем достижения
    with open(ACHIEVEMENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(user_achievements, f, ensure_ascii=False, indent=2)
    
    # Сохраняем ежедневный бонус
    with open('daily_bonus.json', 'w', encoding='utf-8') as f:
        json.dump(daily_bonus, f, ensure_ascii=False, indent=2)
    
    # Сохраняем джекпот
    with open('jackpot.json', 'w', encoding='utf-8') as f:
        json.dump(jackpot, f, ensure_ascii=False, indent=2)
    
    # Сохраняем дуэли
    with open(DUEL_FILE, 'w', encoding='utf-8') as f:
        json.dump(duels, f, ensure_ascii=False, indent=2)
    
    # Сохраняем логи
    with open(LOGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)
    
    # Сохраняем данные маркета
    market_data = {
        'beavers_sold': {bid: BEAVERS_DATA[bid]['sold'] for bid in BEAVERS_DATA}
    }
    with open(MARKET_FILE, 'w', encoding='utf-8') as f:
        json.dump(market_data, f, ensure_ascii=False, indent=2)
    
    # Сохраняем задания
    with open(QUESTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(user_quests, f, ensure_ascii=False, indent=2)
    
    # Сохраняем ивент
    with open(EVENT_FILE, 'w', encoding='utf-8') as f:
        json.dump(event_data, f, ensure_ascii=False, indent=2)

def get_user(user_id):
    user_id = str(user_id)
    if user_id not in users:
        users[user_id] = {
            'balance': 1000,
            'game': None,
            'referrals': 0,
            'referrer': None,
            'banned': False,
            'bank': {'balance': 0, 'last_interest': time.time(), 'history': []},
            'beavers': {},
            'used_promos': [],
            'clan': None,
            'total_wins': 0,
            'total_losses': 0,
            'total_bets': 0,
            'games_played': 0,
            'win_streak': 0,
            'max_win_streak': 0,
            'total_lost': 0,
            'quests_completed': 0,
            'event_points': 0
        }
        save_data()
    return users[user_id]

def is_banned(user_id):
    user = get_user(user_id)
    return user.get('banned', False)

def is_admin(user_id):
    return str(user_id) in admin_users

def update_username_cache(user_id, username):
    if username:
        username_cache[username.lower()] = str(user_id)
        save_data()

def set_game_timer(user_id):
    user_id = str(user_id)
    if user_id in game_timers:
        game_timers[user_id].cancel()
    timer = Timer(GAME_TIMEOUT, game_timeout, [user_id])
    timer.daemon = True
    game_timers[user_id] = timer
    timer.start()

def game_timeout(user_id):
    try:
        user_id = str(user_id)
        if user_id in crash_update_timers:
            crash_update_timers[user_id].cancel()
            del crash_update_timers[user_id]
        if user_id in users and users[user_id]['game'] is not None:
            game = users[user_id]['game']
            chat_id = game.get('chat_id', int(user_id))
            if 'bet' in game:
                users[user_id]['balance'] += game['bet']
            users[user_id]['game'] = None
            save_data()
            bot.send_message(chat_id, 
                           "⏰ Время игры истекло. Ставка возвращена.",
                           reply_markup=main_menu_keyboard())
    except Exception as e:
        print(f"Ошибка при таймауте игры: {e}")

def clear_game(user_id):
    user_id = str(user_id)
    if user_id in game_timers:
        game_timers[user_id].cancel()
        del game_timers[user_id]
    if user_id in crash_update_timers:
        crash_update_timers[user_id].cancel()
        del crash_update_timers[user_id]
    if user_id in users:
        users[user_id]['game'] = None
    save_data()

def main_menu_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton('🏰 Башня'),
        types.KeyboardButton('💣 Мины'),
        types.KeyboardButton('🎰 Джекпот'),
        types.KeyboardButton('⚫️⚪️ Фишки'),
        types.KeyboardButton('🎲 X2/X3/X5'),
        types.KeyboardButton('🔫 Русская рулетка'),
        types.KeyboardButton('🃏 Очко (21)'),
        types.KeyboardButton('🚀 Краш'),
        types.KeyboardButton('🎰 Слоты'),
        types.KeyboardButton('🎲 Кости'),
        types.KeyboardButton('🎰 РУЛЕТКА'),
        types.KeyboardButton('💰 Баланс'),
        types.KeyboardButton('👥 Рефералы'),
        types.KeyboardButton('🏆 Топ'),
        types.KeyboardButton('🏦 Банк'),
        types.KeyboardButton('🦫 Маркет'),
        types.KeyboardButton('💼 Бизнес'),
        types.KeyboardButton('👥 Клан'),
        types.KeyboardButton('⚔️ Дуэли'),
        types.KeyboardButton('🏆 Достижения'),
        types.KeyboardButton('📱 Профиль'),
        types.KeyboardButton('💎 Бонус'),
        types.KeyboardButton('📋 Задания'),
        types.KeyboardButton('🎉 Ивент')
    )
    return markup

def parse_bet(bet_str):
    """Парсит ставку с поддержкой к и кк"""
    try:
        bet_str = bet_str.lower().strip()
        
        if 'кк' in bet_str:
            bet_str = bet_str.replace('кк', '')
            if bet_str == '':
                bet_str = '1'
            return int(float(bet_str) * 1000000)
        elif 'к' in bet_str:
            bet_str = bet_str.replace('к', '')
            if bet_str == '':
                bet_str = '1'
            return int(float(bet_str) * 1000)
        else:
            return int(bet_str)
    except:
        return None

# ====================== СИСТЕМА ЗАДАНИЙ ======================
def reset_daily_quests(user_id):
    """Сброс ежедневных заданий"""
    user_id = str(user_id)
    user_quests[user_id] = {}
    for quest_id, quest_data in DAILY_QUESTS.items():
        user_quests[user_id][quest_id] = {
            'progress': 0,
            'completed': False,
            'claimed': False
        }
    save_data()

def check_and_reset_quests(user_id):
    """Проверка и сброс заданий если новый день"""
    user_id = str(user_id)
    if user_id not in user_quests:
        reset_daily_quests(user_id)
        return
    
    # Проверяем, не прошло ли 24 часа с последнего обновления
    last_reset = user_quests.get(user_id, {}).get('last_reset', 0)
    if time.time() - last_reset > 86400:  # 24 часа
        reset_daily_quests(user_id)
        user_quests[user_id]['last_reset'] = time.time()
        save_data()

def update_quest_progress(user_id, quest_type, amount=1, game_type=None):
    """Обновление прогресса заданий"""
    user_id = str(user_id)
    check_and_reset_quests(user_id)
    
    if user_id not in user_quests:
        return []
    
    completed_quests = []
    user = get_user(user_id)
    
    for quest_id, quest_data in user_quests[user_id].items():
        if quest_id == 'last_reset':
            continue
            
        if not quest_data['completed']:
            quest_info = DAILY_QUESTS.get(quest_id)
            if not quest_info:
                continue
            
            # Проверяем тип задания
            if quest_info['type'] == quest_type:
                quest_data['progress'] += amount
            elif quest_type == 'play' and quest_info['type'] == game_type:
                quest_data['progress'] += amount
            elif quest_type == 'win' and quest_info['type'] == 'win':
                quest_data['progress'] += amount
            elif quest_type == 'earn' and quest_info['type'] == 'earn':
                quest_data['progress'] += amount * 1000  # Примерно
            
            # Проверяем выполнение
            if quest_data['progress'] >= quest_info['target']:
                quest_data['completed'] = True
                completed_quests.append(quest_id)
    
    save_data()
    return completed_quests

def claim_quest_reward(user_id, quest_id):
    """Получение награды за задание"""
    user_id = str(user_id)
    if user_id not in user_quests:
        return False, "❌ Нет активных заданий"
    
    if quest_id not in user_quests[user_id]:
        return False, "❌ Задание не найдено"
    
    quest = user_quests[user_id][quest_id]
    if not quest['completed']:
        return False, "❌ Задание ещё не выполнено"
    
    if quest.get('claimed', False):
        return False, "❌ Награда уже получена"
    
    quest_info = DAILY_QUESTS.get(quest_id)
    if not quest_info:
        return False, "❌ Задание не найдено"
    
    # Получаем награду
    reward = quest_info['reward']
    
    # Бонус ивента
    if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
        reward *= RELEASE_EVENT['bonus_quest_reward']
    
    user = get_user(user_id)
    user['balance'] += reward
    user['quests_completed'] = user.get('quests_completed', 0) + 1
    
    quest['claimed'] = True
    
    save_data()
    
    # Проверяем достижение
    if user['quests_completed'] >= 50:
        if 'quest_master' not in user_achievements.get(user_id, {}):
            unlock_achievement(user_id, 'quest_master')
    
    return True, f"✅ Награда получена: +{int(reward)} кредиксов!"

def show_quests(chat_id, user_id):
    """Показать список заданий"""
    user_id = str(user_id)
    check_and_reset_quests(user_id)
    
    if user_id not in user_quests:
        reset_daily_quests(user_id)
    
    text = "📋 **Ежедневные задания**\n\n"
    text += "Выполняй задания и получай награды!\n"
    text += "Задания обновляются каждый день в 00:00 МСК\n\n"
    
    if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
        text += "🎉 **ИВЕНТ!** Награды за задания увеличены в 2 раза!\n\n"
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    for quest_id, quest_data in user_quests[user_id].items():
        if quest_id == 'last_reset':
            continue
            
        quest_info = DAILY_QUESTS.get(quest_id)
        if not quest_info:
            continue
        
        progress = quest_data['progress']
        target = quest_info['target']
        reward = quest_info['reward']
        
        # Бонус ивента
        if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
            reward *= RELEASE_EVENT['bonus_quest_reward']
        
        if quest_data['completed']:
            if quest_data.get('claimed', False):
                status = "✅ **ВЫПОЛНЕНО** (награда получена)"
                btn_text = f"{quest_info['icon']} {quest_info['name']} - награда получена"
                btn_data = f"quest_info_{quest_id}"
            else:
                status = "🎁 **ГОТОВО К ПОЛУЧЕНИЮ!**"
                btn_text = f"{quest_info['icon']} {quest_info['name']} - ЗАБРАТЬ {int(reward)}💰"
                btn_data = f"quest_claim_{quest_id}"
                markup.add(types.InlineKeyboardButton(btn_text, callback_data=btn_data))
        else:
            status = f"⏳ В процессе: {progress}/{target}"
        
        text += f"{quest_info['icon']} **{quest_info['name']}**\n"
        text += f"└ {quest_info['desc']}\n"
        text += f"└ {status}\n"
        text += f"└ Награда: {int(reward)}💰\n\n"
    
    completed = sum(1 for q in user_quests[user_id].values() 
                   if isinstance(q, dict) and q.get('claimed', False))
    total = len([q for q in DAILY_QUESTS.keys()])
    
    text += f"📊 Выполнено заданий: {completed}/{total}"
    
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

# ====================== СИСТЕМА ИВЕНТА ======================
def update_event_stats(user_id, game_type, win_amount=0):
    """Обновление статистики ивента"""
    if not RELEASE_EVENT['active'] or time.time() >= RELEASE_EVENT['end_time']:
        return
    
    user_id = str(user_id)
    
    if user_id not in event_data['participants']:
        event_data['participants'][user_id] = {
            'points': 0,
            'games_played': 0,
            'wins': 0,
            'total_won': 0
        }
        # Достижение за участие
        if 'event_participant' not in user_achievements.get(user_id, {}):
            unlock_achievement(user_id, 'event_participant')
    
    event_data['participants'][user_id]['games_played'] += 1
    event_data['participants'][user_id]['points'] += 10  # Базовые очки за игру
    
    if win_amount > 0:
        event_data['participants'][user_id]['wins'] += 1
        event_data['participants'][user_id]['total_won'] += win_amount
        event_data['participants'][user_id]['points'] += win_amount // 1000  # Очки за выигрыш
    
    # Обновляем лидерборд
    update_event_leaderboard()
    save_data()

def update_event_leaderboard():
    """Обновление таблицы лидеров ивента"""
    if not event_data['participants']:
        return
    
    # Сортируем участников по очкам
    sorted_participants = sorted(
        event_data['participants'].items(),
        key=lambda x: x[1]['points'],
        reverse=True
    )[:50]
    
    event_data['leaderboard'] = []
    for user_id, data in sorted_participants:
        try:
            user = bot.get_chat(int(user_id))
            name = user.first_name
            if user.username:
                name = f"@{user.username}"
        except:
            name = f"ID {user_id}"
        
        event_data['leaderboard'].append({
            'user_id': user_id,
            'name': name,
            'points': data['points'],
            'games': data['games_played'],
            'wins': data['wins']
        })
    
    event_data['last_update'] = time.time()
    save_data()

def show_event_menu(chat_id, user_id):
    """Показать меню ивента"""
    if not RELEASE_EVENT['active']:
        bot.send_message(chat_id, "❌ В данный момент нет активных ивентов.")
        return
    
    if time.time() >= RELEASE_EVENT['end_time']:
        RELEASE_EVENT['active'] = False
        bot.send_message(chat_id, "❌ Ивент завершён.")
        return
    
    time_left = RELEASE_EVENT['end_time'] - time.time()
    days = int(time_left // 86400)
    hours = int((time_left % 86400) // 3600)
    
    text = f"🎉 **{RELEASE_EVENT['name']}** 🎉\n\n"
    text += f"⏱ До конца: {days}д {hours}ч\n\n"
    text += "**Бонусы ивента:**\n"
    text += f"• ✨ x{RELEASE_EVENT['multiplier']} ко всем выигрышам\n"
    text += f"• 📋 x{RELEASE_EVENT['bonus_quest_reward']} награда за задания\n"
    text += "• 🦫 Эксклюзивный ивентовый бобёр в маркете\n\n"
    
    if user_id in event_data['participants']:
        stats = event_data['participants'][user_id]
        text += "**Твоя статистика:**\n"
        text += f"• 🎮 Сыграно игр: {stats['games_played']}\n"
        text += f"• 🏆 Побед: {stats['wins']}\n"
        text += f"• 💰 Выиграно: {stats['total_won']} кредиксов\n"
        text += f"• ⭐️ Очков ивента: {stats['points']}\n\n"
    
    text += "**Топ участников:**\n"
    
    if event_data['leaderboard']:
        for i, player in enumerate(event_data['leaderboard'][:10], 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            text += f"{medal} {player['name']} — {player['points']} ⭐️\n"
    else:
        text += "Пока нет участников. Стань первым!\n"
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("📊 Моя статистика", callback_data="event_stats"),
        types.InlineKeyboardButton("🎁 Призы ивента", callback_data="event_prizes")
    )
    
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

def get_event_multiplier():
    """Получить множитель ивента"""
    if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
        return RELEASE_EVENT['multiplier']
    return 1.0

# ====================== ФУНКЦИИ ДОСТИЖЕНИЙ ======================
def check_achievements(user_id):
    user = get_user(user_id)
    if user_id not in user_achievements:
        user_achievements[user_id] = {}
    
    if 'first_game' not in user_achievements[user_id] and user['games_played'] >= 1:
        unlock_achievement(user_id, 'first_game')
    
    if 'millionaire' not in user_achievements[user_id] and user['balance'] >= 1000000:
        unlock_achievement(user_id, 'millionaire')
    
    if 'beaver_collector' not in user_achievements[user_id]:
        beavers = user.get('beavers', {})
        if len(beavers) >= len(BEAVERS_DATA):
            unlock_achievement(user_id, 'beaver_collector')
    
    if 'high_roller' not in user_achievements[user_id] and user['total_bets'] >= 100000:
        unlock_achievement(user_id, 'high_roller')
    
    if 'lucky_winner' not in user_achievements[user_id] and user.get('max_win_streak', 0) >= 10:
        unlock_achievement(user_id, 'lucky_winner')
    
    if 'clan_leader' not in user_achievements[user_id]:
        clan_name = user.get('clan')
        if clan_name and clan_name in clans and clans[clan_name]['owner'] == user_id:
            if clans[clan_name]['level'] >= 5:
                unlock_achievement(user_id, 'clan_leader')
    
    if 'business_tycoon' not in user_achievements[user_id]:
        if user_id in businesses and len(businesses[user_id].get('businesses', [])) >= len(BUSINESSES_DATA):
            unlock_achievement(user_id, 'business_tycoon')
    
    if 'referral_master' not in user_achievements[user_id] and user['referrals'] >= 10:
        unlock_achievement(user_id, 'referral_master')

def unlock_achievement(user_id, achievement_id):
    if achievement_id not in achievements:
        return
    
    if user_id not in user_achievements:
        user_achievements[user_id] = {}
    
    if achievement_id in user_achievements[user_id]:
        return
    
    achievement = achievements[achievement_id]
    user_achievements[user_id][achievement_id] = time.time()
    
    user = get_user(user_id)
    user['balance'] += achievement['reward']
    
    save_data()
    
    try:
        bot.send_message(int(user_id), 
                        f"🏆 **Достижение разблокировано!**\n\n"
                        f"{achievement['name']}\n"
                        f"{achievement['desc']}\n"
                        f"💰 Награда: +{achievement['reward']} кредиксов",
                        parse_mode='Markdown')
    except:
        pass

# ====================== ЕЖЕДНЕВНЫЙ БОНУС ======================
def claim_daily_bonus(user_id):
    user = get_user(user_id)
    now = time.time()
    
    if user_id not in daily_bonus:
        daily_bonus[user_id] = {'last_claim': 0, 'streak': 0}
    
    last = daily_bonus[user_id]['last_claim']
    streak = daily_bonus[user_id]['streak']
    
    if now - last < 86400:
        return False, f"❌ Следующий бонус через {format_time(86400 - (now - last))}"
    
    if now - last < 172800:
        streak += 1
    else:
        streak = 1
    
    bonus = 1000 * streak
    if streak >= 30:
        bonus = 50000
        if 'daily_streak' not in user_achievements.get(user_id, {}):
            unlock_achievement(user_id, 'daily_streak')
    
    # Бонус ивента
    if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
        bonus = int(bonus * RELEASE_EVENT['multiplier'])
    
    user['balance'] += bonus
    daily_bonus[user_id] = {'last_claim': now, 'streak': streak}
    
    save_data()
    
    return True, f"✅ Ежедневный бонус получен!\n🔥 Streak: {streak} дней\n💰 +{bonus} кредиксов"

# ====================== ДЖЕКПОТ ======================
def add_to_jackpot(amount):
    jackpot['total'] += amount
    save_data()

def check_jackpot_win(user_id, bet):
    if random.random() < (bet / 1000000):
        win = jackpot['total']
        jackpot['total'] = 0
        jackpot['last_winner'] = user_id
        jackpot['last_win_time'] = time.time()
        jackpot['history'].append({
            'user_id': user_id,
            'amount': win,
            'time': time.time()
        })
        jackpot['history'] = jackpot['history'][-10:]
        
        if 'jackpot_winner' not in user_achievements.get(user_id, {}):
            unlock_achievement(user_id, 'jackpot_winner')
        
        save_data()
        return win
    return 0

# ====================== ДУЭЛИ ======================
def create_duel(user_id, target_username, bet, game):
    target_id = username_cache.get(target_username.lower())
    if not target_id:
        return False, "❌ Пользователь не найден"
    
    if target_id == user_id:
        return False, "❌ Нельзя вызвать на дуэль самого себя"
    
    user = get_user(user_id)
    if user['balance'] < bet:
        return False, f"❌ Недостаточно средств. Нужно {bet} кредиксов"
    
    target = get_user(target_id)
    if target['balance'] < bet:
        return False, "❌ У противника недостаточно средств"
    
    duel_id = str(int(time.time())) + str(random.randint(1000, 9999))
    duels[duel_id] = {
        'player1': user_id,
        'player2': target_id,
        'bet': bet,
        'game': game,
        'status': 'waiting',
        'created': time.time()
    }
    
    save_data()
    
    try:
        bot.send_message(int(target_id), 
                        f"⚔️ **Дуэль!**\n\n"
                        f"@{username_cache.get(user_id, 'Игрок')} вызывает тебя на дуэль!\n"
                        f"💰 Ставка: {bet} кредиксов\n"
                        f"🎮 Игра: {game}\n\n"
                        f"Принять: /duel_accept {duel_id}\n"
                        f"Отклонить: /duel_decline {duel_id}",
                        parse_mode='Markdown')
    except:
        pass
    
    return True, f"✅ Дуэль создана! Ожидаем ответа от @{target_username}"

def accept_duel(user_id, duel_id):
    if duel_id not in duels:
        return False, "❌ Дуэль не найдена"
    
    duel = duels[duel_id]
    if duel['player2'] != user_id:
        return False, "❌ Это не твоя дуэль"
    
    if duel['status'] != 'waiting':
        return False, "❌ Дуэль уже завершена"
    
    player1 = get_user(duel['player1'])
    player2 = get_user(user_id)
    
    if player1['balance'] < duel['bet'] or player2['balance'] < duel['bet']:
        return False, "❌ У одного из игроков недостаточно средств"
    
    player1['balance'] -= duel['bet']
    player2['balance'] -= duel['bet']
    
    duel['status'] = 'accepted'
    save_data()
    
    return True, f"✅ Дуэль принята! Начинаем игру {duel['game']} со ставкой {duel['bet']}"

def decline_duel(user_id, duel_id):
    if duel_id not in duels:
        return False, "❌ Дуэль не найдена"
    
    duel = duels[duel_id]
    if duel['player2'] != user_id:
        return False, "❌ Это не твоя дуэль"
    
    if duel['status'] != 'waiting':
        return False, "❌ Дуэль уже завершена"
    
    duel['status'] = 'declined'
    save_data()
    
    try:
        bot.send_message(int(duel['player1']), 
                        f"❌ Противник отклонил дуэль.\n"
                        f"💰 Ставка возвращена.")
    except:
        pass
    
    return True, "✅ Дуэль отклонена"

def play_duel(duel_id, winner_id):
    if duel_id not in duels:
        return
    
    duel = duels[duel_id]
    loser_id = duel['player1'] if duel['player2'] == winner_id else duel['player2']
    
    winner = get_user(winner_id)
    loser = get_user(loser_id)
    
    win_amount = duel['bet'] * 2
    winner['balance'] += win_amount
    
    duel['status'] = 'finished'
    duel['winner'] = winner_id
    
    save_data()
    
    try:
        bot.send_message(int(winner_id), 
                        f"⚔️ **Дуэль!**\n\n"
                        f"Поздравляем! Ты победил в дуэли!\n"
                        f"💰 Выигрыш: {win_amount} кредиксов",
                        parse_mode='Markdown')
    except:
        pass
    
    try:
        bot.send_message(int(loser_id), 
                        f"⚔️ **Дуэль!**\n\n"
                        f"К сожалению, ты проиграл дуэль.\n"
                        f"💰 Потеряно: {duel['bet']} кредиксов",
                        parse_mode='Markdown')
    except:
        pass

# ====================== СИСТЕМА КЛАНОВ ======================
def get_clan_bonus(user_id):
    user = get_user(user_id)
    clan_name = user.get('clan')
    if not clan_name or clan_name not in clans:
        return 1.0
    
    clan = clans[clan_name]
    level = clan.get('level', 1)
    return CLAN_LEVELS[level]['bonus']

def add_clan_exp(clan_name, exp):
    if clan_name in clans:
        clan = clans[clan_name]
        clan['exp'] += exp
        
        while clan['level'] < 5 and clan['exp'] >= CLAN_LEVELS[clan['level'] + 1]['exp_needed']:
            clan['level'] += 1

@bot.message_handler(commands=['clan'])
def clan_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        return
    
    args = message.text.split()
    user = get_user(user_id)
    
    if len(args) == 1:
        show_clan_menu(message.chat.id, user_id)
    elif args[1] == 'create' and len(args) >= 3:
        create_clan(message, user_id, ' '.join(args[2:]))
    elif args[1] == 'join' and len(args) == 3:
        join_clan(message, user_id, args[2])
    elif args[1] == 'leave':
        leave_clan(message, user_id)
    elif args[1] == 'info' and len(args) == 3:
        show_clan_info(message.chat.id, args[2])

def show_clan_menu(chat_id, user_id):
    user = get_user(user_id)
    clan_name = user.get('clan')
    
    text = "👥 **Клановая система**\n\n"
    
    if clan_name and clan_name in clans:
        clan = clans[clan_name]
        level_info = CLAN_LEVELS[clan['level']]
        text += f"Твой клан: **{clan_name}**\n"
        text += f"Уровень: {clan['level']} (макс. {level_info['max_members']} чел)\n"
        text += f"Опыт: {clan['exp']}/{level_info['exp_needed']}\n"
        text += f"Казна: {clan.get('balance', 0)}💰\n"
        text += f"Бонус клана: +{int((level_info['bonus']-1)*100)}% к выигрышам\n\n"
        text += "Участники:\n"
        
        for member_id in clan['members']:
            try:
                member = bot.get_chat(int(member_id))
                name = member.first_name
                if member.username:
                    name = f"@{member.username}"
                owner_tag = "👑" if member_id == clan['owner'] else ""
                text += f"{owner_tag} {name}\n"
            except:
                text += f"{owner_tag} ID {member_id}\n"
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("📊 Статистика", callback_data="clan_stats"),
            types.InlineKeyboardButton("🚪 Покинуть", callback_data="clan_leave")
        )
    else:
        text += "Ты не состоишь в клане.\n\n"
        text += "**Команды:**\n"
        text += "/clan create [название] - создать клан\n"
        text += "/clan join [название] - вступить в клан\n"
        text += "/clan info [название] - информация о клане\n\n"
        
        if clans:
            text += "🏆 **Топ кланов:**\n"
            sorted_clans = sorted(clans.items(), key=lambda x: x[1]['exp'], reverse=True)[:5]
            for i, (name, data) in enumerate(sorted_clans, 1):
                text += f"{i}. {name} (ур.{data['level']}) - {data['exp']} опыта\n"
        
        markup = None
    
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

def create_clan(message, user_id, clan_name):
    user = get_user(user_id)
    
    if user.get('clan'):
        bot.send_message(message.chat.id, "❌ Ты уже состоишь в клане")
        return
    
    if clan_name in clans:
        bot.send_message(message.chat.id, "❌ Клан с таким названием уже существует")
        return
    
    if len(clan_name) > 20:
        bot.send_message(message.chat.id, "❌ Название клана не должно превышать 20 символов")
        return
    
    if user['balance'] < 50000:
        bot.send_message(message.chat.id, "❌ Для создания клана нужно 50,000 кредиксов")
        return
    
    user['balance'] -= 50000
    clans[clan_name] = {
        'owner': user_id,
        'members': [user_id],
        'level': 1,
        'exp': 0,
        'balance': 0,
        'wins': 0,
        'chat': []
    }
    user['clan'] = clan_name
    
    save_data()
    bot.send_message(message.chat.id, f"✅ Клан **{clan_name}** успешно создан!", parse_mode='Markdown')

def join_clan(message, user_id, clan_name):
    user = get_user(user_id)
    
    if user.get('clan'):
        bot.send_message(message.chat.id, "❌ Ты уже состоишь в клане")
        return
    
    if clan_name not in clans:
        bot.send_message(message.chat.id, "❌ Клан не найден")
        return
    
    clan = clans[clan_name]
    max_members = CLAN_LEVELS[clan['level']]['max_members']
    
    if len(clan['members']) >= max_members:
        bot.send_message(message.chat.id, "❌ В клане нет мест")
        return
    
    clan['members'].append(user_id)
    user['clan'] = clan_name
    
    save_data()
    bot.send_message(message.chat.id, f"✅ Ты вступил в клан **{clan_name}**!", parse_mode='Markdown')
    
    try:
        owner_id = int(clan['owner'])
        bot.send_message(owner_id, f"👥 Новый участник в клане: @{message.from_user.username}")
    except:
        pass

def leave_clan(message, user_id):
    user = get_user(user_id)
    clan_name = user.get('clan')
    
    if not clan_name or clan_name not in clans:
        bot.send_message(message.chat.id, "❌ Ты не состоишь в клане")
        return
    
    clan = clans[clan_name]
    
    if clan['owner'] == user_id:
        if len(clan['members']) > 1:
            bot.send_message(message.chat.id, "❌ Передай права владельца перед уходом")
            return
        else:
            del clans[clan_name]
            bot.send_message(message.chat.id, f"Клан **{clan_name}** распущен", parse_mode='Markdown')
    else:
        clan['members'].remove(user_id)
        bot.send_message(message.chat.id, f"✅ Ты покинул клан **{clan_name}**", parse_mode='Markdown')
    
    user['clan'] = None
    save_data()

def show_clan_info(chat_id, clan_name):
    if not clan_name or clan_name not in clans:
        bot.send_message(chat_id, "❌ Клан не найден")
        return
    
    clan = clans[clan_name]
    level_info = CLAN_LEVELS[clan['level']]
    
    text = f"🏰 **Клан {clan_name}**\n\n"
    text += f"Владелец: "
    
    try:
        owner = bot.get_chat(int(clan['owner']))
        text += f"@{owner.username}" if owner.username else f"ID {clan['owner']}"
    except:
        text += f"ID {clan['owner']}"
    
    text += f"\nУровень: {clan['level']}\n"
    text += f"Опыт: {clan['exp']}/{level_info['exp_needed']}\n"
    text += f"Участников: {len(clan['members'])}/{level_info['max_members']}\n"
    text += f"Казна: {clan.get('balance', 0)}💰\n"
    text += f"Бонус: +{int((level_info['bonus']-1)*100)}% к выигрышам\n\n"
    
    text += "**Участники:**\n"
    for member_id in clan['members']:
        try:
            member = bot.get_chat(int(member_id))
            name = f"@{member.username}" if member.username else member.first_name
            text += f"• {name}\n"
        except:
            text += f"• ID {member_id}\n"
    
    bot.send_message(chat_id, text, parse_mode='Markdown')

# ====================== СИСТЕМА БИЗНЕСОВ ======================
def get_user_businesses(user_id):
    if user_id not in businesses:
        businesses[user_id] = {
            'businesses': [], 
            'last_collect': {},
            'levels': {}
        }
    return businesses[user_id]

@bot.message_handler(commands=['business'])
def business_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        return
    
    args = message.text.split()
    
    if len(args) == 1:
        show_business_menu(message.chat.id, user_id)
    elif args[1] == 'buy' and len(args) == 3:
        buy_business(message, user_id, args[2])
    elif args[1] == 'upgrade' and len(args) == 3:
        upgrade_business(message, user_id, args[2])
    elif args[1] == 'collect':
        collect_business(message, user_id)

def show_business_menu(chat_id, user_id):
    user = get_user(user_id)
    user_biz = get_user_businesses(user_id)
    
    text = "💼 **Система бизнесов**\n\n"
    text += f"💰 Твой баланс: {user['balance']} кредиксов\n\n"
    
    if user_biz['businesses']:
        text += "**Твои бизнесы:**\n"
        now = time.time()
        
        for biz_id in user_biz['businesses']:
            if biz_id in BUSINESSES_DATA:
                biz_data = BUSINESSES_DATA[biz_id]
                last_collect = user_biz['last_collect'].get(biz_id, 0)
                time_left = max(0, last_collect + biz_data['cooldown'] - now)
                level = user_biz['levels'].get(biz_id, 1)
                income = biz_data['income'] * level
                
                if time_left > 0:
                    status = f"⏳ {format_time(time_left)}"
                else:
                    status = "✅ Готов к сбору"
                
                text += f"{biz_data['image']} **{biz_data['name']}** ур.{level}\n"
                text += f"└ Доход: {income}💰 | {status}\n"
        
        text += "\n**Команды:**\n"
        text += "/business collect - собрать доход\n"
        text += "/business upgrade [id] - улучшить бизнес\n"
    else:
        text += "У тебя нет бизнесов. Купи свой первый бизнес:\n\n"
        
        for biz_id, data in BUSINESSES_DATA.items():
            text += f"{data['image']} **{data['name']}**\n"
            text += f"└ Цена: {data['price']}💰 | Доход: {data['income']}💰\n"
            text += f"└ Время: {format_time(data['cooldown'])}\n\n"
        
        text += "Купить: /business buy [id]\n"
        text += "ID: lime, kiosk, cafe, shop, restaurant, hotel"
    
    bot.send_message(chat_id, text, parse_mode='Markdown')

def buy_business(message, user_id, biz_id):
    if biz_id not in BUSINESSES_DATA:
        bot.send_message(message.chat.id, "❌ Бизнес не найден")
        return
    
    user = get_user(user_id)
    user_biz = get_user_businesses(user_id)
    
    if biz_id in user_biz['businesses']:
        bot.send_message(message.chat.id, "❌ У тебя уже есть этот бизнес")
        return
    
    biz_data = BUSINESSES_DATA[biz_id]
    
    if user['balance'] < biz_data['price']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Нужно {biz_data['price']}💰")
        return
    
    user['balance'] -= biz_data['price']
    user_biz['businesses'].append(biz_id)
    user_biz['last_collect'][biz_id] = time.time()
    user_biz['levels'][biz_id] = 1
    
    save_data()
    
    bot.send_message(message.chat.id, 
                    f"✅ Ты купил {biz_data['image']} **{biz_data['name']}**!\n"
                    f"Доход можно собирать раз в {format_time(biz_data['cooldown'])}",
                    parse_mode='Markdown')

def upgrade_business(message, user_id, biz_id):
    user = get_user(user_id)
    user_biz = get_user_businesses(user_id)
    
    if biz_id not in user_biz['businesses']:
        bot.send_message(message.chat.id, "❌ У тебя нет этого бизнеса")
        return
    
    biz_data = BUSINESSES_DATA[biz_id]
    current_level = user_biz['levels'].get(biz_id, 1)
    
    if current_level >= biz_data['max_level']:
        bot.send_message(message.chat.id, "❌ Бизнес уже максимального уровня")
        return
    
    upgrade_cost = biz_data['upgrade_price'] * current_level
    
    if user['balance'] < upgrade_cost:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Нужно {upgrade_cost}💰")
        return
    
    user['balance'] -= upgrade_cost
    user_biz['levels'][biz_id] = current_level + 1
    
    save_data()
    
    bot.send_message(message.chat.id, 
                    f"✅ Бизнес улучшен до {current_level + 1} уровня!\n"
                    f"Новый доход: {biz_data['income'] * (current_level + 1)}💰")

def collect_business(message, user_id):
    user = get_user(user_id)
    user_biz = get_user_businesses(user_id)
    
    if not user_biz['businesses']:
        bot.send_message(message.chat.id, "❌ У тебя нет бизнесов")
        return
    
    now = time.time()
    total_income = 0
    collected = []
    
    clan_bonus = get_clan_bonus(user_id)
    
    for biz_id in user_biz['businesses']:
        if biz_id in BUSINESSES_DATA:
            biz_data = BUSINESSES_DATA[biz_id]
            last_collect = user_biz['last_collect'].get(biz_id, 0)
            
            if now - last_collect >= biz_data['cooldown']:
                level = user_biz['levels'].get(biz_id, 1)
                income = biz_data['income'] * level
                income = int(income * clan_bonus)
                
                total_income += income
                user_biz['last_collect'][biz_id] = now
                collected.append(f"{biz_data['image']} +{income}💰")
    
    if total_income > 0:
        user['balance'] += total_income
        save_data()
        
        clan_name = user.get('clan')
        if clan_name and clan_name in clans:
            add_clan_exp(clan_name, total_income // 100)
        
        bonus_text = f" (+{int((clan_bonus-1)*100)}% бонус клана)" if clan_bonus > 1 else ""
        
        bot.send_message(message.chat.id, 
                        f"✅ Собрано:\n" + "\n".join(collected) + 
                        f"\n\n💰 Всего: +{total_income} кредиксов{bonus_text}")
    else:
        bot.send_message(message.chat.id, "❌ Нет готовых к сбору бизнесов")

# ====================== ДЖЕКПОТ ======================
def start_jackpot_game(message, bet):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    jackpot_contribution = bet // 100
    add_to_jackpot(jackpot_contribution)
    
    jackpot_win = check_jackpot_win(user_id, bet)
    
    if jackpot_win > 0:
        user['balance'] += jackpot_win
        result_text = f"🎰 **ДЖЕКПОТ!** 🎰\n\n"
        result_text += f"Ты выиграл главный приз!\n"
        result_text += f"💰 {jackpot_win} кредиксов!\n\n"
    else:
        result_text = ""
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'jackpot')
    
    if random.random() < 0.4:
        win = bet * 2
        user['balance'] += win
        
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
        
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        
        # Обновляем ивент
        update_event_stats(user_id, 'jackpot', win)
        
        result_text += f"🎉 Ты выиграл {win} кредиксов (x2)!"
    else:
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        
        result_text += f"❌ Ты проиграл {bet} кредиксов."
    
    result_text += f"\n\n💰 Текущий джекпот: {jackpot['total']} кредиксов\n"
    result_text += f"💰 Новый баланс: {user['balance']}"
    
    bot.send_message(message.chat.id, result_text, parse_mode='Markdown')
    save_data()
    clear_game(user_id)

# ====================== МИНЫ ======================
def start_mines_game(message, bet):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    user['game'] = {
        'type': 'mines',
        'bet': bet,
        'chat_id': message.chat.id,
        'stage': 'choosing_mines_count'
    }
    save_data()
    set_game_timer(user_id)
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'mines')
    
    markup = types.InlineKeyboardMarkup(row_width=5)
    markup.add(
        types.InlineKeyboardButton("1 💣", callback_data="mines_count_1"),
        types.InlineKeyboardButton("2 💣", callback_data="mines_count_2"),
        types.InlineKeyboardButton("3 💣", callback_data="mines_count_3"),
        types.InlineKeyboardButton("4 💣", callback_data="mines_count_4"),
        types.InlineKeyboardButton("5 💣", callback_data="mines_count_5")
    )
    
    bot.send_message(message.chat.id, 
                    f"💰 Ставка: {bet} кредиксов\n"
                    f"💣 Выбери количество мин (1-5):", 
                    reply_markup=markup)

def show_mines_field(chat_id, game):
    opened = game.get('opened', [])
    mines = game.get('mines', [])
    mines_count = len(mines)
    
    markup = types.InlineKeyboardMarkup(row_width=5)
    buttons = []
    
    for i in range(1, 26):
        if i in opened:
            if i in mines:
                emoji = '💣'
            else:
                emoji = '✅'
        else:
            emoji = '📦'
        
        buttons.append(types.InlineKeyboardButton(emoji, callback_data=f"mines_cell_{i}"))
    
    for i in range(0, 25, 5):
        markup.add(*buttons[i:i+5])
    
    opened_count = len(opened)
    safe_count = 25 - mines_count
    
    if opened_count > 0:
        if opened_count in MINES_MULTIPLIERS[mines_count]:
            current_mult = MINES_MULTIPLIERS[mines_count][opened_count]
        else:
            max_opened = max(MINES_MULTIPLIERS[mines_count].keys())
            current_mult = MINES_MULTIPLIERS[mines_count][max_opened]
    else:
        current_mult = 1.0
    
    current_win = int(game['bet'] * current_mult)
    
    markup.add(types.InlineKeyboardButton(f"💰 Забрать {current_win}💰", callback_data="mines_take"))
    
    bot.send_message(chat_id, 
                    f"💣 Мины!\n"
                    f"Мин: {mines_count}\n"
                    f"Открыто: {opened_count}/{safe_count}\n"
                    f"Текущий множитель: x{current_mult:.2f}\n"
                    f"Потенциальный выигрыш: {current_win}💰",
                    reply_markup=markup)

# ====================== БАШНЯ ======================
def start_tower_game(message, bet, mines=1):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    user['game'] = {
        'type': 'tower',
        'bet': bet,
        'chat_id': message.chat.id,
        'stage': 'playing_tower'
    }
    
    cells = list(range(1, 6))
    random.shuffle(cells)
    mine_positions = set(cells[:mines])
    safe_positions = set(cells[mines:])
    
    user['game']['mines'] = list(mine_positions)
    user['game']['safe'] = list(safe_positions)
    user['game']['opened'] = []
    user['game']['steps'] = 0
    save_data()
    set_game_timer(user_id)
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'tower')
    
    show_tower_field(message.chat.id, user['game'])

def show_tower_field(chat_id, game):
    markup = types.InlineKeyboardMarkup(row_width=5)
    buttons = []
    for cell in range(1, 6):
        if cell not in game['opened']:
            buttons.append(types.InlineKeyboardButton(f"📦 {cell}", callback_data=f"tower_cell_{cell}"))
    if buttons:
        markup.add(*buttons)
    bot.send_message(chat_id, "📦 Выбери ячейку, чтобы открыть (всего 5 ячеек):", reply_markup=markup)

# ====================== ФИШКИ ======================
def start_color_game(message, bet, color):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'color')
    
    result = random.choice(['black', 'white'])
    if color == result:
        win = bet * 2
        # Бонус ивента
        win = int(win * get_event_multiplier())
        
        user['balance'] += win
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        
        # Обновляем ивент
        update_event_stats(user_id, 'color', win)
        
        result_text = f"🎉 Выпало {'⚫️ чёрное' if result == 'black' else '⚪️ белое'}! Ты угадал!\n💰 Ты выиграл {win} кредиксов!"
    else:
        result_text = f"❌ Выпало {'⚫️ чёрное' if result == 'black' else '⚪️ белое'}. Ты проиграл {bet} кредиксов."
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        
        # Обновляем ивент
        update_event_stats(user_id, 'color', 0)
    
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    bot.send_message(message.chat.id, f"{result_text}\n💰 Новый баланс: {user['balance']}")
    clear_game(user_id)
    save_data()

# ====================== X2/X3/X5 ======================
def start_random_x_game(message, bet, mult):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'random_x')
    
    chances = {2:50, 3:30, 5:20}
    chance = chances.get(mult, 50)
    
    if random.randint(1, 100) <= chance:
        win = bet * mult
        # Бонус ивента
        win = int(win * get_event_multiplier())
        
        user['balance'] += win
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        
        # Обновляем ивент
        update_event_stats(user_id, 'random_x', win)
        
        result_text = f"🎉 Удача! x{mult} сработало!\n💰 Ты выиграл {win} кредиксов!"
    else:
        result_text = f"❌ Не повезло. Ты проиграл {bet} кредиксов."
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        
        # Обновляем ивент
        update_event_stats(user_id, 'random_x', 0)
    
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    bot.send_message(message.chat.id, f"{result_text}\n💰 Новый баланс: {user['balance']}")
    clear_game(user_id)
    save_data()

# ====================== РУССКАЯ РУЛЕТКА ======================
def start_russian_roulette_game(message, bet):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'russian_roulette')
    
    survival_chance = 5/6
    if random.random() < survival_chance:
        win = int(bet * 2.135)
        # Бонус ивента
        win = int(win * get_event_multiplier())
        
        user['balance'] += win
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        
        # Обновляем ивент
        update_event_stats(user_id, 'russian_roulette', win)
        
        result_text = f"😌 Щелчок... Ты выжил!\n💰 Ты выиграл {win} кредиксов (x2.135)!"
    else:
        result_text = f"💥 Бах! Тебе не повезло...\nТы проиграл {bet} кредиксов."
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        
        # Обновляем ивент
        update_event_stats(user_id, 'russian_roulette', 0)
    
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    bot.send_message(message.chat.id, f"{result_text}\n💰 Новый баланс: {user['balance']}")
    clear_game(user_id)
    save_data()

# ====================== ОЧКО (21) ======================
def get_card():
    values = list(range(2, 10)) + [10]*4 + [11]
    return random.choice(values)

def calc_hand(hand):
    return sum(hand)

def hand_to_str(hand):
    cards = []
    for card in hand:
        if card == 11:
            cards.append('Т')
        elif card == 10:
            cards.append('10')
        else:
            cards.append(str(card))
    return ' + '.join(cards)

def start_blackjack_game(message, bet):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    user['game'] = {
        'type': 'blackjack',
        'bet': bet,
        'chat_id': message.chat.id,
        'stage': 'playing_21'
    }
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'blackjack')
    
    player_hand = [get_card(), get_card()]
    dealer_hand = [get_card(), get_card()]
    user['game']['player_hand'] = player_hand
    user['game']['dealer_hand'] = dealer_hand
    save_data()
    set_game_timer(user_id)
    
    player_sum = calc_hand(player_hand)
    dealer_visible = dealer_hand[0]
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🎴 Ещё", callback_data="21_hit"),
        types.InlineKeyboardButton("🛑 Хватит", callback_data="21_stand")
    )
    
    msg = (f"🃏 **Очко (21)**\n\n"
           f"💰 Ставка: {bet} кредиксов\n"
           f"👤 Твои карты: {hand_to_str(player_hand)} = **{player_sum}**\n"
           f"🤵 Карта дилера: {dealer_visible}\n\n"
           f"Выбери действие:")
    
    bot.send_message(message.chat.id, msg, reply_markup=markup, parse_mode='Markdown')

# ====================== КРАШ ======================
def start_crash_game(message, bet):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'crash')
    
    # Снимаем ставку
    user['balance'] -= bet
    
    # Генерируем точку краша
    crash_point = generate_crash_point()
    
    # Создаем игру
    user['game'] = {
        'type': 'crash',
        'bet': bet,
        'chat_id': message.chat.id,
        'stage': 'playing_crash',
        'crash_point': crash_point,
        'current_mult': 1.0,
        'active': True,
        'message_id': None
    }
    save_data()
    set_game_timer(user_id)
    
    # Создаем блокировку
    if user_id not in crash_locks:
        crash_locks[user_id] = Lock()
    
    # Отправляем начальное сообщение
    bonuses = get_beaver_bonuses(user_id)
    crash_bonus = bonuses['crash_mult_bonus']
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🚀 Забрать", callback_data="crash_take"))
    
    msg = bot.send_message(
        message.chat.id,
        f"🚀 **КРАШ ИГРА**\n\n"
        f"💰 Ставка: {bet} кредиксов\n"
        f"📈 Текущий множитель: **1.00x**\n"
        f"✨ Бонус бобров: +{crash_bonus}% к выигрышу\n\n"
        f"Забери выигрыш до взрыва!",
        reply_markup=markup,
        parse_mode='Markdown'
    )
    
    user['game']['message_id'] = msg.message_id
    save_data()
    
    # Запускаем обновление
    timer = Timer(0.5, update_crash, [user_id])
    timer.daemon = True
    crash_update_timers[user_id] = timer
    timer.start()

def generate_crash_point():
    """Генерирует точку краша"""
    r = random.random()
    if r < 0.05:
        return 1.0 + random.random() * 0.3
    elif r < 0.2:
        return 1.3 + random.random() * 0.7
    elif r < 0.5:
        return 2.0 + random.random() * 3.0
    elif r < 0.8:
        return 5.0 + random.random() * 5.0
    else:
        return 10.0 + random.random() * 90.0

def update_crash(user_id):
    user_id = str(user_id)
    
    if user_id in crash_locks:
        with crash_locks[user_id]:
            _update_crash_locked(user_id)
    else:
        _update_crash_locked(user_id)

def _update_crash_locked(user_id):
    user = users.get(user_id)
    if not user or user.get('game') is None or user['game'].get('type') != 'crash':
        if user_id in crash_update_timers:
            crash_update_timers[user_id].cancel()
            del crash_update_timers[user_id]
        return
    
    game = user['game']
    
    if not game.get('active', False):
        return
    
    chat_id = game.get('chat_id', int(user_id))
    current = game['current_mult']
    crash_point = game['crash_point']
    message_id = game.get('message_id')
    bet = game['bet']
    
    new_mult = current * 1.025
    new_mult = round(new_mult, 2)
    
    if new_mult >= crash_point:
        game['active'] = False
        game['stage'] = 'crashed'
        
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        
        # Обновляем ивент
        update_event_stats(user_id, 'crash', 0)
        
        try:
            bot.edit_message_text(
                f"💥 **РАКЕТА ВЗОРВАЛАСЬ!** 💥\n\n"
                f"💰 Ставка: {bet} кредиксов\n"
                f"💥 Множитель краша: **{crash_point:.2f}x**\n"
                f"📈 Ты не успел забрать...\n\n"
                f"❌ Ты проиграл {bet} кредиксов.\n"
                f"💰 Новый баланс: {user['balance']}",
                chat_id,
                message_id,
                parse_mode='Markdown'
            )
        except:
            pass
        
        if user_id in crash_update_timers:
            crash_update_timers[user_id].cancel()
            del crash_update_timers[user_id]
        if user_id in game_timers:
            game_timers[user_id].cancel()
            del game_timers[user_id]
        
        user['game'] = None
        save_data()
        return
    
    game['current_mult'] = new_mult
    save_data()
    
    bonuses = get_beaver_bonuses(user_id)
    crash_bonus = bonuses['crash_mult_bonus']
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🚀 Забрать", callback_data="crash_take"))
    
    try:
        potential_win = int(bet * new_mult * (1 + crash_bonus/100))
        bot.edit_message_text(
            f"🚀 **КРАШ ИГРА**\n\n"
            f"💰 Ставка: {bet} кредиксов\n"
            f"📈 Текущий множитель: **{new_mult:.2f}x**\n"
            f"✨ Бонус бобров: +{crash_bonus}% к выигрышу\n"
            f"💎 Потенциальный выигрыш: {potential_win}💰\n\n"
            f"Забери выигрыш до взрыва!",
            chat_id,
            message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    except Exception as e:
        print(f"Ошибка обновления краша: {e}")
        if user_id in crash_update_timers:
            crash_update_timers[user_id].cancel()
            del crash_update_timers[user_id]
        if user_id in game_timers:
            game_timers[user_id].cancel()
            del game_timers[user_id]
        user['balance'] += bet
        user['game'] = None
        save_data()
        return
    
    set_game_timer(user_id)
    
    delay = 0.4 if new_mult < 3.0 else (0.5 if new_mult < 10.0 else 0.6)
    
    timer = Timer(delay, update_crash, [user_id])
    timer.daemon = True
    crash_update_timers[user_id] = timer
    timer.start()

def crash_take_win(user_id, call):
    user = users.get(user_id)
    if not user or user.get('game') is None or user['game'].get('type') != 'crash':
        bot.answer_callback_query(call.id, "❌ Игра не найдена")
        return False
    
    game = user['game']
    
    if user_id in crash_locks:
        with crash_locks[user_id]:
            return _crash_take_win_locked(user_id, call)
    else:
        return _crash_take_win_locked(user_id, call)

def _crash_take_win_locked(user_id, call):
    user = users.get(user_id)
    game = user['game']
    
    if not game.get('active', False):
        bot.answer_callback_query(call.id, "❌ Игра уже завершена")
        return False
    
    bet = game['bet']
    current_mult = game['current_mult']
    crash_point = game['crash_point']
    
    if current_mult >= crash_point:
        bot.answer_callback_query(call.id, "💥 Ракета уже взорвалась!")
        return False
    
    bonuses = get_beaver_bonuses(user_id)
    crash_bonus = 1 + bonuses['crash_mult_bonus'] / 100
    
    # Бонус ивента
    event_mult = get_event_multiplier()
    
    win = int(bet * current_mult * crash_bonus * event_mult)
    
    user['balance'] += win
    
    user['total_wins'] = user.get('total_wins', 0) + 1
    user['win_streak'] = user.get('win_streak', 0) + 1
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    
    # Обновляем задания
    update_quest_progress(user_id, 'win', 1)
    update_quest_progress(user_id, 'earn', win // 1000)
    
    # Обновляем ивент
    update_event_stats(user_id, 'crash', win)
    
    game['active'] = False
    
    if user_id in crash_update_timers:
        crash_update_timers[user_id].cancel()
        del crash_update_timers[user_id]
    if user_id in game_timers:
        game_timers[user_id].cancel()
        del game_timers[user_id]
    
    try:
        win_text = (
            f"🎉 **ТЫ ЗАБРАЛ ВЫИГРЫШ!** 🎉\n\n"
            f"💰 Ставка: {bet} кредиксов\n"
            f"📈 Множитель: **{current_mult:.2f}x**\n"
            f"💥 Ракета взорвалась бы на: {crash_point:.2f}x\n"
            f"✨ Бонус бобров: +{int((crash_bonus-1)*100)}%\n"
            f"🎉 Бонус ивента: x{event_mult}\n\n"
            f"✅ Ты выиграл: **{win} кредиксов**!\n"
            f"💰 Новый баланс: {user['balance']}"
        )
        bot.edit_message_text(
            win_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='Markdown'
        )
    except:
        bot.send_message(
            call.message.chat.id,
            f"🎉 Ты выиграл {win} кредиксов в Краше! Новый баланс: {user['balance']}"
        )
    
    user['game'] = None
    save_data()
    
    bot.answer_callback_query(call.id, f"🎉 Ты выиграл {win} кредиксов!")
    return True

# ====================== СЛОТЫ ======================
def start_slots_game(message, bet):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'slots')
    
    slots_message = bot.send_message(message.chat.id, "🎰 Крутим слоты...")
    time.sleep(1)
    
    result_text, win = slots_spin(user_id, bet)
    bot.edit_message_text(result_text, message.chat.id, slots_message.message_id)
    
    if win > bet:
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        # Обновляем ивент
        update_event_stats(user_id, 'slots', win)
    else:
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        if win < bet:
            user['total_lost'] = user.get('total_lost', 0) + (bet - win)
        # Обновляем ивент
        update_event_stats(user_id, 'slots', 0)
    
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    save_data()
    clear_game(user_id)

def slots_spin(user_id, bet):
    user = get_user(user_id)
    bonuses = get_beaver_bonuses(user_id)
    slots_bonus = bonuses['slots_bonus'] / 100
    
    symbols = [random.choice(SLOTS_SYMBOLS) for _ in range(3)]
    combo = tuple(symbols)
    
    event_mult = get_event_multiplier()
    
    if combo in SLOTS_PAYOUTS:
        mult = SLOTS_PAYOUTS[combo]
        win = int(bet * mult * (1 + slots_bonus) * event_mult)
        user['balance'] += win
        result_text = f"🎰 {symbols[0]} | {symbols[1]} | {symbols[2]} 🎰\n\n"
        result_text += f"🎉 Выигрышная комбинация! x{mult}\n"
        result_text += f"✨ Бонус бобров: +{int(slots_bonus*100)}%\n"
        result_text += f"🎉 Бонус ивента: x{event_mult}\n"
        result_text += f"💰 Выигрыш: {win} кредиксов."
    elif symbols[0] == symbols[1] or symbols[1] == symbols[2] or symbols[0] == symbols[2]:
        win = bet
        user['balance'] += win
        result_text = f"🎰 {symbols[0]} | {symbols[1]} | {symbols[2]} 🎰\n\n"
        result_text += f"🤝 Два одинаковых! Ставка возвращена.\n💰 Возврат: {bet} кредиксов."
    else:
        win = 0
        result_text = f"🎰 {symbols[0]} | {symbols[1]} | {symbols[2]} 🎰\n\n"
        result_text += f"❌ Неудачная комбинация. Ты проиграл {bet} кредиксов."
    
    save_data()
    return result_text, win

# ====================== КОСТИ ======================
def start_dice_game(message, bet, dice_type, dice_choice):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'dice')
    
    total = random.randint(2, 12)
    win = 0
    
    if dice_type == 'number':
        if total == dice_choice:
            win = bet * 6
            result_text = f"🎲 Выпало {total}! Ты угадал число! x6"
        else:
            result_text = f"🎲 Выпало {total}. Ты не угадал."
    elif dice_type == 'even_odd':
        if dice_choice == 'even' and total % 2 == 0:
            win = bet * 2
            result_text = f"🎲 Выпало {total} (чётное)! Ты выиграл! x2"
        elif dice_choice == 'odd' and total % 2 == 1:
            win = bet * 2
            result_text = f"🎲 Выпало {total} (нечётное)! Ты выиграл! x2"
        else:
            result_text = f"🎲 Выпало {total}. Ты проиграл."
    elif dice_type == 'range':
        if dice_choice == 'over7' and total > 7:
            win = bet * 2
            result_text = f"🎲 Выпало {total} (больше 7)! Ты выиграл! x2"
        elif dice_choice == 'under7' and total < 7:
            win = bet * 2
            result_text = f"🎲 Выпало {total} (меньше 7)! Ты выиграл! x2"
        else:
            result_text = f"🎲 Выпало {total}. Ты проиграл."
    
    if win > 0:
        # Бонус ивента
        win = int(win * get_event_multiplier())
        user['balance'] += win
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        # Обновляем ивент
        update_event_stats(user_id, 'dice', win)
    else:
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        # Обновляем ивент
        update_event_stats(user_id, 'dice', 0)
    
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    bot.send_message(message.chat.id, f"{result_text}\n💰 Новый баланс: {user['balance']}")
    clear_game(user_id)
    save_data()

# ====================== РУЛЕТКА ======================
def get_color_emoji(color):
    if color == 'red':
        return '🔴'
    elif color == 'black':
        return '⚫️'
    else:
        return '🟢'

def get_roulette_bet_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🔢 Число (x36)", callback_data="roulette_type_straight"),
        types.InlineKeyboardButton("🔴 Красное (x2)", callback_data="roulette_type_red"),
        types.InlineKeyboardButton("⚫️ Чёрное (x2)", callback_data="roulette_type_black"),
        types.InlineKeyboardButton("🟢 0 (x36)", callback_data="roulette_type_zero"),
        types.InlineKeyboardButton("🔲 Чётное (x2)", callback_data="roulette_type_even"),
        types.InlineKeyboardButton("🔳 Нечётное (x2)", callback_data="roulette_type_odd"),
        types.InlineKeyboardButton("1-18 (x2)", callback_data="roulette_type_1-18"),
        types.InlineKeyboardButton("19-36 (x2)", callback_data="roulette_type_19-36"),
        types.InlineKeyboardButton("1-12 (x3)", callback_data="roulette_type_1st"),
        types.InlineKeyboardButton("13-24 (x3)", callback_data="roulette_type_2nd"),
        types.InlineKeyboardButton("25-36 (x3)", callback_data="roulette_type_3rd")
    )
    return markup

def roulette_spin():
    number = random.choice(ROULETTE_NUMBERS)
    color = 'green' if number == 0 else ('red' if number in RED_NUMBERS else 'black')
    return number, color

def roulette_result(bet, bet_type, bet_value, number, color):
    win = 0
    multiplier = 0
    
    if bet_type == 'straight':
        if number == bet_value:
            multiplier = ROULETTE_MULTIPLIERS['straight']
            win = bet * multiplier
    elif bet_type == 'color':
        if color == bet_value:
            multiplier = ROULETTE_MULTIPLIERS['color']
            win = bet * multiplier
    elif bet_type == 'even_odd':
        if number != 0:
            if bet_value == 'even' and number % 2 == 0:
                multiplier = ROULETTE_MULTIPLIERS['even']
                win = bet * multiplier
            elif bet_value == 'odd' and number % 2 == 1:
                multiplier = ROULETTE_MULTIPLIERS['odd']
                win = bet * multiplier
    elif bet_type == 'range':
        if number != 0:
            if bet_value == '1-18' and 1 <= number <= 18:
                multiplier = ROULETTE_MULTIPLIERS['1-18']
                win = bet * multiplier
            elif bet_value == '19-36' and 19 <= number <= 36:
                multiplier = ROULETTE_MULTIPLIERS['19-36']
                win = bet * multiplier
    elif bet_type == 'dozen':
        if number != 0:
            if bet_value == '1st' and 1 <= number <= 12:
                multiplier = ROULETTE_MULTIPLIERS['dozen']
                win = bet * multiplier
            elif bet_value == '2nd' and 13 <= number <= 24:
                multiplier = ROULETTE_MULTIPLIERS['dozen']
                win = bet * multiplier
            elif bet_value == '3rd' and 25 <= number <= 36:
                multiplier = ROULETTE_MULTIPLIERS['dozen']
                win = bet * multiplier
    
    return win, multiplier

def start_roulette_game(message, bet, bet_type, bet_value=None):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if bet > user['balance']:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
        return
    if bet > MAX_BET:
        bot.send_message(message.chat.id, f"❌ Максимальная ставка: {MAX_BET}")
        return
    
    user['balance'] -= bet
    
    # Обновляем задания
    update_quest_progress(user_id, 'play', 1, 'roulette')
    
    number, color = roulette_spin()
    win, mult = roulette_result(bet, bet_type, bet_value, number, color)
    
    if win > 0:
        # Бонус ивента
        win = int(win * get_event_multiplier())
        user['balance'] += win
        user['total_wins'] = user.get('total_wins', 0) + 1
        user['win_streak'] = user.get('win_streak', 0) + 1
        # Обновляем задания
        update_quest_progress(user_id, 'win', 1)
        update_quest_progress(user_id, 'earn', win // 1000)
        # Обновляем ивент
        update_event_stats(user_id, 'roulette', win)
        
        result_text = f"🎉 Выпало {number} {get_color_emoji(color)}! Ты выиграл {win} кредиксов"
        if mult > 0:
            result_text += f" (x{mult})"
    else:
        result_text = f"❌ Выпало {number} {get_color_emoji(color)}. Ты проиграл {bet} кредиксов."
        user['total_losses'] = user.get('total_losses', 0) + 1
        user['win_streak'] = 0
        user['total_lost'] = user.get('total_lost', 0) + bet
        # Обновляем ивент
        update_event_stats(user_id, 'roulette', 0)
    
    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
    save_data()
    
    result_text += f"\n💰 Новый баланс: {user['balance']}"
    
    bot.send_message(message.chat.id, result_text)
    clear_game(user_id)

# ====================== БАНКОВСКАЯ СИСТЕМА ======================
def apply_bank_interest(user_id):
    user = get_user(user_id)
    bank = user.get('bank', {'balance': 0, 'last_interest': time.time(), 'history': []})
    now = time.time()
    
    if now - bank['last_interest'] >= BANK_INTEREST_INTERVAL and bank['balance'] > 0:
        bonuses = get_beaver_bonuses(user_id)
        bank_bonus = 1 + bonuses['bank_interest_bonus'] / 100
        
        interest = int(bank['balance'] * BANK_INTEREST_RATE * bank_bonus)
        if interest > 0:
            bank['balance'] += interest
            timestamp = time.strftime("%d.%m %H:%M")
            bank['history'].insert(0, f"💹 Проценты +{interest} (с бонусом {int((bank_bonus-1)*100)}%) — {timestamp}")
            bank['history'] = bank['history'][:10]
        bank['last_interest'] = now
        user['bank'] = bank
        save_data()

def show_bank_menu(chat_id, user_id):
    user = get_user(user_id)
    bank = user.get('bank', {'balance': 0})
    
    bonuses = get_beaver_bonuses(user_id)
    bank_bonus = bonuses['bank_interest_bonus']
    
    text = (f"🏦 **Банк**\n\n"
            f"💰 Основной баланс: {user['balance']} кредиксов\n"
            f"🏦 На депозите: {bank['balance']} кредиксов\n"
            f"📈 Процентная ставка: {BANK_INTEREST_RATE*100}% в 24ч")
    
    if bank_bonus > 0:
        text += f" (+{bank_bonus}% от бобров)\n"
    else:
        text += "\n"
    
    text += f"\nВыбери действие:"
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("💰 Баланс", callback_data="bank_balance"),
        types.InlineKeyboardButton("📥 Положить", callback_data="bank_deposit"),
        types.InlineKeyboardButton("📤 Снять", callback_data="bank_withdraw"),
        types.InlineKeyboardButton("📜 История", callback_data="bank_history"),
        types.InlineKeyboardButton("🚪 Выход", callback_data="bank_exit")
    )
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

def add_bank_history(user_id, operation):
    user = get_user(user_id)
    bank = user.get('bank', {'balance': 0, 'history': []})
    timestamp = time.strftime("%d.%m %H:%M")
    bank['history'].insert(0, f"{operation} — {timestamp}")
    bank['history'] = bank['history'][:10]
    user['bank'] = bank
    save_data()

# ====================== МАРКЕТ БОБРОВ ======================
def show_market_menu(chat_id, user_id):
    user = get_user(user_id)
    
    text = "🦫 **Магазин коллекционных бобров**\n\n"
    
    if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
        text += "🎉 **ИВЕНТОВЫЙ БОБЁР В ПРОДАЖЕ!** 🎉\n\n"
    
    text += "Каждый бобёр даёт уникальные бонусы:\n\n"
    
    for beaver_id, data in BEAVERS_DATA.items():
        available = data['total'] - data['sold']
        emoji = "✅" if available > 0 else "❌"
        text += f"{emoji} **{data['name']}**\n"
        text += f"└ Цена: {data['price']} кредиксов\n"
        text += f"└ Редкость: {data['rarity']}\n"
        text += f"└ Бонус: {data['bonus']}\n"
        text += f"└ Осталось: {available} шт.\n\n"
    
    text += f"\n💰 Твой баланс: {user['balance']} кредиксов\n"
    text += f"🦫 Твои бобры: {sum(user.get('beavers', {}).values())} шт.\n\n"
    text += "Выбери бобра для покупки:"
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    for beaver_id, data in BEAVERS_DATA.items():
        available = data['total'] - data['sold']
        if available > 0:
            btn_text = f"{data['name']} - {data['price']}💰"
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"market_buy_{beaver_id}"))
    
    markup.add(types.InlineKeyboardButton("📊 Моя коллекция", callback_data="market_collection"))
    markup.add(types.InlineKeyboardButton("🚪 Выход", callback_data="market_exit"))
    
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

def show_collection(chat_id, user_id):
    user = get_user(user_id)
    beavers = user.get('beavers', {})
    
    if not beavers:
        bot.send_message(chat_id, "🦫 У тебя пока нет бобров. Купи их в маркете!")
        return
    
    text = "📊 **Твоя коллекция бобров:**\n\n"
    
    for beaver_id, count in beavers.items():
        if count > 0 and beaver_id in BEAVERS_DATA:
            data = BEAVERS_DATA[beaver_id]
            text += f"🦫 **{data['name']}** — {count} шт.\n"
            text += f"└ Редкость: {data['rarity']}\n"
            text += f"└ Бонус: {data['bonus']}\n\n"
    
    bonuses = get_beaver_bonuses(user_id)
    text += "**Твои бонусы:**\n"
    if bonuses['referral_bonus'] > 0:
        text += f"└ Рефералы: +{bonuses['referral_bonus']}%\n"
    if bonuses['slots_bonus'] > 0:
        text += f"└ Слоты: +{bonuses['slots_bonus']}%\n"
    if bonuses['roulette_bonus'] > 0:
        text += f"└ Русская рулетка: +{bonuses['roulette_bonus']}%\n"
    if bonuses['bank_interest_bonus'] > 0:
        text += f"└ Банк: +{bonuses['bank_interest_bonus']}%\n"
    if bonuses['max_bet_bonus'] > 0:
        text += f"└ Макс. ставка: +{bonuses['max_bet_bonus']}%\n"
    if bonuses['crash_mult_bonus'] > 0:
        text += f"└ Краш: +{bonuses['crash_mult_bonus']}%\n"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("◀️ Назад в маркет", callback_data="market_back"))
    
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

def buy_beaver(user_id, beaver_id):
    user = get_user(user_id)
    
    if beaver_id not in BEAVERS_DATA:
        return False, "❌ Такого бобра не существует."
    
    beaver = BEAVERS_DATA[beaver_id]
    available = beaver['total'] - beaver['sold']
    
    if available <= 0:
        return False, f"❌ {beaver['name']} закончились!"
    
    if user['balance'] < beaver['price']:
        return False, f"❌ Недостаточно средств. Нужно: {beaver['price']} кредиксов."
    
    user['balance'] -= beaver['price']
    beaver['sold'] += 1
    
    if 'beavers' not in user:
        user['beavers'] = {}
    user['beavers'][beaver_id] = user['beavers'].get(beaver_id, 0) + 1
    
    save_data()
    
    return True, f"✅ Ты купил {beaver['name']} за {beaver['price']} кредиксов!"

# ====================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ======================
def get_beaver_bonuses(user_id):
    user = get_user(user_id)
    beavers = user.get('beavers', {})
    bonuses = {
        'referral_bonus': 0,
        'slots_bonus': 0,
        'roulette_bonus': 0,
        'bank_interest_bonus': 0,
        'max_bet_bonus': 0,
        'crash_mult_bonus': 0
    }
    for beaver_id, count in beavers.items():
        if count > 0 and beaver_id in BEAVERS_DATA:
            if beaver_id == 'las':
                bonuses['referral_bonus'] += 5 * count
            elif beaver_id == 'tuntun':
                bonuses['slots_bonus'] += 10 * count
            elif beaver_id == 'lotlot':
                bonuses['roulette_bonus'] += 15 * count
            elif beaver_id == 'kredi':
                bonuses['bank_interest_bonus'] += 20 * count
            elif beaver_id == 'vanddos':
                bonuses['max_bet_bonus'] += 25 * count
                bonuses['crash_mult_bonus'] += 30 * count
    return bonuses

def show_ref_info(user_id, chat_id):
    bot_info = bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start={user_id}"
    
    bonuses = get_beaver_bonuses(user_id)
    referral_bonus = bonuses['referral_bonus']
    
    text = f"👥 Твоя реферальная ссылка:\n{ref_link}\n\n"
    text += f"📊 Приглашено друзей: {users[user_id]['referrals']}\n"
    text += f"🎁 За каждого друга ты получаешь 3000 кредиксов"
    
    if referral_bonus > 0:
        text += f" + {referral_bonus}% бонус от бобров"
    
    bot.send_message(chat_id, text)

def show_top(chat_id):
    sorted_users = sorted(
        [(str(k), v) for k, v in users.items()], 
        key=lambda x: x[1]['balance'], 
        reverse=True
    )[:10]
    if not sorted_users:
        bot.send_message(chat_id, "Пока нет пользователей в топе.")
        return
    text = "🏆 ТОП 10 ПО БАЛАНСУ:\n\n"
    for i, (uid, data) in enumerate(sorted_users, 1):
        try:
            user = bot.get_chat(int(uid))
            name = user.first_name
            if user.username:
                name = f"@{user.username}"
                update_username_cache(int(uid), user.username)
        except:
            name = f"ID {uid}"
        beavers_count = sum(data.get('beavers', {}).values())
        text += f"{i}. 👤 {name} — 💰 {data['balance']} кредиксов (🦫 {beavers_count})\n"
    bot.send_message(chat_id, text)

def show_profile(chat_id, user_id):
    user = get_user(user_id)
    
    text = f"📱 **Профиль игрока**\n\n"
    text += f"👤 ID: {user_id}\n"
    text += f"💸 Ваш баланс: {user['balance']} кредиксов 💫\n"
    text += f"🎰 Проиграно кредиксов: {user.get('total_lost', 0)} 👾\n\n"
    text += "📊 **Статистика игр:**\n"
    text += f"🎮 Сыграно игр: {user.get('games_played', 0)}\n"
    text += f"✅ Побед: {user.get('total_wins', 0)}\n"
    text += f"❌ Поражений: {user.get('total_losses', 0)}\n"
    text += f"🔥 Текущий стрик: {user.get('win_streak', 0)}\n"
    text += f"🏆 Макс. стрик: {user.get('max_win_streak', 0)}\n\n"
    
    clan_name = user.get('clan')
    if clan_name and clan_name in clans:
        text += f"👥 Клан: {clan_name} (ур.{clans[clan_name]['level']})\n\n"
    
    if user_id in user_achievements:
        count = len(user_achievements[user_id])
        text += f"🏆 Достижений: {count}/{len(achievements)}\n\n"
    
    if user_id in event_data['participants']:
        text += f"🎉 Очков ивента: {event_data['participants'][user_id]['points']}\n\n"
    
    text += f"👥 Рефералов: {user.get('referrals', 0)}"
    
    bot.send_message(chat_id, text, parse_mode='Markdown')

def format_time(seconds):
    if seconds < 60:
        return f"{int(seconds)} сек"
    elif seconds < 3600:
        return f"{int(seconds/60)} мин"
    elif seconds < 86400:
        return f"{int(seconds/3600)} ч"
    else:
        return f"{int(seconds/86400)} д"

def get_help_text():
    help_text = (
        "🕹 **Доступные игры:**\n\n"
        "🏰 **Башня:** 5 ячеек, выбираешь количество мин (1-3) и открываешь ячейки.\n\n"
        "💣 **Мины:** поле 5x5, выбираешь количество мин (1-5) и открываешь клетки.\n\n"
        "🎰 **Джекпот:** общий накопительный приз. 1% от каждой ставки идёт в джекпот.\n\n"
        "⚫️⚪️ **Фишки:** угадай цвет. Шанс 50%, коэффициент x2.\n\n"
        "🎲 **X2/X3/X5:** выбери множитель и испытай удачу!\n\n"
        "🔫 **Русская рулетка:** рискни! Шанс выжить 5/6, множитель x2.135\n\n"
        "🃏 **Очко (21):** игра против бота. Кто ближе к 21.\n\n"
        "🚀 **Краш:** ракета взлетает, множитель растёт.\n\n"
        "🎰 **Слоты:** классический однорукий бандит.\n\n"
        "🎲 **Кости:** выбери тип ставки (число, чёт/нечет, больше/меньше 7).\n\n"
        "🎰 **РУЛЕТКА:** европейская рулетка.\n\n"
        "💼 **Бизнес:** покупай и улучшай бизнесы.\n\n"
        "👥 **Клан:** создай или вступи в клан.\n\n"
        "⚔️ **Дуэли:** бросай вызов друзьям.\n\n"
        "📋 **Задания:** ежедневные задания с наградами.\n\n"
        "🎉 **Ивент:** особое событие с бонусами!\n\n"
        f"👑 Владелец: {OWNER_USERNAME}\n📢 Канал: {CHANNEL_USERNAME}"
    )
    return help_text

# ====================== НОВАЯ КОМАНДА ПЕРЕДАЧИ ВАЛЮТЫ ======================
@bot.message_handler(commands=['дать'])
def give_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    
    try:
        text = message.text.strip()
        parts = text.split()
        
        if len(parts) < 2:
            bot.send_message(message.chat.id, "❌ Использование:\n• `/дать @username сумма`\n• `/дать сумма` (ответом на сообщение)", parse_mode='Markdown')
            return
        
        target_user_id = None
        amount = None
        
        if len(parts) == 3 and parts[1].startswith('@'):
            target_username = parts[1].replace('@', '').lower()
            amount = parse_bet(parts[2])
            
            if target_username in username_cache:
                target_user_id = username_cache[target_username]
            else:
                bot.send_message(message.chat.id, "❌ Пользователь не найден или не начинал диалог с ботом.")
                return
        
        elif len(parts) == 2 and message.reply_to_message:
            amount = parse_bet(parts[1])
            if message.reply_to_message.from_user:
                target_user_id = str(message.reply_to_message.from_user.id)
        
        if amount is None or amount <= 0:
            bot.send_message(message.chat.id, "❌ Сумма должна быть положительной (можно использовать к и кк, например: 1000, 100к, 5кк).")
            return
        
        if target_user_id is None:
            bot.send_message(message.chat.id, "❌ Не удалось определить получателя. Укажи @username или ответь на сообщение.")
            return
        
        if target_user_id == user_id:
            bot.send_message(message.chat.id, "❌ Нельзя перевести средства самому себе.")
            return
        
        bonuses = get_beaver_bonuses(user_id)
        effective_max_bet = MAX_BET * (1 + bonuses['max_bet_bonus'] / 100)
        if amount > effective_max_bet:
            bot.send_message(message.chat.id, f"❌ Максимальная сумма перевода с твоими бобрами: {int(effective_max_bet)}")
            return
        
        user = get_user(user_id)
        if user['balance'] < amount:
            bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}")
            return
        
        user['balance'] -= amount
        users[target_user_id]['balance'] += amount
        save_data()
        
        sender_name = f"@{message.from_user.username}" if message.from_user.username else f"ID {message.from_user.id}"
        
        bot.send_message(message.chat.id, 
                        f"✅ Ты перевёл {amount} кредиксов пользователю {get_user_name(target_user_id)} 💸\n"
                        f"💰 Твой новый баланс: {user['balance']}")
        
        try:
            bot.send_message(int(target_user_id), 
                           f"💰 **Тебе перевели {amount} кредиксов!**\n"
                           f"👤 Отправитель: {sender_name}\n"
                           f"💰 Текущий баланс: {users[target_user_id]['balance']}",
                           parse_mode='Markdown')
        except Exception as e:
            print(f"Не удалось уведомить получателя: {e}")
            
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

def get_user_name(user_id):
    try:
        user = bot.get_chat(int(user_id))
        if user.username:
            return f"@{user.username}"
        return user.first_name
    except:
        return f"ID {user_id}"

@bot.message_handler(commands=['help'])
def help_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    bot.send_message(message.chat.id, get_help_text(), parse_mode='Markdown')

@bot.message_handler(commands=['cancel'])
def cancel_game(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    user = get_user(user_id)
    if user_id in crash_update_timers:
        crash_update_timers[user_id].cancel()
        del crash_update_timers[user_id]
    if user_id in game_timers:
        game_timers[user_id].cancel()
        del game_timers[user_id]
    if user['game'] is not None:
        if user['game'].get('stage') == 'waiting_bet' and 'bet' in user['game']:
            user['balance'] += user['game']['bet']
        user['game'] = None
        save_data()
        bot.send_message(message.chat.id, 
                        "🛑 Текущая игра отменена. Ставка возвращена (если была).", 
                        reply_markup=main_menu_keyboard())
    else:
        bot.send_message(message.chat.id, "У тебя нет активной игры.")

@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = str(message.from_user.id)
    
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены и не можете использовать бота.")
        return
    
    args = message.text.split()
    
    if message.from_user.username:
        update_username_cache(message.from_user.id, message.from_user.username)
    
    if len(args) > 1 and args[1].isdigit():
        referrer_id = args[1]
        if referrer_id != user_id:
            user = get_user(user_id)
            if user['referrer'] is None:
                user['referrer'] = referrer_id
                if referrer_id in users:
                    users[referrer_id]['balance'] += 3000
                    users[referrer_id]['referrals'] += 1
                    try:
                        bot.send_message(int(referrer_id), 
                                       f"🎉 По твоей реферальной ссылке зарегистрировался новый пользователь!\n💰 Бонус: +3000 кредиксов!")
                    except:
                        pass
                save_data()
    
    get_user(user_id)
    beavers_count = sum(users[user_id].get('beavers', {}).values())
    
    welcome_text = (
        f"👋 Добро пожаловать в игрового бота!\n\n"
        f"👑 Владелец: {OWNER_USERNAME}\n"
        f"📢 Канал: {CHANNEL_USERNAME}\n\n"
        f"💸 Ваш баланс: {users[user_id]['balance']} кредиксов 💫\n"
        f"🎰 Проиграно кредиксов: {users[user_id].get('total_lost', 0)} 👾\n"
        f"🦫 Коллекция бобров: {beavers_count} шт.\n"
    )
    
    if RELEASE_EVENT['active'] and time.time() < RELEASE_EVENT['end_time']:
        time_left = RELEASE_EVENT['end_time'] - time.time()
        days = int(time_left // 86400)
        hours = int((time_left % 86400) // 3600)
        welcome_text += f"\n🎉 **ИВЕНТ В ЧЕСТЬ РЕЛИЗА!** 🎉\n"
        welcome_text += f"⏱ До конца: {days}д {hours}ч\n"
        welcome_text += f"✨ Бонусы: x{RELEASE_EVENT['multiplier']} к выигрышам!\n\n"
    
    welcome_text += f"🎮 Выбери игру в меню ниже."
    
    bot.send_message(
        message.chat.id,
        welcome_text,
        reply_markup=main_menu_keyboard(),
        parse_mode='Markdown'
    )

# ====================== ОСТАЛЬНЫЕ КОМАНДЫ ======================
@bot.message_handler(commands=['profile'])
def profile_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    show_profile(message.chat.id, user_id)

@bot.message_handler(commands=['daily'])
def daily_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    
    success, msg = claim_daily_bonus(user_id)
    bot.send_message(message.chat.id, msg)

@bot.message_handler(commands=['achievements'])
def achievements_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    
    text = "🏆 **Достижения**\n\n"
    
    for ach_id, ach in achievements.items():
        unlocked = user_id in user_achievements and ach_id in user_achievements[user_id]
        status = "✅" if unlocked else "❌"
        text += f"{status} **{ach['name']}**\n"
        text += f"└ {ach['desc']}\n"
        text += f"└ Награда: {ach['reward']}💰\n\n"
    
    bot.send_message(message.chat.id, text, parse_mode='Markdown')

@bot.message_handler(commands=['duel'])
def duel_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    
    args = message.text.split()
    
    if len(args) < 4:
        bot.send_message(message.chat.id, "❌ Использование: /duel @username ставка игра")
        return
    
    target = args[1].replace('@', '')
    try:
        bet = parse_bet(args[2])
        game = args[3]
        
        success, msg = create_duel(user_id, target, bet, game)
        bot.send_message(message.chat.id, msg)
    except:
        bot.send_message(message.chat.id, "❌ Неверный формат")

@bot.message_handler(commands=['duel_accept'])
def duel_accept_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    
    args = message.text.split()
    
    if len(args) != 2:
        bot.send_message(message.chat.id, "❌ Использование: /duel_accept ID")
        return
    
    success, msg = accept_duel(user_id, args[1])
    bot.send_message(message.chat.id, msg)

@bot.message_handler(commands=['duel_decline'])
def duel_decline_command(message):
    user_id = str(message.from_user.id)
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены.")
        return
    
    args = message.text.split()
    
    if len(args) != 2:
        bot.send_message(message.chat.id, "❌ Использование: /duel_decline ID")
        return
    
    success, msg = decline_duel(user_id, args[1])
    bot.send_message(message.chat.id, msg)

@bot.message_handler(commands=['promo'])
def promo_command(message):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if is_banned(user_id):
        bot.send_message(message.chat.id, "⛔ Вы забанены и не можете использовать промокоды.")
        return
    
    try:
        parts = message.text.split()
        if len(parts) != 2:
            bot.send_message(message.chat.id, "❌ Использование: /promo код")
            return
        
        code = parts[1].upper()
        if code not in promocodes:
            bot.send_message(message.chat.id, "❌ Промокод не найден.")
            return
        
        if code in user.get('used_promos', []):
            bot.send_message(message.chat.id, "❌ Вы уже активировали этот промокод ранее.")
            return
        
        promo = promocodes[code]
        user['balance'] += promo['amount']
        
        if 'used_promos' not in user:
            user['used_promos'] = []
        user['used_promos'].append(code)
        
        del promocodes[code]
        
        save_data()
        
        bot.send_message(message.chat.id, 
                        f"🎁✅ Промокод активирован! Вы получили {promo['amount']} кредиксов.\n"
                        f"💰 Новый баланс: {user['balance']}")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

# Админские команды
@bot.message_handler(commands=['admin'])
def admin_login(message):
    user_id = str(message.from_user.id)
    args = message.text.split()
    if len(args) != 2:
        bot.send_message(message.chat.id, "❌ Использование: /admin пароль")
        return
    if args[1] == ADMIN_PASSWORD:
        admin_users.add(user_id)
        bot.send_message(message.chat.id, 
                        "🔑✅ Вы вошли в режим администратора!\n\n"
                        "📋 Доступные команды:\n"
                        "➕ /addbalance @username сумма — начислить валюту\n"
                        "🚫 /ban @username — забанить игрока\n"
                        "✅ /unban @username — разбанить\n"
                        "🎟 /createpromo сумма [лимит] — создать промокод\n"
                        "🎉 /event_start — запустить ивент\n"
                        "🎉 /event_stop — остановить ивент\n"
                        "📊 /adminstats — статистика бота\n"
                        "🚪 /admin_exit — выйти из админ-режима")
    else:
        bot.send_message(message.chat.id, "🔑❌ Неверный пароль!")

@bot.message_handler(commands=['admin_exit'])
def admin_exit(message):
    user_id = str(message.from_user.id)
    if user_id in admin_users:
        admin_users.remove(user_id)
        bot.send_message(message.chat.id, "👋 Вы вышли из режима администратора.")
    else:
        bot.send_message(message.chat.id, "❌ Вы не в режиме администратора.")

@bot.message_handler(commands=['addbalance'])
def add_balance(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 3:
            bot.send_message(message.chat.id, "❌ Использование: /addbalance @username сумма")
            return
        target_username = parts[1].replace('@', '').lower()
        amount = parse_bet(parts[2])
        if amount is None or amount <= 0:
            bot.send_message(message.chat.id, "❌ Сумма должна быть положительной (можно использовать к и кк).")
            return
        target_user = username_cache.get(target_username)
        if not target_user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден.")
            return
        users[target_user]['balance'] += amount
        save_data()
        bot.send_message(message.chat.id, f"➕✅ Пользователю @{target_username} начислено {amount} кредиксов.")
        try:
            bot.send_message(int(target_user), f"💰 Вам начислено {amount} кредиксов администратором.")
        except:
            pass
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(commands=['ban'])
def ban_user(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 2:
            bot.send_message(message.chat.id, "❌ Использование: /ban @username")
            return
        target_username = parts[1].replace('@', '').lower()
        target_user = username_cache.get(target_username)
        if not target_user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден.")
            return
        if target_user == user_id:
            bot.send_message(message.chat.id, "❌ Нельзя забанить самого себя.")
            return
        users[target_user]['banned'] = True
        save_data()
        bot.send_message(message.chat.id, f"🔨✅ Пользователь @{target_username} забанен.")
        try:
            bot.send_message(int(target_user), "⛔ Вы были забанены администратором.")
        except:
            pass
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(commands=['unban'])
def unban_user(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 2:
            bot.send_message(message.chat.id, "❌ Использование: /unban @username")
            return
        target_username = parts[1].replace('@', '').lower()
        target_user = username_cache.get(target_username)
        if not target_user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден.")
            return
        users[target_user]['banned'] = False
        save_data()
        bot.send_message(message.chat.id, f"✅ Пользователь @{target_username} разбанен.")
        try:
            bot.send_message(int(target_user), "✅ Вы были разбанены администратором.")
        except:
            pass
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(commands=['createpromo'])
def create_promo(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    try:
        parts = message.text.split()
        if len(parts) != 2:
            bot.send_message(message.chat.id, "❌ Использование: /createpromo сумма")
            return
        amount = parse_bet(parts[1])
        if amount is None or amount <= 0:
            bot.send_message(message.chat.id, "❌ Сумма должна быть положительной (можно использовать к и кк).")
            return
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        while code in promocodes:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        promocodes[code] = {
            'amount': amount,
            'created_by': user_id
        }
        save_data()
        bot.send_message(message.chat.id, 
                        f"🎟✅ Промокод создан!\n"
                        f"🔑 Код: `{code}`\n"
                        f"💰 Сумма: {amount} кредиксов",
                        parse_mode='Markdown')
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(commands=['event_start'])
def event_start(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    
    global RELEASE_EVENT
    RELEASE_EVENT['active'] = True
    RELEASE_EVENT['start_time'] = time.time()
    RELEASE_EVENT['end_time'] = time.time() + 7 * 24 * 60 * 60
    
    # Добавляем ивентового бобра в маркет, если его ещё нет
    if 'event_beaver' not in BEAVERS_DATA:
        BEAVERS_DATA['event_beaver'] = RELEASE_EVENT['special_shop']['event_beaver']
    
    save_data()
    
    bot.send_message(message.chat.id, 
                    "🎉 **Ивент запущен!**\n\n"
                    f"✨ Множитель: x{RELEASE_EVENT['multiplier']}\n"
                    f"📋 Бонус заданий: x{RELEASE_EVENT['bonus_quest_reward']}\n"
                    f"🦫 Ивентовый бобёр в маркете!\n"
                    f"⏱ Длительность: 7 дней",
                    parse_mode='Markdown')

@bot.message_handler(commands=['event_stop'])
def event_stop(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    
    global RELEASE_EVENT
    RELEASE_EVENT['active'] = False
    
    bot.send_message(message.chat.id, "⏹ **Ивент остановлен**", parse_mode='Markdown')

@bot.message_handler(commands=['adminstats'])
def admin_stats(message):
    user_id = str(message.from_user.id)
    if not is_admin(user_id):
        bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
        return
    
    total_users = len(users)
    total_balance = sum(u['balance'] for u in users.values())
    total_bank = sum(u.get('bank', {}).get('balance', 0) for u in users.values())
    banned_count = sum(1 for u in users.values() if u.get('banned', False))
    total_promos = len(promocodes)
    
    total_beavers_sold = sum(b['sold'] for b in BEAVERS_DATA.values())
    total_beavers_revenue = sum(b['sold'] * b['price'] for b in BEAVERS_DATA.values())
    
    total_achievements = sum(len(ua) for ua in user_achievements.values())
    jackpot_amount = jackpot['total']
    total_duels = len(duels)
    
    total_quests_completed = sum(u.get('quests_completed', 0) for u in users.values())
    
    stats = (
        f"📊 **Статистика бота**\n\n"
        f"👥 Всего пользователей: {total_users}\n"
        f"💰 Общий баланс: {total_balance} кредиксов\n"
        f"🏦 Общий банк: {total_bank} кредиксов\n"
        f"⛔ Забанено: {banned_count}\n"
        f"🎟 Активных промокодов: {total_promos}\n\n"
        f"🏆 Достижений получено: {total_achievements}\n"
        f"📋 Заданий выполнено: {total_quests_completed}\n"
        f"💰 Текущий джекпот: {jackpot_amount}\n"
        f"⚔️ Дуэлей: {total_duels}\n\n"
        f"🦫 **Маркет бобров**\n"
        f"📦 Продано бобров: {total_beavers_sold}\n"
        f"💵 Выручка: {total_beavers_revenue} кредиксов\n\n"
        f"🎉 **Ивент**\n"
        f"Активен: {'✅' if RELEASE_EVENT['active'] else '❌'}\n"
        f"Участников ивента: {len(event_data['participants'])}"
    )
    bot.send_message(message.chat.id, stats, parse_mode='Markdown')

# ====================== ОБРАБОТКА СООБЩЕНИЙ ======================
@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    user_id = str(message.from_user.id)
    
    if is_banned(user_id):
        return
    
    user = get_user(user_id)
    text = message.text.strip()
    
    if message.from_user.username:
        update_username_cache(message.from_user.id, message.from_user.username)
    
    user['games_played'] = user.get('games_played', 0) + 1
    check_achievements(user_id)
    
    if user.get('game'):
        if user['game'].get('stage') == 'waiting_bet':
            try:
                bet = parse_bet(text)
                if bet is None:
                    bot.send_message(message.chat.id, "❌ Введите число (можно использовать к и кк, например: 100к, 5кк)")
                    return
                game_type = user['game']['type']
                
                if game_type == 'tower':
                    mines = user['game'].get('mines', 1)
                    start_tower_game(message, bet, mines)
                elif game_type == 'mines':
                    start_mines_game(message, bet)
                elif game_type == 'color':
                    color = user['game'].get('color')
                    start_color_game(message, bet, color)
                elif game_type == 'random_x':
                    mult = user['game'].get('mult', 2)
                    start_random_x_game(message, bet, mult)
                elif game_type == 'russian_roulette':
                    start_russian_roulette_game(message, bet)
                elif game_type == 'blackjack':
                    start_blackjack_game(message, bet)
                elif game_type == 'crash':
                    start_crash_game(message, bet)
                elif game_type == 'slots':
                    start_slots_game(message, bet)
                elif game_type == 'jackpot':
                    start_jackpot_game(message, bet)
                elif game_type == 'dice':
                    dice_type = user['game'].get('dice_type')
                    dice_choice = user['game'].get('dice_choice')
                    start_dice_game(message, bet, dice_type, dice_choice)
                elif game_type == 'roulette':
                    bet_type = user['game'].get('roulette_type')
                    bet_value = user['game'].get('roulette_value')
                    start_roulette_game(message, bet, bet_type, bet_value)
            except ValueError:
                bot.send_message(message.chat.id, "❌ Введите число")
        elif user['game'].get('type') == 'bank' and user['game'].get('stage') in ['deposit', 'withdraw']:
            try:
                amount = parse_bet(text)
                if amount is None:
                    bot.send_message(message.chat.id, "❌ Введите число (можно использовать к и кк)")
                    return
                action = user['game']['stage']
                if action == 'deposit':
                    if amount > user['balance']:
                        bot.send_message(message.chat.id, f"❌ Недостаточно средств. Твой баланс: {user['balance']}.")
                        return
                    user['balance'] -= amount
                    user['bank']['balance'] += amount
                    add_bank_history(user_id, f"📥 Пополнение +{amount}")
                    bot.send_message(message.chat.id, f"✅ Ты положил {amount} кредиксов на депозит.")
                elif action == 'withdraw':
                    bank_bal = user['bank']['balance']
                    if amount > bank_bal:
                        bot.send_message(message.chat.id, f"❌ Недостаточно средств на депозите. Доступно: {bank_bal}.")
                        return
                    user['bank']['balance'] -= amount
                    user['balance'] += amount
                    add_bank_history(user_id, f"📤 Снятие -{amount}")
                    bot.send_message(message.chat.id, f"✅ Ты снял {amount} кредиксов с депозита.")
                
                save_data()
                apply_bank_interest(user_id)
                show_bank_menu(message.chat.id, user_id)
                user['game'] = None
                save_data()
            except ValueError:
                bot.send_message(message.chat.id, "❌ Введите число.")
        return
    
    lower_text = text.lower()
    
    if text.startswith('/'):
        return
    
    menu_buttons = [
        '🏰 Башня', '💣 Мины', '🎰 Джекпот', '⚫️⚪️ Фишки',
        '🎲 X2/X3/X5', '🔫 Русская рулетка', '🃏 Очко (21)', '🚀 Краш',
        '🎰 Слоты', '🎲 Кости', '🎰 РУЛЕТКА', '💰 Баланс',
        '👥 Рефералы', '🏆 Топ', '🏦 Банк', '🦫 Маркет',
        '💼 Бизнес', '👥 Клан', '⚔️ Дуэли', '🏆 Достижения',
        '📱 Профиль', '💎 Бонус', '📋 Задания', '🎉 Ивент'
    ]
    
    if text in menu_buttons:
        process_menu_button(message, text)
        return
    
    if lower_text in ['б', 'б/баланс', 'б баланс', '/balance', 'баланс']:
        user = get_user(user_id)
        bot.send_message(message.chat.id, 
                        f"💸 Ваш баланс: {user['balance']} кредиксов 💫\n"
                        f"🎰 Проиграно кредиксов: {user.get('total_lost', 0)} 👾")
    elif lower_text in ['реф', 'рефералы']:
        show_ref_info(user_id, message.chat.id)
    elif lower_text == 'топ':
        show_top(message.chat.id)
    elif lower_text.startswith('башня '):
        try:
            parts = text.split()
            if len(parts) == 2:
                bet = parse_bet(parts[1])
                if bet is None:
                    bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                    return
                user['game'] = {'type': 'tower', 'stage': 'waiting_bet', 'mines': 1}
            elif len(parts) == 3:
                bet = parse_bet(parts[1])
                mines = int(parts[2])
                if bet is None:
                    bot.send_message(message.chat.id, "❌ Неверный формат ставки.")
                    return
                if mines < 1 or mines > 3:
                    bot.send_message(message.chat.id, "❌ Количество мин должно быть от 1 до 3")
                    return
                user['game'] = {'type': 'tower', 'stage': 'waiting_bet', 'mines': mines}
            else:
                bot.send_message(message.chat.id, "❌ Использование: башня [сумма] [количество мин (1-3)]")
                return
            save_data()
            set_game_timer(user_id)
            start_tower_game(message, bet, user['game']['mines'])
        except:
            bot.send_message(message.chat.id, "❌ Пример: башня 1000 или башня 1000 2")
    elif lower_text.startswith('мины '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                return
            start_mines_game(message, bet)
        except:
            bot.send_message(message.chat.id, "❌ Пример: мины 1000 или мины 100к")
    elif lower_text.startswith('джекпот '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                return
            start_jackpot_game(message, bet)
        except:
            bot.send_message(message.chat.id, "❌ Пример: джекпот 1000 или джекпот 100к")
    elif lower_text.startswith('фишки '):
        try:
            parts = text.split()
            if len(parts) != 3:
                bot.send_message(message.chat.id, "❌ Использование: фишки [сумма] [black/white]")
                return
            bet = parse_bet(parts[1])
            color = parts[2].lower()
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки.")
                return
            if color not in ['black', 'white']:
                bot.send_message(message.chat.id, "❌ Выбери: black (⚫️) или white (⚪️)")
                return
            start_color_game(message, bet, color)
        except:
            bot.send_message(message.chat.id, "❌ Пример: фишки 1000 black")
    elif lower_text.startswith('x2 '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки.")
                return
            start_random_x_game(message, bet, 2)
        except:
            bot.send_message(message.chat.id, "❌ Пример: x2 1000")
    elif lower_text.startswith('x3 '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки.")
                return
            start_random_x_game(message, bet, 3)
        except:
            bot.send_message(message.chat.id, "❌ Пример: x3 1000")
    elif lower_text.startswith('x5 '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки.")
                return
            start_random_x_game(message, bet, 5)
        except:
            bot.send_message(message.chat.id, "❌ Пример: x5 1000")
    elif lower_text.startswith('рулетка '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                return
            user['game'] = {'type': 'roulette', 'stage': 'waiting_bet'}
            save_data()
            set_game_timer(user_id)
            markup = get_roulette_bet_keyboard()
            bot.send_message(message.chat.id, 
                            f"🎰 **Рулетка**\n\n"
                            f"💰 Ставка: {bet} кредиксов\n"
                            f"🎯 Выбери тип ставки:",
                            reply_markup=markup,
                            parse_mode='Markdown')
        except:
            bot.send_message(message.chat.id, "❌ Пример: рулетка 1000")
    elif lower_text.startswith('краш '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                return
            start_crash_game(message, bet)
        except:
            bot.send_message(message.chat.id, "❌ Пример: краш 1000, краш 100к, краш 5кк")
    elif lower_text.startswith('слоты '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                return
            start_slots_game(message, bet)
        except:
            bot.send_message(message.chat.id, "❌ Пример: слоты 1000")
    elif lower_text.startswith('очко '):
        try:
            bet = parse_bet(text.split()[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки. Используй число, 100к или 5кк")
                return
            start_blackjack_game(message, bet)
        except:
            bot.send_message(message.chat.id, "❌ Пример: очко 1000")
    elif lower_text.startswith('кости '):
        try:
            parts = text.split()
            if len(parts) < 3:
                bot.send_message(message.chat.id, "❌ Использование: кости [сумма] [тип] [значение]")
                return
            bet = parse_bet(parts[1])
            if bet is None:
                bot.send_message(message.chat.id, "❌ Неверный формат ставки.")
                return
            dice_type = parts[2].lower()
            if dice_type == 'число':
                if len(parts) != 4:
                    bot.send_message(message.chat.id, "❌ Для типа 'число' нужно указать число от 2 до 12")
                    return
                dice_choice = int(parts[3])
                if dice_choice < 2 or dice_choice > 12:
                    bot.send_message(message.chat.id, "❌ Число должно быть от 2 до 12")
                    return
                start_dice_game(message, bet, 'number', dice_choice)
            elif dice_type == 'чет':
                start_dice_game(message, bet, 'even_odd', 'even')
            elif dice_type == 'нечет':
                start_dice_game(message, bet, 'even_odd', 'odd')
            elif dice_type == 'больше':
                start_dice_game(message, bet, 'range', 'over7')
            elif dice_type == 'меньше':
                start_dice_game(message, bet, 'range', 'under7')
            else:
                bot.send_message(message.chat.id, "❌ Тип ставки: число, чет, нечет, больше, меньше")
        except:
            bot.send_message(message.chat.id, "❌ Пример: кости 1000 число 7")

def process_menu_button(message, button_text):
    user_id = str(message.from_user.id)
    user = get_user(user_id)
    
    if user['balance'] <= 0 and button_text not in ['💰 Баланс', '👥 Рефералы', '🏆 Топ', '💎 Бонус', '🏆 Достижения', '📱 Профиль', '📋 Задания', '🎉 Ивент']:
        bot.send_message(message.chat.id, "❌ У тебя нет средств для игры. Пополни баланс или пригласи друзей.")
        return
    
    if button_text == '🏰 Башня':
        bot.send_message(message.chat.id, 
                        "🏰 Введи ставку и количество мин (1-3) через пробел:\n"
                        "Например: `1000` (1 мина) или `1000 2` (2 мины)\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'tower', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '💣 Мины':
        bot.send_message(message.chat.id, 
                        "💣 Введи ставку:\n"
                        "Например: `1000` или `100к`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'mines', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🎰 Джекпот':
        bot.send_message(message.chat.id, 
                        "🎰 Введи ставку:\n"
                        "Например: `1000` или `100к`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'jackpot', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '⚫️⚪️ Фишки':
        bot.send_message(message.chat.id, 
                        "⚫️⚪️ Введи ставку и цвет через пробел:\n"
                        "Например: `1000 black` или `1000 white`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'color', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🎲 X2/X3/X5':
        bot.send_message(message.chat.id, 
                        "🎲 Введи ставку и множитель через пробел:\n"
                        "Например: `1000 x2`, `1000 x3`, `1000 x5`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'random_x', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🔫 Русская рулетка':
        bot.send_message(message.chat.id, 
                        "🔫 Введи ставку:\n"
                        "Например: `1000` или `100к`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'russian_roulette', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🃏 Очко (21)':
        bot.send_message(message.chat.id, 
                        "🃏 Введи ставку:\n"
                        "Например: `1000` или `100к`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'blackjack', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🚀 Краш':
        bot.send_message(message.chat.id, 
                        "🚀 Введи ставку:\n"
                        "Например: `1000`, `100к`, `5кк`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'crash', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🎰 Слоты':
        bot.send_message(message.chat.id, 
                        "🎰 Введи ставку:\n"
                        "Например: `1000` или `100к`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'slots', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🎲 Кости':
        bot.send_message(message.chat.id, 
                        "🎲 Введи ставку и тип ставки через пробел:\n"
                        "Типы: число [2-12], чет, нечет, больше, меньше\n"
                        "Например: `1000 число 7`, `1000 чет`, `1000 больше`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'dice', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '🎰 РУЛЕТКА':
        bot.send_message(message.chat.id, 
                        "🎰 Введи ставку:\n"
                        "Например: `1000` или `100к`\n"
                        "🚫 Для отмены введите /cancel")
        user['game'] = {'type': 'roulette', 'stage': 'waiting_bet'}
        save_data()
        set_game_timer(user_id)
    elif button_text == '💰 Баланс':
        bot.send_message(message.chat.id, 
                        f"💸 Ваш баланс: {user['balance']} кредиксов 💫\n"
                        f"🎰 Проиграно кредиксов: {user.get('total_lost', 0)} 👾")
    elif button_text == '👥 Рефералы':
        show_ref_info(user_id, message.chat.id)
    elif button_text == '🏆 Топ':
        show_top(message.chat.id)
    elif button_text == '🏦 Банк':
        apply_bank_interest(user_id)
        show_bank_menu(message.chat.id, user_id)
    elif button_text == '🦫 Маркет':
        show_market_menu(message.chat.id, user_id)
    elif button_text == '💼 Бизнес':
        show_business_menu(message.chat.id, user_id)
    elif button_text == '👥 Клан':
        show_clan_menu(message.chat.id, user_id)
    elif button_text == '⚔️ Дуэли':
        bot.send_message(message.chat.id, 
                        "⚔️ **Дуэли**\n\n"
                        "Создать дуэль: /duel @username ставка игра\n"
                        "Игры: tower, mines, jackpot, crash, blackjack, roulette",
                        parse_mode='Markdown')
    elif button_text == '🏆 Достижения':
        achievements_command(message)
    elif button_text == '📱 Профиль':
        show_profile(message.chat.id, user_id)
    elif button_text == '💎 Бонус':
        success, msg = claim_daily_bonus(user_id)
        bot.send_message(message.chat.id, msg)
    elif button_text == '📋 Задания':
        show_quests(message.chat.id, user_id)
    elif button_text == '🎉 Ивент':
        show_event_menu(message.chat.id, user_id)

# ====================== ОБРАБОТКА КНОПОК ======================
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = str(call.from_user.id)
    
    if is_banned(user_id):
        bot.answer_callback_query(call.id, "⛔ Вы забанены!")
        return
    
    user = get_user(user_id)
    data = call.data
    
    # Задания
    if data.startswith('quest_claim_'):
        quest_id = data.replace('quest_claim_', '')
        success, msg = claim_quest_reward(user_id, quest_id)
        bot.answer_callback_query(call.id, msg)
        if success:
            show_quests(call.message.chat.id, user_id)
            bot.delete_message(call.message.chat.id, call.message.message_id)
    
    elif data.startswith('quest_info_'):
        bot.answer_callback_query(call.id, "Задание уже выполнено и награда получена")
    
    # Ивент
    elif data == 'event_stats':
        if user_id in event_data['participants']:
            stats = event_data['participants'][user_id]
            text = (
                f"📊 **Твоя статистика ивента**\n\n"
                f"🎮 Сыграно игр: {stats['games_played']}\n"
                f"🏆 Побед: {stats['wins']}\n"
                f"💰 Выиграно: {stats['total_won']} кредиксов\n"
                f"⭐️ Очков ивента: {stats['points']}"
            )
        else:
            text = "📊 Ты пока не участвовал в ивенте. Сыграй в любую игру!"
        
        bot.send_message(call.message.chat.id, text, parse_mode='Markdown')
        bot.answer_callback_query(call.id)
    
    elif data == 'event_prizes':
        text = (
            "🎁 **Призы ивента**\n\n"
            "🥇 1 место: 500,000 кредиксов + 🦫 Ивентовый бобёр\n"
            "🥈 2 место: 300,000 кредиксов\n"
            "🥉 3 место: 200,000 кредиксов\n"
            "4-10 место: 50,000 кредиксов\n\n"
            "Итоги будут подведены после завершения ивента!"
        )
        bot.send_message(call.message.chat.id, text, parse_mode='Markdown')
        bot.answer_callback_query(call.id)
    
    # Мины
    elif data.startswith('mines_count_'):
        mines = int(data.split('_')[2])
        game = user.get('game')
        if game and game['type'] == 'mines' and game['stage'] == 'choosing_mines_count':
            cells = list(range(1, 26))
            random.shuffle(cells)
            mine_positions = set(cells[:mines])
            game['mines'] = list(mine_positions)
            game['opened'] = []
            game['stage'] = 'playing_mines'
            save_data()
            show_mines_field(call.message.chat.id, game)
            bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
    
    elif data.startswith('mines_cell_'):
        cell = int(data.split('_')[2])
        game = user.get('game')
        if game and game['type'] == 'mines' and game['stage'] == 'playing_mines':
            if cell in game['opened']:
                bot.answer_callback_query(call.id, "❌ Ячейка уже открыта")
                return
            
            if cell in game['mines']:
                bot.edit_message_text(
                    f"💥 Ты наступил на мину! Ты проиграл {game['bet']} кредиксов.\n💰 Баланс: {user['balance']}",
                    call.message.chat.id,
                    call.message.message_id
                )
                user['total_losses'] = user.get('total_losses', 0) + 1
                user['win_streak'] = 0
                user['total_lost'] = user.get('total_lost', 0) + game['bet']
                clear_game(user_id)
                save_data()
                bot.answer_callback_query(call.id, "💥 Ты проиграл!")
            else:
                game['opened'].append(cell)
                save_data()
                
                mines_count = len(game['mines'])
                opened_count = len(game['opened'])
                safe_count = 25 - mines_count
                
                if opened_count == safe_count:
                    current_mult = MINES_MULTIPLIERS[mines_count][safe_count]
                    win = int(game['bet'] * current_mult)
                    user['balance'] += win
                    
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                    
                    save_data()
                    bot.edit_message_text(
                        f"🎉 Ты открыл все безопасные ячейки!\n"
                        f"Множитель: x{current_mult:.2f}\n"
                        f"💰 Ты выиграл {win} кредиксов!\n"
                        f"💰 Новый баланс: {user['balance']}",
                        call.message.chat.id,
                        call.message.message_id
                    )
                    clear_game(user_id)
                    bot.answer_callback_query(call.id, "🎉 Ты выиграл!")
                else:
                    show_mines_field(call.message.chat.id, game)
                    bot.delete_message(call.message.chat.id, call.message.message_id)
                    bot.answer_callback_query(call.id, "✅ Ячейка безопасна!")
    
    elif data == 'mines_take':
        game = user.get('game')
        if game and game['type'] == 'mines' and game['stage'] == 'playing_mines':
            mines_count = len(game['mines'])
            opened_count = len(game['opened'])
            
            if opened_count == 0:
                bot.answer_callback_query(call.id, "❌ Ты ещё не открыл ни одной ячейки!")
                return
            
            if opened_count in MINES_MULTIPLIERS[mines_count]:
                current_mult = MINES_MULTIPLIERS[mines_count][opened_count]
            else:
                max_opened = max(MINES_MULTIPLIERS[mines_count].keys())
                current_mult = MINES_MULTIPLIERS[mines_count][max_opened]
            
            win = int(game['bet'] * current_mult)
            user['balance'] += win
            
            user['total_wins'] = user.get('total_wins', 0) + 1
            user['win_streak'] = user.get('win_streak', 0) + 1
            user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
            
            save_data()
            bot.edit_message_text(
                f"✅ Ты забрал выигрыш!\n"
                f"Множитель: x{current_mult:.2f}\n"
                f"💰 Ты выиграл {win} кредиксов!\n"
                f"💰 Новый баланс: {user['balance']}",
                call.message.chat.id,
                call.message.message_id
            )
            clear_game(user_id)
            bot.answer_callback_query(call.id, f"🎉 Ты выиграл {win}!")
    
    # Башня
    elif data.startswith('tower_cell_'):
        cell = int(data.split('_')[2])
        game = user.get('game')
        if game and game['type'] == 'tower' and game['stage'] == 'playing_tower':
            if cell in game['opened']:
                bot.answer_callback_query(call.id, "📦 Ячейка уже открыта")
                return
            if cell in game['mines']:
                bot.edit_message_text(
                    f"💥 Ты открыл мину! Ты проиграл {game['bet']} кредиксов.\n💰 Баланс: {user['balance']}",
                    call.message.chat.id,
                    call.message.message_id
                )
                user['total_losses'] = user.get('total_losses', 0) + 1
                user['win_streak'] = 0
                user['total_lost'] = user.get('total_lost', 0) + game['bet']
                clear_game(user_id)
                save_data()
                bot.answer_callback_query(call.id, "💥 Ты проиграл!")
            else:
                game['opened'].append(cell)
                game['steps'] += 1
                current_mult = TOWER_MULTIPLIERS[game['steps']]
                current_win = int(game['bet'] * current_mult)

                if len(game['opened']) == len(game['safe']):
                    user['balance'] += current_win
                    
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                    user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                    
                    save_data()
                    bot.edit_message_text(
                        f"🎉 Ты открыл все безопасные ячейки!\n💰 Твой выигрыш: {current_win} кредиксов (x{current_mult})\n💰 Новый баланс: {user['balance']}",
                        call.message.chat.id,
                        call.message.message_id
                    )
                    clear_game(user_id)
                    bot.answer_callback_query(call.id, "🎉 Ты выиграл!")
                else:
                    markup = types.InlineKeyboardMarkup(row_width=2)
                    markup.add(
                        types.InlineKeyboardButton("✅ Забрать", callback_data="tower_take"),
                        types.InlineKeyboardButton("🔄 Продолжить", callback_data="tower_continue")
                    )
                    bot.edit_message_text(
                        f"✅ Ячейка {cell} безопасна!\n📦 Ты открыл {game['steps']} из 5 ячеек.\n"
                        f"📈 Текущий множитель: x{current_mult}\n"
                        f"💰 Если остановишься, получишь {current_win} кредиксов.",
                        call.message.chat.id,
                        call.message.message_id,
                        reply_markup=markup
                    )
                    save_data()
                    bot.answer_callback_query(call.id)
    
    elif data == 'tower_take':
        game = user.get('game')
        if game and game['type'] == 'tower' and game['stage'] == 'playing_tower':
            steps = game['steps']
            if steps == 0:
                bot.answer_callback_query(call.id, "📦 Ты ещё не открыл ни одной ячейки.")
                return
            current_mult = TOWER_MULTIPLIERS[steps]
            win = int(game['bet'] * current_mult)
            user['balance'] += win
            
            user['total_wins'] = user.get('total_wins', 0) + 1
            user['win_streak'] = user.get('win_streak', 0) + 1
            user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
            
            save_data()
            bot.edit_message_text(
                f"✅ Ты забрал выигрыш: {win} кредиксов (x{current_mult})\n💰 Новый баланс: {user['balance']}",
                call.message.chat.id,
                call.message.message_id
            )
            clear_game(user_id)
            bot.answer_callback_query(call.id)
    
    elif data == 'tower_continue':
        game = user.get('game')
        if game and game['type'] == 'tower' and game['stage'] == 'playing_tower':
            bot.delete_message(call.message.chat.id, call.message.message_id)
            show_tower_field(call.message.chat.id, game)
            bot.answer_callback_query(call.id)
    
    # Краш
    elif data == 'crash_take':
        crash_take_win(user_id, call)
    
    # 21 (Очко)
    elif data in ['21_hit', '21_stand']:
        game = user.get('game')
        if game and game['type'] == 'blackjack' and game['stage'] == 'playing_21':
            bet = game['bet']
            player_hand = game['player_hand']
            dealer_hand = game['dealer_hand']
            
            if data == '21_hit':
                new_card = get_card()
                player_hand.append(new_card)
                player_sum = calc_hand(player_hand)
                dealer_visible = dealer_hand[0]
                
                if player_sum > 21:
                    user['total_losses'] = user.get('total_losses', 0) + 1
                    user['win_streak'] = 0
                    user['total_lost'] = user.get('total_lost', 0) + bet
                    clear_game(user_id)
                    save_data()
                    bot.edit_message_text(
                        f"❌ Перебор! Ты набрал {player_sum}. Ты проиграл {bet} кредиксов.\n💰 Баланс: {user['balance']}",
                        call.message.chat.id,
                        call.message.message_id
                    )
                    bot.answer_callback_query(call.id, "💥 Перебор!")
                    return
                else:
                    game['player_hand'] = player_hand
                    save_data()
                    markup = types.InlineKeyboardMarkup(row_width=2)
                    markup.add(
                        types.InlineKeyboardButton("🎴 Ещё", callback_data="21_hit"),
                        types.InlineKeyboardButton("🛑 Хватит", callback_data="21_stand")
                    )
                    msg = (f"🃏 **Очко (21)**\n\n"
                           f"💰 Ставка: {bet} кредиксов\n"
                           f"👤 Твои карты: {hand_to_str(player_hand)} = **{player_sum}**\n"
                           f"🤵 Карта дилера: {dealer_visible}\n\n"
                           f"Выбери действие:")
                    bot.edit_message_text(msg, call.message.chat.id, call.message.message_id,
                                         reply_markup=markup, parse_mode='Markdown')
                    bot.answer_callback_query(call.id)
                    return
            
            elif data == '21_stand':
                dealer_sum = calc_hand(dealer_hand)
                while dealer_sum < 17:
                    dealer_hand.append(get_card())
                    dealer_sum = calc_hand(dealer_hand)
                
                player_sum = calc_hand(player_hand)
                
                if dealer_sum > 21:
                    win = int(bet * BLACKJACK_MULTIPLIER)
                    user['balance'] += win
                    result_text = (f"🎉 Дилер перебрал! Ты выиграл {win} кредиксов (x{BLACKJACK_MULTIPLIER})!\n"
                                   f"💰 Новый баланс: {user['balance']}")
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                elif player_sum > dealer_sum:
                    win = int(bet * BLACKJACK_MULTIPLIER)
                    user['balance'] += win
                    result_text = (f"🎉 Ты набрал больше дилера! Ты выиграл {win} кредиксов (x{BLACKJACK_MULTIPLIER})!\n"
                                   f"💰 Новый баланс: {user['balance']}")
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                elif player_sum < dealer_sum:
                    result_text = f"❌ Дилер набрал больше. Ты проиграл {bet} кредиксов.\n💰 Баланс: {user['balance']}"
                    user['total_losses'] = user.get('total_losses', 0) + 1
                    user['win_streak'] = 0
                    user['total_lost'] = user.get('total_lost', 0) + bet
                else:
                    user['balance'] += bet
                    result_text = f"🤝 Ничья! Ставка возвращена.\n💰 Баланс: {user['balance']}"
                
                user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                save_data()
                dealer_cards_str = hand_to_str(dealer_hand)
                msg = (f"🃏 **Очко (21)**\n\n"
                       f"👤 Твои карты: {hand_to_str(player_hand)} = **{player_sum}**\n"
                       f"🤵 Карты дилера: {dealer_cards_str} = **{dealer_sum}**\n\n"
                       f"{result_text}")
                bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
                
                clear_game(user_id)
                bot.answer_callback_query(call.id)
    
    # Рулетка
    elif data.startswith('roulette_type_'):
        game = user.get('game')
        if game and game['type'] == 'roulette' and game.get('stage') == 'waiting_bet':
            bet = game['bet']
            bet_type = data.replace('roulette_type_', '')
            
            if bet_type in ['red', 'black', 'zero']:
                number, color = roulette_spin()
                
                if bet_type == 'red':
                    win, mult = roulette_result(bet, 'color', 'red', number, color)
                elif bet_type == 'black':
                    win, mult = roulette_result(bet, 'color', 'black', number, color)
                else:
                    win, mult = roulette_result(bet, 'straight', 0, number, color)
                
                if win > 0:
                    win = int(win * get_event_multiplier())
                    user['balance'] += win
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                    update_quest_progress(user_id, 'win', 1)
                    update_quest_progress(user_id, 'earn', win // 1000)
                    update_event_stats(user_id, 'roulette', win)
                    
                    result_text = f"🎉 Выпало {number} {get_color_emoji(color)}! Ты выиграл {win} кредиксов"
                    if mult > 0:
                        result_text += f" (x{mult})"
                else:
                    result_text = f"❌ Выпало {number} {get_color_emoji(color)}. Ты проиграл {bet} кредиксов."
                    user['total_losses'] = user.get('total_losses', 0) + 1
                    user['win_streak'] = 0
                    user['total_lost'] = user.get('total_lost', 0) + bet
                    update_event_stats(user_id, 'roulette', 0)
                
                user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                save_data()
                
                result_text += f"\n💰 Новый баланс: {user['balance']}"
                
                bot.edit_message_text(result_text, call.message.chat.id, call.message.message_id)
                clear_game(user_id)
                bot.answer_callback_query(call.id)
            
            elif bet_type in ['even', 'odd']:
                number, color = roulette_spin()
                win, mult = roulette_result(bet, 'even_odd', bet_type, number, color)
                
                if win > 0:
                    win = int(win * get_event_multiplier())
                    user['balance'] += win
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                    update_quest_progress(user_id, 'win', 1)
                    update_quest_progress(user_id, 'earn', win // 1000)
                    update_event_stats(user_id, 'roulette', win)
                    
                    result_text = f"🎉 Выпало {number} {get_color_emoji(color)}! Ты выиграл {win} кредиксов (x{mult})"
                else:
                    result_text = f"❌ Выпало {number} {get_color_emoji(color)}. Ты проиграл {bet} кредиксов."
                    user['total_losses'] = user.get('total_losses', 0) + 1
                    user['win_streak'] = 0
                    user['total_lost'] = user.get('total_lost', 0) + bet
                    update_event_stats(user_id, 'roulette', 0)
                
                user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                save_data()
                
                result_text += f"\n💰 Новый баланс: {user['balance']}"
                bot.edit_message_text(result_text, call.message.chat.id, call.message.message_id)
                clear_game(user_id)
                bot.answer_callback_query(call.id)
            
            elif bet_type in ['1-18', '19-36']:
                number, color = roulette_spin()
                win, mult = roulette_result(bet, 'range', bet_type, number, color)
                
                if win > 0:
                    win = int(win * get_event_multiplier())
                    user['balance'] += win
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                    update_quest_progress(user_id, 'win', 1)
                    update_quest_progress(user_id, 'earn', win // 1000)
                    update_event_stats(user_id, 'roulette', win)
                    
                    result_text = f"🎉 Выпало {number} {get_color_emoji(color)}! Ты выиграл {win} кредиксов (x{mult})"
                else:
                    result_text = f"❌ Выпало {number} {get_color_emoji(color)}. Ты проиграл {bet} кредиксов."
                    user['total_losses'] = user.get('total_losses', 0) + 1
                    user['win_streak'] = 0
                    user['total_lost'] = user.get('total_lost', 0) + bet
                    update_event_stats(user_id, 'roulette', 0)
                
                user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                save_data()
                
                result_text += f"\n💰 Новый баланс: {user['balance']}"
                bot.edit_message_text(result_text, call.message.chat.id, call.message.message_id)
                clear_game(user_id)
                bot.answer_callback_query(call.id)
            
            elif bet_type in ['1st', '2nd', '3rd']:
                number, color = roulette_spin()
                win, mult = roulette_result(bet, 'dozen', bet_type, number, color)
                
                if win > 0:
                    win = int(win * get_event_multiplier())
                    user['balance'] += win
                    user['total_wins'] = user.get('total_wins', 0) + 1
                    user['win_streak'] = user.get('win_streak', 0) + 1
                    update_quest_progress(user_id, 'win', 1)
                    update_quest_progress(user_id, 'earn', win // 1000)
                    update_event_stats(user_id, 'roulette', win)
                    
                    result_text = f"🎉 Выпало {number} {get_color_emoji(color)}! Ты выиграл {win} кредиксов (x{mult})"
                else:
                    result_text = f"❌ Выпало {number} {get_color_emoji(color)}. Ты проиграл {bet} кредиксов."
                    user['total_losses'] = user.get('total_losses', 0) + 1
                    user['win_streak'] = 0
                    user['total_lost'] = user.get('total_lost', 0) + bet
                    update_event_stats(user_id, 'roulette', 0)
                
                user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
                save_data()
                
                result_text += f"\n💰 Новый баланс: {user['balance']}"
                bot.edit_message_text(result_text, call.message.chat.id, call.message.message_id)
                clear_game(user_id)
                bot.answer_callback_query(call.id)
            
            elif bet_type == 'straight':
                markup = types.InlineKeyboardMarkup(row_width=6)
                buttons = []
                for num in range(0, 37):
                    buttons.append(types.InlineKeyboardButton(str(num), callback_data=f"roulette_number_{num}"))
                rows = [buttons[i:i+6] for i in range(0, len(buttons), 6)]
                for row in rows:
                    markup.add(*row)
                bot.edit_message_text("🎰 Выбери число от 0 до 36:", call.message.chat.id, call.message.message_id, reply_markup=markup)
                user['game']['stage'] = 'choosing_roulette_number'
                save_data()
                bot.answer_callback_query(call.id)
    
    elif data.startswith('roulette_number_'):
        game = user.get('game')
        if game and game['type'] == 'roulette' and game.get('stage') == 'choosing_roulette_number':
            bet = game['bet']
            chosen_number = int(data.replace('roulette_number_', ''))
            number, color = roulette_spin()
            win, mult = roulette_result(bet, 'straight', chosen_number, number, color)
            
            if win > 0:
                win = int(win * get_event_multiplier())
                user['balance'] += win
                user['total_wins'] = user.get('total_wins', 0) + 1
                user['win_streak'] = user.get('win_streak', 0) + 1
                update_quest_progress(user_id, 'win', 1)
                update_quest_progress(user_id, 'earn', win // 1000)
                update_event_stats(user_id, 'roulette', win)
                
                result_text = f"🎉 Выпало {number} {get_color_emoji(color)}! Ты угадал число {chosen_number}!\n💰 Ты выиграл {win} кредиксов (x{mult})"
            else:
                result_text = f"❌ Выпало {number} {get_color_emoji(color)}. Ты не угадал число {chosen_number}.\n💰 Ты проиграл {bet} кредиксов."
                user['total_losses'] = user.get('total_losses', 0) + 1
                user['win_streak'] = 0
                user['total_lost'] = user.get('total_lost', 0) + bet
                update_event_stats(user_id, 'roulette', 0)
            
            user['max_win_streak'] = max(user.get('max_win_streak', 0), user['win_streak'])
            save_data()
            
            result_text += f"\n💰 Новый баланс: {user['balance']}"
            bot.edit_message_text(result_text, call.message.chat.id, call.message.message_id)
            clear_game(user_id)
            bot.answer_callback_query(call.id)
    
    # Кланы
    elif data == 'clan_stats':
        clan_name = user.get('clan')
        if clan_name and clan_name in clans:
            show_clan_info(call.message.chat.id, clan_name)
        bot.answer_callback_query(call.id)
    
    elif data == 'clan_leave':
        leave_clan(call.message, user_id)
        bot.answer_callback_query(call.id)
    
    elif data == 'clan_refresh':
        show_clan_menu(call.message.chat.id, user_id)
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
    
    # Банк
    elif data.startswith('bank_'):
        bank_handlers(call, user_id, user)
    
    # Маркет
    elif data.startswith('market_'):
        market_handlers(call, user_id, user)

def bank_handlers(call, user_id, user):
    data = call.data
    bank = user.get('bank', {'balance': 0, 'history': []})
    
    if data == 'bank_balance':
        text = (f"🏦 **Твой банк**\n\n"
                f"💰 Основной баланс: {user['balance']} кредиксов\n"
                f"🏦 На депозите: {bank['balance']} кредиксов")
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="bank_back"))
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=markup)
        bot.answer_callback_query(call.id)
    
    elif data == 'bank_deposit':
        user['game'] = {'type': 'bank', 'stage': 'deposit'}
        save_data()
        bot.edit_message_text("📥 Введите сумму для пополнения (можно использовать к и кк, например: 100к, 5кк):", 
                             call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
    
    elif data == 'bank_withdraw':
        user['game'] = {'type': 'bank', 'stage': 'withdraw'}
        save_data()
        bot.edit_message_text("📤 Введите сумму для снятия (можно использовать к и кк, например: 100к, 5кк):", 
                             call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
    
    elif data == 'bank_history':
        history = bank.get('history', [])
        if not history:
            text = "📜 История операций пуста."
        else:
            text = "📜 **Последние операции:**\n\n" + "\n".join(history)
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("◀️ Назад", callback_data="bank_back"))
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=markup)
        bot.answer_callback_query(call.id)
    
    elif data == 'bank_exit':
        bot.delete_message(call.message.chat.id, call.message.message_id)
        if user.get('game') and user['game'].get('type') == 'bank':
            user['game'] = None
            save_data()
        bot.answer_callback_query(call.id)
    
    elif data == 'bank_back':
        show_bank_menu(call.message.chat.id, user_id)
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)

def market_handlers(call, user_id, user):
    data = call.data
    
    if data == 'market_collection':
        show_collection(call.message.chat.id, user_id)
        bot.answer_callback_query(call.id)
    
    elif data == 'market_back':
        show_market_menu(call.message.chat.id, user_id)
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
    
    elif data == 'market_exit':
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
    
    elif data.startswith('market_buy_'):
        beaver_id = data.replace('market_buy_', '')
        success, message_text = buy_beaver(user_id, beaver_id)
        bot.answer_callback_query(call.id, message_text)
        
        if success:
            bot.delete_message(call.message.chat.id, call.message.message_id)
            show_market_menu(call.message.chat.id, user_id)

# ====================== ЗАПУСК ======================
if __name__ == '__main__':
    load_data()
    
    # Запускаем фоновые задачи
    def background_tasks():
        while True:
            time.sleep(60)
            save_data()
    
    import threading
    bg_thread = threading.Thread(target=background_tasks, daemon=True)
    bg_thread.start()
    
    print("🚀 Бот запущен!")
    print("✅ Валюта: кредиксы")
    print("✅ Добавлена система ежедневных заданий")
    print("✅ Добавлен ивент в честь релиза!")
    print("✅ Добавлена статистика проигрышей")
    print("✅ ИГРА КРАШ ПОЛНОСТЬЮ ПЕРЕРАБОТАНА")
    print("✅ НОВАЯ КОМАНДА ПЕРЕДАЧИ ВАЛЮТЫ: /дать")
    print(f"👥 Загружено пользователей: {len(users)}")
    print(f"👥 Загружено кланов: {len(clans)}")
    print(f"💼 Загружено бизнесов: {len(businesses)}")
    print(f"🎉 Ивент активен: {'✅' if RELEASE_EVENT['active'] else '❌'}")
    bot.infinity_polling()