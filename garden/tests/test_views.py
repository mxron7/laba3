from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from garden.models import Gift, OmikujiDraw, Talisman, UserTalisman
User = get_user_model()

def make_user(email: str, name: str, **extra) -> User:
    return User.objects.create_user(email=email, display_name=name, password='Passw0rd!23', **extra)

class PublicPagesTests(TestCase):

    def test_pages_open_for_guest(self):
        for name in ('home', 'catalog', 'ranking', 'mail', 'donate', 'profile'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_home_shows_draw_button(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Выбрать листок')
        self.assertContains(response, 'action="/draw/"')

    def test_catalog_lists_all_talismans(self):
        response = self.client.get(reverse('catalog'))
        for talisman in Talisman.objects.all():
            self.assertContains(response, talisman.name)

    def test_guest_sees_gates(self):
        self.assertContains(self.client.get(reverse('mail')), 'Войди, чтобы отправлять и получать удачу')
        self.assertContains(self.client.get(reverse('donate')), 'Войди для пополнения')

    def test_404_page(self):
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)

class AuthPageTests(TestCase):

    def test_guest_sees_login_form(self):
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Вход')
        self.assertContains(response, 'name="username"')

    def test_register_mode(self):
        response = self.client.get(reverse('profile'), {'mode': 'register'})
        self.assertContains(response, 'Регистрация')
        self.assertContains(response, 'name="display_name"')

    def test_register_creates_and_logs_in(self):
        response = self.client.post(reverse('profile'), {'mode': 'register', 'display_name': 'Новый', 'email': 'new@example.com', 'password1': 'Sakura2026', 'password2': 'Sakura2026'})
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email='new@example.com')
        self.assertEqual(user.display_name, 'Новый')
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_duplicate_email_is_rejected(self):
        make_user('dup@example.com', 'Первый')
        response = self.client.post(reverse('profile'), {'mode': 'register', 'display_name': 'Второй', 'email': 'DUP@example.com', 'password1': 'Sakura2026', 'password2': 'Sakura2026'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'уже зарегистрирован')
        self.assertEqual(User.objects.filter(email='dup@example.com').count(), 1)

    def test_login_email_is_case_insensitive(self):
        make_user('case@example.com', 'Регистр')
        response = self.client.post(reverse('profile'), {'mode': 'login', 'username': 'Case@Example.COM', 'password': 'Passw0rd!23'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_logout(self):
        make_user('login@example.com', 'Входящий')
        self.client.post(reverse('profile'), {'mode': 'login', 'username': 'login@example.com', 'password': 'Passw0rd!23'})
        self.assertTrue(self.client.session.get('_auth_user_id'))
        response = self.client.post(reverse('logout'))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

class DrawViewTests(TestCase):

    def setUp(self):
        self.user = make_user('draw@example.com', 'Игрок')

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(reverse('draw')).status_code, 405)

    def test_guest_gets_trial_card_and_nothing_is_saved(self):
        response = self.client.post(reverse('draw'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(OmikujiDraw.objects.count(), 0)
        self.assertContains(response, 'Пробный листок · без начисления')

    def test_draw_redirects_to_home(self):
        response = self.client.post(reverse('draw'))
        self.assertRedirects(response, reverse('home'))

    def test_member_draw_saves_and_rewards(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('draw'), follow=True)
        self.assertEqual(response.status_code, 200)
        draw = OmikujiDraw.objects.get(user=self.user)
        self.user.refresh_from_db()
        self.assertEqual(self.user.luck_balance, draw.reward)
        self.assertContains(response, f'Удача за сегодня: +{draw.reward}')
        self.assertContains(response, 'Следующий ежедневный листок')

    def test_trial_after_real_draw_is_not_saved(self):
        self.client.force_login(self.user)
        self.client.post(reverse('draw'))
        self.user.refresh_from_db()
        balance = self.user.luck_balance
        response = self.client.post(reverse('draw'), {'trial': '1'}, follow=True)
        self.user.refresh_from_db()
        self.assertEqual(OmikujiDraw.objects.filter(user=self.user).count(), 1)
        self.assertEqual(self.user.luck_balance, balance)
        self.assertContains(response, 'Пробный листок · без начисления')

    def test_second_draw_same_day_returns_same(self):
        self.client.force_login(self.user)
        self.client.post(reverse('draw'))
        self.user.refresh_from_db()
        balance = self.user.luck_balance
        self.client.post(reverse('draw'))
        self.user.refresh_from_db()
        self.assertEqual(OmikujiDraw.objects.filter(user=self.user).count(), 1)
        self.assertEqual(self.user.luck_balance, balance)

    def test_home_shows_todays_fortune(self):
        self.client.force_login(self.user)
        self.client.post(reverse('draw'))
        draw = OmikujiDraw.objects.get(user=self.user)
        for _ in range(2):
            response = self.client.get(reverse('home'))
            self.assertContains(response, draw.fortune.title)
            self.assertContains(response, 'Удача за сегодня')

class ShopViewTests(TestCase):

    def setUp(self):
        self.user = make_user('buy@example.com', 'Покупатель', coin_balance=100)

    def test_buy_requires_login(self):
        response = self.client.post(reverse('buy', args=['cat']))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(UserTalisman.objects.exists())

    def test_buy_deducts_and_redirects(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('buy', args=['cat']), follow=True)
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.coin_balance, 50)
        self.assertContains(response, 'Талисман куплен')

    def test_buy_without_money_shows_error(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('buy', args=['ship']), follow=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.coin_balance, 100)
        self.assertContains(response, 'Недостаточно монет')

class ProfileTests(TestCase):

    def setUp(self):
        self.user = make_user('profile@example.com', 'Хозяин', coin_balance=500)
        self.frog = Talisman.objects.get(pk='frog')
        UserTalisman.objects.create(user=self.user, talisman=self.frog)

    def test_profile_shows_balances(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Хозяин')
        self.assertContains(response, '500')

    def test_set_pin(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('set_pin'), {'slot': '2', 'talisman': 'frog'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.user.pins.count(), 1)
        self.assertEqual(self.user.pins.first().slot, 2)

    def test_each_slot_has_save_button(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'Сохранить', count=3)

    def test_pin_forms_have_unique_ids(self):
        self.client.force_login(self.user)
        html = self.client.get(reverse('profile')).content.decode('utf-8')
        for position in (1, 2, 3):
            self.assertIn(f'id="id_slot{position}_talisman"', html)

    def test_public_profile_shows_pin_without_balances(self):
        self.client.force_login(self.user)
        self.client.post(reverse('set_pin'), {'slot': '1', 'talisman': 'frog'})
        self.client.logout()
        response = self.client.get(reverse('player', args=[self.user.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.frog.name)
        self.assertNotContains(response, 'Монеты')

class MailTests(TestCase):

    def setUp(self):
        self.sender = make_user('s@example.com', 'Отправитель', luck_balance=100)
        self.recipient = make_user('r@example.com', 'Получатель')

    def test_search_lists_matches_without_javascript(self):
        self.client.force_login(self.sender)
        response = self.client.get(reverse('mail'), {'term': 'получ'})
        self.assertContains(response, 'Получатель')
        self.assertContains(response, f'recipient={self.recipient.pk}')

    def test_gift_form_hidden_until_recipient_chosen(self):
        self.client.force_login(self.sender)
        response = self.client.get(reverse('mail'))
        self.assertNotContains(response, 'Отправить удачу')
        response = self.client.get(reverse('mail'), {'recipient': self.recipient.pk})
        self.assertContains(response, 'Кому — Получатель')
        self.assertContains(response, 'Отправить удачу')

    def test_cannot_choose_yourself_as_recipient(self):
        self.client.force_login(self.sender)
        response = self.client.get(reverse('mail'), {'recipient': self.sender.pk})
        self.assertNotContains(response, 'Отправить удачу')

    def test_garbage_in_address_does_not_crash(self):
        self.client.force_login(self.sender)
        for query in ({'before': '²'}, {'recipient': '²'}, {'before': 'abc'}, {'recipient': '-1'}, {'before': '99999999999999999999'}, {'recipient': '99999999999999999999'}):
            with self.subTest(query=query):
                response = self.client.get(reverse('mail'), query)
                self.assertEqual(response.status_code, 200)

    def test_send_envelope(self):
        self.client.force_login(self.sender)
        response = self.client.post(reverse('send_envelope'), {'recipient': self.recipient.pk, 'amount': '40', 'note': 'Удачи!', 'request_id': 'aaaaaaaa-1111-1111-1111-111111111111'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.sender.refresh_from_db()
        self.recipient.refresh_from_db()
        self.assertEqual(self.sender.luck_balance, 60)
        self.assertEqual(self.recipient.luck_balance, 40)
        self.assertContains(response, 'Конверт доставлен')

    def test_inbox_shows_letter(self):
        Gift.objects.create(sender=self.recipient, recipient=self.sender, amount=15, note='Привет', request_id='bbbbbbbb-1111-1111-1111-111111111111')
        self.client.force_login(self.sender)
        response = self.client.get(reverse('mail'))
        self.assertContains(response, '+15 удачи')
        self.assertContains(response, 'Привет')

    def test_send_to_self_is_rejected(self):
        self.client.force_login(self.sender)
        response = self.client.post(reverse('send_envelope'), {'recipient': self.sender.pk, 'amount': '1', 'note': '', 'request_id': 'cccccccc-1111-1111-1111-111111111111'}, follow=True)
        self.assertContains(response, 'самому себе')

class DonateTests(TestCase):

    def setUp(self):
        self.user = make_user('donate@example.com', 'Донатер')

    def test_page_opens(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('donate'))
        self.assertContains(response, 'Тестовая оплата')
        self.assertContains(response, 'Демо-карта')

    def test_successful_top_up(self):
        self.client.force_login(self.user)
        expiry = (date.today().replace(day=1) + timedelta(days=40)).strftime('%m/%y')
        response = self.client.post(reverse('donate'), {'package': '500', 'card_number': '4242 4242 4242 4242', 'expiry': expiry, 'cvc': '123', 'request_id': 'dddddddd-1111-1111-1111-111111111111'}, follow=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.coin_balance, 500)
        self.assertContains(response, 'Оплачено')

    def test_expired_card_is_rejected(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('donate'), {'package': '100', 'card_number': '4242 4242 4242 4242', 'expiry': '01/20', 'cvc': '123', 'request_id': 'eeeeeeee-1111-1111-1111-111111111111'})
        self.user.refresh_from_db()
        self.assertEqual(self.user.coin_balance, 0)
        self.assertContains(response, 'текущий или будущий месяц')

class CsrfTests(TestCase):

    def test_post_without_token_is_forbidden(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse('draw'))
        self.assertEqual(response.status_code, 403)
