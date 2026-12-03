from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # /admin/ — стандартная админка Django для управления данными.
    path("admin/", admin.site.urls),
    # Всё остальное — в приложении garden. Пустой префикс означает,
    # что адреса из garden/urls.py доступны от корня сайта.
    path("", include("garden.urls")),
]