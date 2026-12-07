"""Modelos de la tienda de electrónicos: catálogo y órdenes de garantía."""
import uuid

from django.db import models


def generar_folio():
    """Folio corto único de 8 caracteres hex en mayúsculas (ej. A1B2C3D4)."""
    return uuid.uuid4().hex[:8].upper()


class Producto(models.Model):
    CATEGORIAS = [
        (0, "Portátil / Móvil"),
        (1, "Pantalla / Línea Blanca"),
        (2, "Periférico / Accesorio"),
    ]

    sku = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=120)
    marca = models.CharField(max_length=60)
    descripcion = models.TextField()
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    categoria = models.IntegerField(choices=CATEGORIAS)
    es_reacondicionado = models.BooleanField(default=False)
    stock = models.PositiveIntegerField(default=10)

    def __str__(self):
        return f"{self.sku} - {self.nombre}"


class OrdenGarantia(models.Model):
    folio = models.CharField(
        max_length=12, primary_key=True, default=generar_folio, editable=False
    )
    producto = models.ForeignKey(
        Producto, on_delete=models.PROTECT, related_name="ordenes"
    )
    uso_previsto = models.IntegerField()
    historial_cliente = models.IntegerField(default=0)

    # Auditoría de la recomendación IA + Reglas
    sugerencia_modelo = models.CharField(max_length=40)
    garantia_asignada = models.CharField(max_length=40)
    confianza = models.FloatField()
    fue_corregido = models.BooleanField(default=False)
    motivos_reglas = models.JSONField(default=list)
    ranking_alternativas = models.JSONField(default=list)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Folio {self.folio} | {self.producto.nombre} -> {self.garantia_asignada}"
