from __future__ import annotations
import uuid
from datetime import datetime
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from . import constants
from .models import User

class RegisterForm(UserCreationForm):

    class Meta:
        model = User
        fields = ('display_name', 'email')
        labels = {'display_name': 'Имя', 'email': 'Почта'}
        widgets = {'display_name': forms.TextInput(attrs={'maxlength': constants.MAX_NAME, 'autocomplete': 'nickname'}), 'email': forms.EmailInput(attrs={'autocomplete': 'email'})}
        help_texts = {'email': 'Почта будет использоваться для входа.'}

    def clean_email(self) -> str:
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Игрок с такой почтой уже зарегистрирован.')
        return email

    def clean_display_name(self) -> str:
        name = self.cleaned_data['display_name'].strip()
        if not name:
            raise forms.ValidationError('Введите имя.')
        return name[:constants.MAX_NAME]

    def save(self, commit: bool=True) -> User:
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.display_name = self.cleaned_data['display_name']
        if commit:
            user.save()
        return user

class LoginForm(AuthenticationForm):
    username = forms.EmailField(label='Почта', widget=forms.EmailInput(attrs={'autocomplete': 'email', 'autofocus': True}))
    password = forms.CharField(label='Пароль', strip=False, widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))

    def clean_username(self) -> str:
        return (self.cleaned_data.get('username') or '').strip().lower()

class SearchForm(forms.Form):
    term = forms.CharField(label='Имя получателя', max_length=constants.MAX_SEARCH_TERM, required=False, widget=forms.TextInput(attrs={'placeholder': 'Имя игрока', 'autocomplete': 'off', 'maxlength': constants.MAX_SEARCH_TERM}))

class SendEnvelopeForm(forms.Form):
    recipient = forms.IntegerField(widget=forms.HiddenInput)
    amount = forms.IntegerField(label='Сколько удачи', min_value=1, max_value=constants.MAX_AMOUNT, widget=forms.NumberInput(attrs={'step': 1, 'min': 1}))
    note = forms.CharField(label='Записка', required=False, max_length=constants.MAX_NOTE, widget=forms.Textarea(attrs={'rows': 3, 'maxlength': constants.MAX_NOTE}))
    request_id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4, required=False)

    def clean_note(self) -> str:
        return (self.cleaned_data.get('note') or '').strip()

class TopUpForm(forms.Form):
    package = forms.TypedChoiceField(label='Пакет монет', choices=[(coins, title) for coins, title in constants.COIN_PACKAGES.items()], coerce=int)
    card_number = forms.CharField(label='Номер карты', max_length=19, widget=forms.TextInput(attrs={'inputmode': 'numeric', 'placeholder': '0000 0000 0000 0000', 'autocomplete': 'off', 'maxlength': 19}))
    expiry = forms.CharField(label='Срок действия', max_length=5, widget=forms.TextInput(attrs={'inputmode': 'numeric', 'placeholder': 'ММ/ГГ', 'autocomplete': 'off', 'maxlength': 5}))
    cvc = forms.CharField(label='CVC', max_length=3, widget=forms.PasswordInput(attrs={'inputmode': 'numeric', 'placeholder': '•••', 'autocomplete': 'off', 'maxlength': 3}))
    request_id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4, required=False)

    def clean_card_number(self) -> str:
        digits = ''.join((ch for ch in self.cleaned_data['card_number'] if ch.isdigit()))
        if len(digits) != 16:
            raise forms.ValidationError('Введи 16 цифр номера карты.')
        return digits

    def clean_expiry(self) -> str:
        raw = self.cleaned_data['expiry'].strip()
        try:
            month_text, year_text = raw.split('/')
            month = int(month_text)
            year = 2000 + int(year_text)
            valid_until = datetime(year, month, 1)
        except (ValueError, TypeError):
            raise forms.ValidationError('Укажи срок в формате ММ/ГГ.')
        now = datetime.now()
        if (valid_until.year, valid_until.month) < (now.year, now.month):
            raise forms.ValidationError('Укажи текущий или будущий месяц.')
        return f'{month:02d}/{year % 100:02d}'

    def clean_cvc(self) -> str:
        digits = self.cleaned_data['cvc'].strip()
        if len(digits) != 3 or not digits.isdigit():
            raise forms.ValidationError('Введи три цифры CVC.')
        return digits

class PinForm(forms.Form):
    slot = forms.ChoiceField(choices=[(slot, f'Слот {slot}') for slot in constants.PIN_SLOTS], widget=forms.HiddenInput)
    talisman = forms.ChoiceField(label='Талисман', required=False, choices=[('', 'Снять талисман')])

    def __init__(self, *args, owned=None, **kwargs):
        super().__init__(*args, **kwargs)
        options = [('', 'Снять талисман')]
        for talisman in owned or []:
            options.append((talisman.pk, talisman.name))
        self.fields['talisman'].choices = options
