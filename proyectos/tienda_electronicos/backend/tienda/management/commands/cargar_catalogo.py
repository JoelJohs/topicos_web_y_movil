"""Carga productos de prueba en SQLite (idempotente: update_or_create por SKU)."""
from django.core.management.base import BaseCommand

from tienda.models import Producto


class Command(BaseCommand):
    help = "Carga productos de prueba en SQLite"

    def handle(self, *args, **kwargs):
        items = [
            (
                "LAP-001",
                "Laptop ThinkPad X1 Carbon",
                "Lenovo",
                "Ultrabook empresarial 16GB RAM, 512GB SSD",
                24500.00,
                0,
                False,
                8,
            ),
            (
                "LAP-002",
                "MacBook Air M2 (Reacondicionada)",
                "Apple",
                "Equipo certificado grado A, 8GB RAM, 256GB",
                13800.00,
                0,
                True,
                4,
            ),
            (
                "CEL-003",
                "Smartphone Galaxy S24",
                "Samsung",
                "Pantalla AMOLED 6.2 pulgadas, 256GB",
                17999.00,
                0,
                False,
                15,
            ),
            (
                "MON-004",
                "Monitor Gamer 27'' 165Hz",
                "ASUS",
                "Panel IPS 1ms QHD para escritorio",
                6400.00,
                1,
                False,
                12,
            ),
            (
                "TV-005",
                "Pantalla Smart TV 55'' 4K",
                "LG",
                "Televisor UHD webOS HDR10",
                9800.00,
                1,
                False,
                6,
            ),
            (
                "PER-006",
                "Mouse Inalámbrico MX Master 3S",
                "Logitech",
                "Sensor 8000 DPI silencioso",
                1850.00,
                2,
                False,
                25,
            ),
            (
                "PER-007",
                "Audífonos Bluetooth WH-CH720N (Reacond.)",
                "Sony",
                "Cancelación activa de ruido",
                1450.00,
                2,
                True,
                9,
            ),
        ]
        for sku, nombre, marca, desc, precio, cat, reac, stock in items:
            Producto.objects.update_or_create(
                sku=sku,
                defaults={
                    "nombre": nombre,
                    "marca": marca,
                    "descripcion": desc,
                    "precio": precio,
                    "categoria": cat,
                    "es_reacondicionado": reac,
                    "stock": stock,
                },
            )
        self.stdout.write(
            self.style.SUCCESS("Catálogo de electrónicos cargado correctamente.")
        )
