"""Reglas de negocio críticas: las deben cumplir TODOS los modelos disponibles.

`test_asistente.py` ejercita la lógica de respuesta con el modelo default.
Este archivo garantiza que cambiar de clasificador (TF-IDF → transformer)
no rompa el comportamiento que ve el usuario: pedir el folio cuando falta,
canalizar al Recomendador cuando piden cotización, no responder fuera de dominio.

Si un modelo falla aquí, la suite falla: eso es intencionado.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import asistente
from transformer_asistente import ClasificadorTransformer

# Frases de las que depende el comportamiento visible del asistente.
REGLAS = [
    ("hola", "saludo"),
    ("donde esta mi pedido B4A12C3D", "rastreo_folio"),
    ("quiero rastrear un pedido", "rastreo_folio"),
    ("mi folio es GAR-1029 que paso", "rastreo_folio"),
    ("que cubre la garantia basica", "pregunta_garantias"),
    ("tienen laptops para programar", "buscar_producto"),
    ("quiero asegurar un equipo nuevo", "pedir_cotizacion"),
    ("receta de tacos al pastor", "no_se"),
]

_BERT = ClasificadorTransformer()


def clasificadores():
    """(nombre, modelo) de cada clasificador entrenado disponible."""
    yield "tfidf", asistente.obtener_modelo()
    if _BERT.disponible:
        yield "transformer", _BERT


class ReglasTodosLosModelosTestCase(unittest.TestCase):
    def test_clasifican_las_frases_criticas(self):
        for nombre, modelo in clasificadores():
            for frase, esperado in REGLAS:
                with self.subTest(modelo=nombre, frase=frase):
                    r = asistente.responder(frase, modelo=modelo)
                    self.assertEqual(
                        r["intencion"], esperado,
                        f"[{nombre}] {frase!r} → {r['intencion']}, esperado {esperado}",
                    )

    def test_rastreo_sin_folio_pide_el_dato(self):
        """Nunca debe inventar un folio ni responder con el catálogo."""
        for nombre, modelo in clasificadores():
            with self.subTest(modelo=nombre):
                r = asistente.responder("quiero rastrear un pedido", modelo=modelo)
                self.assertEqual(r["intencion"], "rastreo_folio")
                self.assertIsNone(r["folio"])
                self.assertIn("folio", r["respuesta"])

    def test_cotizacion_canaliza_al_recomendador(self):
        """Nunca debe responder con precios ni con el catálogo."""
        for nombre, modelo in clasificadores():
            with self.subTest(modelo=nombre):
                r = asistente.responder("quiero asegurar un equipo nuevo", modelo=modelo)
                self.assertEqual(r["intencion"], "pedir_cotizacion")
                self.assertIn("Recomendador", r["respuesta"])

    def test_fuera_de_dominio_no_alucina(self):
        for nombre, modelo in clasificadores():
            with self.subTest(modelo=nombre):
                r = asistente.responder("receta de tacos al pastor", modelo=modelo)
                self.assertEqual(r["intencion"], "no_se")
                self.assertIn("solo puedo resolver dudas", r["respuesta"])


if __name__ == "__main__":
    unittest.main()
