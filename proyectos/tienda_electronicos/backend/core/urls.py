"""URL configuration for the tienda de electrónicos project.

Front Controller: todas las peticiones HTTP entran por aquí y se despachan
a las vistas REST de la app `tienda` bajo el prefijo /api/.
"""
from django.contrib import admin
from django.urls import include, path

from tienda.views import HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("admin/", admin.site.urls),
    path("api/", include("tienda.urls")),
]
