from __future__ import annotations
import uuid
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST
from . import constants, services
from .forms import LoginForm, PinForm, RegisterForm, SearchForm, SendEnvelopeForm, TopUpForm
from .models import OmikujiDraw, Talisman, User

def _card(fortune, *, reward, saved: bool) -> dict:
    return {'sign': fortune.sign, 'title': fortune.title, 'advice': fortune.advice, 'reward': reward, 'saved': saved}

@require_GET
def home(request):
    drawn = None
    if request.user.is_authenticated:
        drawn = OmikujiDraw.objects.filter(user=request.user, day=services.today_in_garden()).first()
    card = request.session.pop('last_draw', None)
    if card is None and drawn is not None:
        card = _card(drawn.fortune, reward=drawn.reward, saved=True)
    return render(request, 'garden/home.html', {'current_page': 'home', 'card': card, 'drawn_today': drawn is not None})

@require_POST
def draw(request):
    trial = request.POST.get('trial') == '1'
    if trial or not request.user.is_authenticated:
        code, _reward = services.random_fortune()
        card = _card(constants.FORTUNES[code], reward=None, saved=False)
    else:
        try:
            drawn = services.draw_today(request.user)
        except services.DomainError as error:
            messages.error(request, str(error))
            return redirect('home')
        card = _card(drawn.fortune, reward=drawn.reward, saved=True)
    request.session['last_draw'] = card
    return redirect('home')

@require_GET
def catalog(request):
    user = request.user
    return render(request, 'garden/catalog.html', {'current_page': 'catalog', 'offers': services.shop_offers(user if user.is_authenticated else None)})

@require_POST
@login_required
def buy(request, code: str):
    try:
        bought = services.buy_talisman(user=request.user, code=code)
    except services.DomainError as error:
        messages.error(request, str(error))
    else:
        if bought:
            messages.success(request, 'Талисман куплен. Закрепи его в профиле.')
        else:
            messages.info(request, 'Этот талисман уже есть в коллекции.')
    return redirect('catalog')

@require_GET
def ranking(request):
    return render(request, 'garden/ranking.html', {'current_page': 'ranking', 'rows': services.generosity_ranking()})

@require_GET
def player(request, pk):
    player_obj = get_object_or_404(User, pk=pk)
    pins = services.pins_by_slot(player_obj)
    return render(request, 'garden/player.html', {'current_page': 'ranking', 'player': player_obj, 'slots': [{'position': position, 'talisman': pins.get(position)} for position in constants.PIN_SLOTS]})

def _pin_slots(user: User) -> list[dict]:
    pins = services.pins_by_slot(user)
    owned = list(Talisman.objects.filter(owners__user=user).order_by('price', 'code'))
    return [{'position': position, 'talisman': pins.get(position), 'form': PinForm(owned=owned, auto_id=f'id_slot{position}_%s', initial={'slot': position, 'talisman': pins[position].pk if position in pins else ''})} for position in constants.PIN_SLOTS]

def _redirect_target(request) -> str | None:
    candidate = request.POST.get('next') or request.GET.get('next') or ''
    if candidate and url_has_allowed_host_and_scheme(candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return candidate
    return None

def _auth_page(request):
    mode = request.POST.get('mode') or request.GET.get('mode') or 'login'
    if request.method == 'POST':
        if mode == 'register':
            form = RegisterForm(request.POST)
            if form.is_valid():
                user = form.save()
                login(request, user)
                return redirect(_redirect_target(request) or 'profile')
        else:
            form = LoginForm(request, data=request.POST)
            if form.is_valid():
                login(request, form.get_user())
                return redirect(_redirect_target(request) or 'profile')
    else:
        form = RegisterForm() if mode == 'register' else LoginForm()
    return render(request, 'garden/auth.html', {'current_page': 'profile', 'auth_form': form, 'mode': mode, 'next': request.POST.get('next') or request.GET.get('next') or ''})

def profile(request):
    if not request.user.is_authenticated:
        return _auth_page(request)
    return render(request, 'garden/profile.html', {'current_page': 'profile', 'slots': _pin_slots(request.user)})

@require_POST
@login_required
def set_pin(request):
    owned = list(Talisman.objects.filter(owners__user=request.user))
    form = PinForm(request.POST, owned=owned)
    if not form.is_valid():
        messages.error(request, 'Не удалось обновить витрину.')
        return redirect('profile')
    try:
        services.set_profile_pin(user=request.user, slot=int(form.cleaned_data['slot']), code=form.cleaned_data['talisman'] or None)
    except services.DomainError as error:
        messages.error(request, str(error))
    return redirect('profile')

@require_POST
def logout_user(request):
    logout(request)
    return redirect('home')

def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

def mail(request):
    if not request.user.is_authenticated:
        return render(request, 'garden/mail.html', {'current_page': 'mail', 'gate': True})
    cursor = _to_int(request.GET.get('before'))
    letters = services.incoming_envelopes(request.user, before_id=cursor)
    term = (request.GET.get('term') or '').strip()
    initial = {}
    recipient_name = ''
    chosen_id = _to_int(request.GET.get('recipient'))
    if chosen_id is not None:
        recipient = User.objects.filter(pk=chosen_id).exclude(pk=request.user.pk).first()
        if recipient is not None:
            initial['recipient'] = recipient.pk
            recipient_name = recipient.display_name
    return render(request, 'garden/mail.html', {'current_page': 'mail', 'gate': False, 'letters': letters, 'has_more': len(letters) == constants.INBOX_PAGE_SIZE, 'next_cursor': letters[-1].pk if letters else None, 'send_form': SendEnvelopeForm(initial=initial), 'recipient_name': recipient_name, 'search_form': SearchForm(initial={'term': term}), 'matches': services.find_players(term, viewer=request.user) if term else [], 'term': term})

@require_POST
@login_required
def send_envelope(request):
    form = SendEnvelopeForm(request.POST)
    if not form.is_valid():
        first_error = next(iter(form.errors.values()))[0]
        messages.error(request, first_error)
        return redirect('mail')
    try:
        gift = services.send_envelope(sender=request.user, recipient_id=form.cleaned_data['recipient'], amount=form.cleaned_data['amount'], note=form.cleaned_data['note'], request_id=form.cleaned_data.get('request_id') or uuid.uuid4())
    except services.DomainError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f'Конверт доставлен: {gift.recipient.display_name} получил(а) +{gift.amount} удачи.')
    return redirect('mail')

def donate(request):
    if not request.user.is_authenticated:
        return render(request, 'garden/donate.html', {'current_page': 'donate', 'gate': True})
    form = TopUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        coins = form.cleaned_data['package']
        try:
            created = services.demo_top_up(user=request.user, coins=coins, request_id=form.cleaned_data.get('request_id') or uuid.uuid4())
        except services.DomainError as error:
            messages.error(request, str(error))
        else:
            if created:
                messages.success(request, f'Оплачено · +{coins} монет.')
            else:
                messages.info(request, 'Этот платёж уже был зачислен ранее.')
            return redirect('profile')
    return render(request, 'garden/donate.html', {'current_page': 'donate', 'gate': False, 'form': form})
