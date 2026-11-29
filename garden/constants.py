from dataclasses import dataclass

@dataclass(frozen=True)
class Fortune:
    code: str
    sign: str
    title: str
    advice: str
    reward: int
FORTUNES: dict[str, Fortune] = {'great': Fortune(code='great', sign='大吉', title='Большая удача', advice='Смело берись за дело, которое давно откладывал.', reward=30), 'good': Fortune(code='good', sign='吉', title='Хорошая удача', advice='Сегодня хороший повод написать старому другу.', reward=20), 'small': Fortune(code='small', sign='小吉', title='Малая удача', advice='Заметь маленькую радость и поделись ею с кем-нибудь.', reward=10), 'poor': Fortune(code='poor', sign='凶', title='Плохая удача', advice='Оставь время на отдых. Завтра тебя ждёт новый листок.', reward=5)}
FORTUNE_CODES: tuple[str, ...] = tuple(FORTUNES)

@dataclass(frozen=True)
class TalismanSeed:
    code: str
    glyph: str
    name: str
    rarity: str
    price: int
    description: str
    effect: str
    image: str
TALISMANS: tuple[TalismanSeed, ...] = (TalismanSeed(code='cat', glyph='招', name='Манэки-нэко', rarity='Обычный', price=50, description='Кошка с поднятой лапой приглашает удачу.', effect='+10% удачи за омикудзи.', image='cat.png'), TalismanSeed(code='weather', glyph='晴', name='Тэру-тэру-бодзу', rarity='Обычный', price=50, description='Японскую куколку вешают у окна в надежде на ясный день.', effect='Одна повторная попытка в день после малой или плохой удачи.', image='weather.png'), TalismanSeed(code='kind', glyph='守', name='Омамори «добро»', rarity='Обычный', price=50, description='Тканевый мешочек-оберег носят с собой.', effect='Возвращает 10% удачи, отправленной на поддержку желания.', image='kind.png'), TalismanSeed(code='jade', glyph='玉', name='Нефритовый кулон', rarity='Редкий', price=150, description='В китайской традиции нефрит связан с добродетелью.', effect='Получатель твоего подарка получает на 10% больше удачи.', image='jade.png'), TalismanSeed(code='frog', glyph='財', name='Цзинь чань', rarity='Редкий', price=150, description='Трёхлапая жаба с монетой символизирует достаток.', effect='Скидка 10% на покупки в магазине.', image='frog.png'), TalismanSeed(code='ship', glyph='灯', name='Фонарь удачи', rarity='Легендарный', price=500, description='Праздничный фонарь символизирует свет и благополучие.', effect='Раз в неделю приносит случайный подарок удачи.', image='lantern.png'))
COIN_PACKAGES: dict[int, str] = {100: '100 монет', 500: '500 монет', 1000: '1000 монет'}
PIN_SLOTS: tuple[int, ...] = (1, 2, 3)
DISCOUNT_TALISMAN = 'frog'
DISCOUNT_PERCENT = 10
MAX_AMOUNT = 2147483647
MAX_NOTE = 280
MAX_NAME = 32
MAX_SEARCH_TERM = 32
INBOX_PAGE_SIZE = 25
SEARCH_LIMIT = 40
RANKING_LIMIT = 100
