import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import asistente


class AsistenteTestCase(unittest.TestCase):
    """Pruebas de la lógica de negocio del asistente de la tienda."""

    def test_saludo_presenta_capacidades(self):
        r = asistente.responder("hola")
        self.assertEqual(r["intencion"], "saludo")
        self.assertIn("rastrear", r["respuesta"])

    def test_texto_vacio_es_fallback_seguro(self):
        r = asistente.responder("")
        self.assertEqual(r["intencion"], "no_se")
        self.assertIsNone(r["folio"])

    def test_rastreo_con_folio_y_orden_encontrada(self):
        orden = {"articulo": "Laptop Gamer 15\"", "garantia": "Total Daños/Robo"}
        r = asistente.responder(
            "donde esta mi pedido B4A12C3D",
            buscar_orden=lambda folio: orden if folio == "B4A12C3D" else None,
        )
        self.assertEqual(r["intencion"], "rastreo_folio")
        self.assertEqual(r["folio"], "B4A12C3D")
        self.assertEqual(r["orden"], orden)
        self.assertIn("Total Daños/Robo", r["respuesta"])

    def test_rastreo_sin_folio_pide_el_dato(self):
        r = asistente.responder("quiero rastrear un pedido")
        self.assertEqual(r["intencion"], "rastreo_folio")
        self.assertIsNone(r["folio"])
        self.assertIn("folio", r["respuesta"])

    def test_rastreo_con_folio_inexistente(self):
        r = asistente.responder(
            "rastrear folio 9F8E7D6C",
            buscar_orden=lambda folio: None,
        )
        self.assertEqual(r["folio"], "9F8E7D6C")
        self.assertIn("No se encontró", r["respuesta"])

    def test_no_inventa_folios_a_partir_de_palabras(self):
        # "rastrear" tiene 8 letras: sin el requisito del dígito se tomaría como folio.
        self.assertIsNone(asistente.sacar_folio("quiero rastrear un pedido"))
        self.assertIsNone(asistente.sacar_folio("que cubre la garantia basica"))
        self.assertEqual(asistente.sacar_folio("mi folio es a1b2c3d4 que paso"), "A1B2C3D4")

    def test_extrae_folio_con_formato_prefijado(self):
        # El corpus generado usa también el formato ORD-4521 / POL-9981 / GAR-1029.
        self.assertEqual(asistente.sacar_folio("donde esta mi pedido POL-9981"), "POL-9981")
        self.assertEqual(asistente.sacar_folio("mi folio es GAR-1029 que paso"), "GAR-1029")
        self.assertEqual(asistente.sacar_folio("consultar orden numero ORD-4521"), "ORD-4521")
        self.assertIsNone(asistente.sacar_folio("como programar un bucle en c++"))

    def test_pregunta_garantias_explica_los_tres_niveles(self):
        r = asistente.responder("que cubre la garantia basica")
        self.assertEqual(r["intencion"], "pregunta_garantias")
        for esperado in ("Básica", "Extendida", "Total"):
            self.assertIn(esperado, r["respuesta"])

    def test_cotizacion_redirige_al_recomendador(self):
        r = asistente.responder("quiero asegurar un equipo nuevo")
        self.assertEqual(r["intencion"], "pedir_cotizacion")
        self.assertIn("Recomendador", r["respuesta"])

    def test_buscar_producto_usa_catalogo_inyectado(self):
        r = asistente.responder(
            "tienen laptops para programar",
            listar_catalogo=lambda: ["Laptop Lenovo", "MacBook Air", "Monitor LG"],
        )
        self.assertEqual(r["intencion"], "buscar_producto")
        self.assertIn("Laptop Lenovo", r["respuesta"])

    def test_fuera_de_dominio_no_alucina(self):
        for texto in ("receta de tacos al pastor", "cual es el clima en morelia"):
            r = asistente.responder(texto)
            self.assertEqual(r["intencion"], "no_se", msg=texto)
            self.assertIn("solo puedo resolver dudas", r["respuesta"])


if __name__ == "__main__":
    unittest.main()
