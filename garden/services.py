from __future__ import annotations
import math
import random
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo
from django.db import IntegrityError, transaction
from django.db.models import F, Q, Sum
from . import constants
from .models import DemoPayment, Gift, OmikujiDraw, ProfilePin, Talisman, User, UserTalisman
GARDEN_TZ = ZoneInfo('Asia/Vladivostok')

class DomainError(Exception):
    pass

def today_in_garden() -> date:
    return datetime.now(GARDEN_TZ).date()

def random_fortune() -> tuple[str, int]:
    code = random.choice(constants.FORTUNE_CODES)
    return (code, constants.FORTUNES[code].reward)

@transaction.atomic
def draw_today(user: User) -> OmikujiDraw:
    User.objects.select_for_update().get(pk=user.pk)
    day = today_in_garden()
    code, reward = random_fortune()
    draw, created = OmikujiDraw.objects.get_or_create(user=user, day=day, defaults={'outcome': code, 'reward': reward})
    if created:
        User.objects.filter(pk=user.pk).update(luck_balance=F('luck_balance') + reward)
        user.refresh_from_db(fields=['luck_balance'])
    return draw

def send_envelope(*, sender: User, recipient_id, amount: int, note: str, request_id) -> Gift:
    if request_id is None:
        raise DomainError('Не удалось подтвердить операцию. Обнови страницу.')
    if amount is None or amount < 1:
        raise DomainError('Укажи сумму больше нуля.')
    if amount > constants.MAX_AMOUNT:
        raise DomainError('Слишком большая сумма.')
    note = (note or '').strip()
    if len(note) > constants.MAX_NOTE:
        raise DomainError(f'Записка длиннее {constants.MAX_NOTE} символов.')
    if str(recipient_id) == str(sender.pk):
        raise DomainError('Нельзя отправить конверт самому себе.')
    already = Gift.objects.filter(sender=sender, request_id=request_id).first()
    if already is not None:
        return already
    with transaction.atomic():
        accounts = {account.pk: account for account in User.objects.select_for_update().filter(pk__in=[sender.pk, recipient_id]).order_by('pk')}
        me = accounts.get(sender.pk)
        recipient = accounts.get(recipient_id)
        if me is None or recipient is None:
            raise DomainError('Получатель не найден.')
        try:
            with transaction.atomic():
                gift = Gift.objects.create(sender=me, recipient=recipient, amount=amount, note=note, request_id=request_id)
        except IntegrityError:
            return Gift.objects.get(sender=sender, request_id=request_id)
        withdrawn = User.objects.filter(pk=me.pk, luck_balance__gte=amount).update(luck_balance=F('luck_balance') - amount)
        if not withdrawn:
            raise DomainError('Недостаточно удачи.')
        User.objects.filter(pk=recipient.pk).update(luck_balance=F('luck_balance') + amount)
    sender.refresh_from_db(fields=['luck_balance'])
    return gift

def incoming_envelopes(user: User, *, before_id: int | None=None, limit: int=constants.INBOX_PAGE_SIZE) -> list[Gift]:
    queryset = Gift.objects.filter(recipient=user).select_related('sender').order_by('-id')
    if before_id:
        queryset = queryset.filter(id__lt=before_id)
    return list(queryset[:limit])

def find_players(term: str, *, viewer: User | None=None) -> list[User]:
    term = (term or '').strip()
    if not 1 <= len(term) <= constants.MAX_SEARCH_TERM:
        return []
    queryset = User.objects.filter(display_name__iregex=re.escape(term))
    if viewer is not None and viewer.is_authenticated:
        queryset = queryset.exclude(pk=viewer.pk)
    return list(queryset.order_by('display_name', 'id')[:constants.SEARCH_LIMIT])

def generosity_ranking(limit: int=constants.RANKING_LIMIT) -> list[dict]:
    senders = User.objects.annotate(total=Sum('sent_gifts__amount')).filter(total__gt=0).order_by('-total', 'display_name', 'pk')[:limit]
    return [{'user': user, 'total': user.total} for user in senders]

def has_discount(user: User) -> bool:
    return ProfilePin.objects.filter(user=user, talisman_id=constants.DISCOUNT_TALISMAN).exists()

def price_for(user: User, talisman: Talisman, *, discount: bool | None=None) -> int:
    if discount is None:
        discount = has_discount(user)
    if discount:
        return math.ceil(talisman.price * (100 - constants.DISCOUNT_PERCENT) / 100)
    return talisman.price

def shop_offers(user: User | None) -> list[dict]:
    talismans = list(Talisman.objects.all())
    if user is None or not user.is_authenticated:
        return [{'talisman': talisman, 'cost': talisman.price, 'owned': False} for talisman in talismans]
    owned = set(UserTalisman.objects.filter(user=user).values_list('talisman_id', flat=True))
    discount = has_discount(user)
    return [{'talisman': talisman, 'cost': price_for(user, talisman, discount=discount), 'owned': talisman.pk in owned} for talisman in talismans]

def buy_talisman(*, user: User, code: str) -> bool:
    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)
        talisman = Talisman.objects.filter(pk=code).first()
        if talisman is None:
            raise DomainError('Талисман не найден.')
        if UserTalisman.objects.filter(user=user, talisman=talisman).exists():
            return False
        cost = price_for(user, talisman)
        paid = User.objects.filter(pk=user.pk, coin_balance__gte=cost).update(coin_balance=F('coin_balance') - cost)
        if not paid:
            raise DomainError('Недостаточно монет.')
        UserTalisman.objects.create(user=user, talisman=talisman)
        user.refresh_from_db(fields=['coin_balance'])
    return True

@transaction.atomic
def demo_top_up(*, user: User, coins: int, request_id) -> bool:
    if coins not in constants.COIN_PACKAGES:
        raise DomainError('Выбери пакет монет.')
    if request_id is None:
        raise DomainError('Не удалось подтвердить оплату. Обнови страницу.')
    User.objects.select_for_update().get(pk=user.pk)
    payment, created = DemoPayment.objects.get_or_create(user=user, request_id=request_id, defaults={'package': coins})
    if created:
        User.objects.filter(pk=user.pk).update(coin_balance=F('coin_balance') + payment.package)
        user.refresh_from_db(fields=['coin_balance'])
    return created

def set_profile_pin(*, user: User, slot: int, code: str | None) -> None:
    if slot not in constants.PIN_SLOTS:
        raise DomainError('Недоступный слот.')
    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)
        if code and (not UserTalisman.objects.filter(user=user, talisman_id=code).exists()):
            raise DomainError('Сначала купи талисман.')
        conflict = Q(slot=slot)
        if code:
            conflict |= Q(talisman_id=code)
        ProfilePin.objects.filter(user=user).filter(conflict).delete()
        if code:
            ProfilePin.objects.create(user=user, slot=slot, talisman_id=code)

def pins_by_slot(user: User) -> dict[int, Talisman]:
    return {pin.slot: pin.talisman for pin in ProfilePin.objects.filter(user=user).select_related('talisman')}
