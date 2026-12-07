"""Rutas del microservicio ms-tienda (despachadas bajo /api/ por core.urls)."""
from django.urls import path

from .views import (
    OrdenCreateView,
    OrdenDetailFolioView,
    ProductoDetailView,
    ProductoListView,
)

urlpatterns = [
    path("productos/", ProductoListView.as_view(), name="productos-lista"),
    path(
        "productos/<int:pk>/",
        ProductoDetailView.as_view(),
        name="productos-detalle",
    ),
    path("ordenes/", OrdenCreateView.as_view(), name="crear-orden"),
    path(
        "ordenes/<str:folio>/",
        OrdenDetailFolioView.as_view(),
        name="detalle-orden-folio",
    ),
]
