"""Serializers DRF: DTOs que desacoplan SQLite del contrato JSON de Flutter."""
from rest_framework import serializers

from .models import OrdenGarantia, Producto


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(
        source="get_categoria_display", read_only=True
    )

    class Meta:
        model = Producto
        fields = [
            "id",
            "sku",
            "nombre",
            "marca",
            "descripcion",
            "precio",
            "categoria",
            "categoria_nombre",
            "es_reacondicionado",
            "stock",
        ]


class OrdenGarantiaSerializer(serializers.ModelSerializer):
    producto_detalle = ProductoSerializer(source="producto", read_only=True)

    class Meta:
        model = OrdenGarantia
        fields = [
            "folio",
            "producto",
            "producto_detalle",
            "uso_previsto",
            "historial_cliente",
            "sugerencia_modelo",
            "garantia_asignada",
            "confianza",
            "fue_corregido",
            "motivos_reglas",
            "ranking_alternativas",
            "fecha_registro",
        ]
