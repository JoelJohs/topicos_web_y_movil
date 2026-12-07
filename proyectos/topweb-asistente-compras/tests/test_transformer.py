import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import asistente
from transformer_asistente import ClasificadorTransformer

MODELO_OK = (ROOT / "modelo_transformer" / "config.json").exists()
TAXONOMIA = {
    "saludo",
    "rastreo_folio",
    "pregunta_garantias",
    "buscar_producto",
    "pedir_cotizacion",
    "no_se",
}


@unittest.skipUnless(MODELO_OK, "modelo_transformer no entrenado: python entrenar_transformer.py")
class TransformerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bert = ClasificadorTransformer()

    def test_misma_interfaz_que_sklearn(self):
        """predict() debe devolver una lista de etiquetas, igual que el pipeline TF-IDF."""
        frases = ["hola", "que cubre la garantia basica", "receta de tacos al pastor"]
        preds = self.bert.predict(frases)
        self.assertIsInstance(preds, list)
        self.assertEqual(len(preds), len(frases))
        self.assertTrue(all(isinstance(p, str) for p in preds))
        self.assertTrue(set(preds) <= TAXONOMIA, preds)

    def test_integra_con_el_asistente(self):
        """responder() funciona igual de bien con el transformador inyectado."""
        r = asistente.responder("que cubre la garantia basica", modelo=self.bert)
        self.assertIn(r["intencion"], TAXONOMIA)
        self.assertIn("respuesta", r)

    def test_generaliza_fuera_del_corpus(self):
        """Piso mínimo sobre frases que no estuvieron en el entrenamiento."""
        with (ROOT / "eval_generalizacion.csv").open(encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))
        preds = self.bert.predict([r["texto"] for r in filas])
        acc = sum(p == r["intencion"] for p, r in zip(preds, filas)) / len(filas)
        self.assertGreaterEqual(
            acc, 0.70,
            f"solo {acc:.0%} sobre eval_generalizacion.csv; el transformer no generaliza",
        )


if __name__ == "__main__":
    unittest.main()
