"""Миграция данных: наполняет каталог талисманов.

Данные здесь продублированы явно, а не взяты из garden/constants.py —
так миграция остаётся воспроизводимой: если через год поменять цены
в constants.py, уже применённая миграция не изменит своё поведение.

Обратная миграция (backwards) удаляет эти шесть записей.
"""
from django.db import migrations

# (код, иероглиф, название, редкость, цена, описание, эффект, картинка)
CATALOG = [
    ("cat", "招", "Манэки-нэко", "Обычный", 50,
     "Кошка с поднятой лапой приглашает удачу.",
     "+10% удачи за омикудзи.", "cat.png"),
    ("weather", "晴", "Тэру-тэру-бодзу", "Обычный", 50,
     "Японскую куколку вешают у окна в надежде на ясный день.",
     "Даёт дополнительные 100 удачи.", "weather.png"),
    ("kind", "守", "Омамори «добро»", "Обычный", 50,
     "Тканевый мешочек-оберег носят с собой.",
     "Увеличивает количество вашей уже полученной удачи на 10%.", "kind.png"),
    ("jade", "玉", "Нефритовый кулон", "Редкий", 150,
     "В китайской традиции нефрит связан с добродетелью.",
     "Получатель твоего подарка получает на 10% больше удачи.", "jade.png"),
    ("frog", "財", "Цзинь чань", "Редкий", 150,
     "Трёхлапая жаба с монетой символизирует достаток.",
     "Скидка 10% на покупки в магазине.", "frog.png"),
    ("ship", "灯", "Фонарь удачи", "Легендарный", 500,
     "Праздничный фонарь символизирует свет и благополучие.",
     "Каждый день даёт рандомное количество удачи от 30 до 60 вместе с омикудзи.", "lantern.png"),
]


def seed_catalog(apps, schema_editor):
    """Создаёт талисманы, если их ещё нет (идемпотентно на уровне кода)."""
    Talisman = apps.get_model("garden", "Talisman")
    for code, glyph, name, rarity, price, description, effect, image in CATALOG:
        Talisman.objects.update_or_create(
            code=code,
            defaults={
                "glyph": glyph,
                "name": name,
                "rarity": rarity,
                "price": price,
                "description": description,
                "effect": effect,
                "image": image,
            },
        )


def unseed_catalog(apps, schema_editor):
    """Откат: удаляем ровно те записи, что добавили."""
    Talisman = apps.get_model("garden", "Talisman")
    Talisman.objects.filter(code__in=[row[0] for row in CATALOG]).delete()


class Migration(migrations.Migration):
    """Связываем миграцию с предыдущей и объявляем операции."""

    dependencies = [
        ("garden", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_catalog, unseed_catalog),
    ]
