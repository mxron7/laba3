from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import DemoPayment, Gift, OmikujiDraw, ProfilePin, Talisman, User, UserTalisman
from .forms import RegisterForm
admin.site.site_header = 'Сад удачи · админка'
admin.site.site_title = 'Сад удачи'
admin.site.index_title = 'Управление садом'

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = RegisterForm
    ordering = ('display_name',)
    list_display = ('display_name', 'email', 'luck_balance', 'coin_balance', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    search_fields = ('display_name', 'email')
    fieldsets = ((None, {'fields': ('email', 'password')}), ('Профиль', {'fields': ('display_name', 'luck_balance', 'coin_balance')}), ('Права', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}), ('Даты', {'fields': ('last_login', 'date_joined')}))
    add_fieldsets = ((None, {'classes': ('wide',), 'fields': ('email', 'display_name', 'password1', 'password2')}),)

@admin.register(Talisman)
class TalismanAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'rarity', 'price')
    list_filter = ('rarity',)
    search_fields = ('code', 'name')
    ordering = ('price', 'code')

@admin.register(UserTalisman)
class UserTalismanAdmin(admin.ModelAdmin):
    list_display = ('user', 'talisman', 'purchased_at')
    list_filter = ('talisman',)
    search_fields = ('user__display_name', 'user__email')
    autocomplete_fields = ('user',)

@admin.register(ProfilePin)
class ProfilePinAdmin(admin.ModelAdmin):
    list_display = ('user', 'slot', 'talisman')
    list_filter = ('slot', 'talisman')
    search_fields = ('user__display_name',)

@admin.register(OmikujiDraw)
class OmikujiDrawAdmin(admin.ModelAdmin):
    list_display = ('user', 'day', 'outcome', 'reward', 'created_at')
    list_filter = ('outcome', 'day')
    search_fields = ('user__display_name',)
    date_hierarchy = 'day'

@admin.register(Gift)
class GiftAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', 'amount', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('sender__display_name', 'recipient__display_name')
    autocomplete_fields = ('sender', 'recipient')
    exclude = ('request_id',)

@admin.register(DemoPayment)
class DemoPaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'package', 'created_at')
    list_filter = ('package',)
    search_fields = ('user__display_name',)
    exclude = ('request_id',)
