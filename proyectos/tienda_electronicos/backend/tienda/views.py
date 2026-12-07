"""Vistas REST del microservicio ms-tienda (dueño exclusivo de SQLite)."""
import json
import os
from urllib import error as urlerror
from urllib import request as urlrequest

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import OrdenGarantia, Producto
from .serializers import OrdenGarantiaSerializer, ProductoSerializer

RECOMENDADOR_URL = os.environ.get("RECOMENDADOR_URL", "http://127.0.0.1:8002").rstrip("/")
_HTTP = urlrequest.build_opener(urlrequest.ProxyHandler({}))


def _llamar_recomendador(payload: dict) -> dict:
    """Llama por HTTP a ms-recomendador (:8002) para calcular garantía + reglas."""
    req = urlrequest.Request(
        f"{RECOMENDADOR_URL}/api/recomendar/",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _HTTP.open(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


class HealthView(APIView):
    """GET /health/ — verificación de vida del microservicio."""

    def get(self, request):
        return Response({"servicio": "ms-tienda", "ok": True})


class ProductoListView(APIView):
    """GET /api/productos/  — catálogo completo con búsqueda opcional ?q=."""

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        productos = Producto.objects.all().order_by("id")
        if q:
            productos = productos.filter(
                Q(nombre__icontains=q) | Q(marca__icontains=q) | Q(sku__icontains=q)
            )
        serializer = ProductoSerializer(productos, many=True)
        return Response(serializer.data)


class ProductoDetailView(APIView):
    """GET /api/productos/<id>/ — detalle de un producto."""

    def get(self, request, pk):
        producto = get_object_or_404(Producto, pk=pk)
        return Response(ProductoSerializer(producto).data)


class OrdenCreateView(APIView):
    """POST /api/ordenes/ — consulta ms-recomendador por HTTP y guarda folio."""

    def post(self, request):
        data = request.data
        try:
            producto_id = int(data["producto_id"])
            uso = int(data["uso_previsto"])
            historial = int(data.get("historial_cliente", 0))
            if uso not in (0, 1, 2):
                raise ValueError("uso_previsto debe ser 0, 1 o 2")
            if historial < 0:
                raise ValueError("historial_cliente no puede ser negativo")
            producto = get_object_or_404(Producto, pk=producto_id)
            reacondicionado = int(
                data.get("reacondicionado", int(producto.es_reacondicionado))
            )
            if reacondicionado not in (0, 1):
                raise ValueError("reacondicionado debe ser 0 o 1")
        except (KeyError, ValueError, TypeError) as exc:
            return Response(
                {"error": f"Datos inválidos: {exc}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            resultado = _llamar_recomendador(
                {
                    "precio": float(producto.precio),
                    "categoria": producto.categoria,
                    "uso_previsto": uso,
                    "historial_cliente": historial,
                    "reacondicionado": reacondicionado,
                }
            )
        except (urlerror.URLError, TimeoutError, OSError) as exc:
            return Response(
                {"error": f"Microservicio recomendador no disponible: {exc}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        orden = OrdenGarantia.objects.create(
            producto=producto,
            uso_previsto=uso,
            historial_cliente=historial,
            sugerencia_modelo=resultado["sugerencia_modelo"],
            garantia_asignada=resultado["clase_recomendada"],
            confianza=resultado["confianza"],
            fue_corregido=resultado["corregido"],
            motivos_reglas=resultado["motivos_reglas"],
            ranking_alternativas=resultado["ranking"],
        )
        return Response(
            OrdenGarantiaSerializer(orden).data, status=status.HTTP_201_CREATED
        )


class OrdenDetailFolioView(APIView):
    """GET /api/ordenes/<folio>/ — consulta de estatus por folio corto."""

    def get(self, request, folio):
        orden = get_object_or_404(OrdenGarantia, folio=folio.upper())
        return Response(OrdenGarantiaSerializer(orden).data)
