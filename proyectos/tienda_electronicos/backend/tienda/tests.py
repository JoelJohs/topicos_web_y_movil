"""Pruebas de ms-tienda (Django) y del motor de reglas de ms-recomendador.

Corren con:  python manage.py test tienda
"""
from unittest.mock import patch
from urllib.error import URLError

from django.test import TestCase

from .models import OrdenGarantia, Producto
from .services import EvaluadorGarantiaService


class CatalogoTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lap = Producto.objects.create(
            sku="T-001", nombre="Laptop Test", marca="Marca", descripcion="d",
            precio=10000, categoria=0,
        )
        cls.tv = Producto.objects.create(
            sku="T-002", nombre="Televisor Test", marca="Otra", descripcion="d",
            precio=8000, categoria=1,
        )

    def test_health(self):
        r = self.client.get("/health/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

    def test_lista_catalogo(self):
        r = self.client.get("/api/productos/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()), 2)

    def test_busqueda_por_nombre(self):
        r = self.client.get("/api/productos/", {"q": "televisor"})
        self.assertEqual(len(r.json()), 1)
        self.assertEqual(r.json()[0]["sku"], "T-002")

    def test_busqueda_por_sku(self):
        r = self.client.get("/api/productos/", {"q": "T-001"})
        self.assertEqual(len(r.json()), 1)

    def test_detalle_producto(self):
        r = self.client.get(f"/api/productos/{self.lap.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["nombre"], "Laptop Test")
        self.assertEqual(r.json()["categoria_nombre"], "Portátil / Móvil")

    def test_detalle_inexistente_404(self):
        r = self.client.get("/api/productos/99999/")
        self.assertEqual(r.status_code, 404)


class RecomendacionTestCase(TestCase):
    """Las 3 reglas de negocio del motor ML (usado por ms-recomendador)."""

    def test_regla1_reacondicionado_baja_a_basica(self):
        out = EvaluadorGarantiaService.evaluar(13800, 0, 0, 3, 1)
        self.assertEqual(out["sugerencia_modelo"], "EXTENDIDA")
        self.assertEqual(out["clase_recomendada"], "GARANTIA_BASICA")
        self.assertTrue(out["corregido"])
        self.assertTrue(any("Reacondicionado" in m for m in out["motivos_reglas"]))

    def test_regla2_alto_valor_en_calle_es_total(self):
        out = EvaluadorGarantiaService.evaluar(24500, 0, 1, 3, 0)
        self.assertEqual(out["sugerencia_modelo"], "EXTENDIDA")
        self.assertEqual(out["clase_recomendada"], "TOTAL_DANOS_ROBO")
        self.assertTrue(out["corregido"])
        self.assertTrue(any("Riesgo Alto" in m for m in out["motivos_reglas"]))

    def test_regla3_lealtad_upgrade_a_extendida(self):
        out = EvaluadorGarantiaService.evaluar(1850, 2, 0, 12, 0)
        self.assertEqual(out["sugerencia_modelo"], "GARANTIA_BASICA")
        self.assertEqual(out["clase_recomendada"], "EXTENDIDA")
        self.assertTrue(out["corregido"])
        self.assertTrue(any("Lealtad" in m for m in out["motivos_reglas"]))

    def test_sin_correccion_cuando_no_aplica_regla(self):
        out = EvaluadorGarantiaService.evaluar(24500, 0, 0, 3, 0)
        self.assertFalse(out["corregido"])
        self.assertEqual(out["motivos_reglas"], [])

    def test_ranking_suma_aprox_uno(self):
        out = EvaluadorGarantiaService.evaluar(13800, 0, 0, 3, 1)
        self.assertAlmostEqual(
            sum(i["probabilidad"] for i in out["ranking"]), 1.0, places=2
        )


def _mock_recomendador(payload):
    return EvaluadorGarantiaService.evaluar(
        precio=payload["precio"],
        categoria=payload["categoria"],
        uso=payload["uso_previsto"],
        historial=payload["historial_cliente"],
        reacondicionado=payload["reacondicionado"],
    )


class OrdenTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.p = Producto.objects.create(
            sku="O-001", nombre="Laptop Refurb", marca="M", descripcion="d",
            precio=13800, categoria=0, es_reacondicionado=True,
        )

    @patch("tienda.views._llamar_recomendador", side_effect=_mock_recomendador)
    def _crear_orden(self, _mock, extra=None):
        body = {"producto_id": self.p.id, "uso_previsto": 0, "historial_cliente": 3}
        if extra:
            body.update(extra)
        return self.client.post(
            "/api/ordenes/", body, content_type="application/json"
        )

    def test_crear_orden_devuelve_folio_de_8(self):
        r = self._crear_orden()
        self.assertEqual(r.status_code, 201)
        folio = r.json()["folio"]
        self.assertEqual(len(folio), 8)
        self.assertTrue(folio.isalnum() and folio.isupper())

    def test_crear_orden_ignora_recomendacion_manipulada_del_cliente(self):
        r = self._crear_orden(
            extra={"clase_recomendada": "TOTAL_DANOS_ROBO", "confianza": 0.99}
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["garantia_asignada"], "GARANTIA_BASICA")
        self.assertTrue(r.json()["fue_corregido"])

    def test_crear_orden_datos_invalidos_400(self):
        r = self.client.post("/api/ordenes/", {"uso_previsto": 0}, content_type="application/json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post(
            "/api/ordenes/",
            {"producto_id": self.p.id, "uso_previsto": 9},
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 400)

    @patch("tienda.views._llamar_recomendador", side_effect=URLError("caído"))
    def test_crear_orden_devuelve_503_si_recomendador_esta_caido(self, _mock):
        r = self.client.post(
            "/api/ordenes/",
            {"producto_id": self.p.id, "uso_previsto": 0, "historial_cliente": 3},
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 503)

    def test_consultar_por_folio(self):
        folio = self._crear_orden().json()["folio"]
        r = self.client.get(f"/api/ordenes/{folio}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["garantia_asignada"], "GARANTIA_BASICA")
        self.assertTrue(r.json()["fue_corregido"])
        self.assertEqual(r.json()["producto_detalle"]["nombre"], "Laptop Refurb")

    def test_consultar_folio_inexistente_404(self):
        r = self.client.get("/api/ordenes/ZZZZ9999/")
        self.assertEqual(r.status_code, 404)

    def test_folio_es_unico(self):
        f1 = self._crear_orden().json()["folio"]
        f2 = self._crear_orden().json()["folio"]
        self.assertNotEqual(f1, f2)
        self.assertEqual(OrdenGarantia.objects.count(), 2)
