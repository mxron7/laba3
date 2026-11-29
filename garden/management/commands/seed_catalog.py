from django.core.management.base import BaseCommand
from django.db import transaction
from garden import constants
from garden.models import Talisman

class Command(BaseCommand):
    help = 'Заполняет каталог талисманов данными из garden/constants.py'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Удалить существующие талисманы перед заполнением')

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            deleted, _ = Talisman.objects.all().delete()
            self.stdout.write(f'Удалено записей: {deleted}')
        created_count = 0
        updated_count = 0
        for seed in constants.TALISMANS:
            _, created = Talisman.objects.update_or_create(code=seed.code, defaults={'glyph': seed.glyph, 'name': seed.name, 'rarity': seed.rarity, 'price': seed.price, 'description': seed.description, 'effect': seed.effect, 'image': seed.image})
            if created:
                created_count += 1
            else:
                updated_count += 1
        self.stdout.write(self.style.SUCCESS(f'Каталог готов: создано {created_count}, обновлено {updated_count}.'))
