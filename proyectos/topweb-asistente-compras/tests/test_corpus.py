import csv
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "preguntas_comprador.csv"

INTENCIONES = {
    "saludo",
    "rastreo_folio",
    "pregunta_garantias",
    "buscar_producto",
    "pedir_cotizacion",
    "no_se",
}


def cargar():
    with open(CSV, encoding="utf-8", newline="") as fh:
        filas = list(csv.reader(fh))
    return filas[0], [tuple(f) for f in filas[1:]]


class CorpusTestCase(unittest.TestCase):
    """El dataset es el entregable: si se rompe, no sirve entrenar."""

    def test_encabezado_y_campos(self):
        cabecera, filas = cargar()
        self.assertEqual(cabecera, ["texto", "intencion"])
        malas = [f for f in filas if len(f) != 2]
        self.assertEqual(malas, [], f"filas con comas sin comillar: {malas[:3]}")

    def test_volumen_minimo(self):
        """El enunciado pide 300+ ejemplos y 50+ por intención."""
        _, filas = cargar()
        conteo = Counter(i for _, i in filas)
        self.assertGreaterEqual(len(filas), 300)
        for intencion in INTENCIONES:
            self.assertGreaterEqual(conteo[intencion], 50, f"{intencion}: {conteo[intencion]}")

    def test_sin_duplicados_ni_etiquetas_raras(self):
        _, filas = cargar()
        textos = [t for t, _ in filas]
        self.assertEqual(len(textos), len(set(textos)), "hay frases repetidas")
        desconocidas = set(i for _, i in filas) - INTENCIONES
        self.assertEqual(desconocidas, set(), f"etiquetas fuera de la taxonomía: {desconocidas}")

    def test_frases_originales_conservadas(self):
        """Las frases del enunciado no se pierden al regenerar el corpus."""
        _, filas = cargar()
        textos = set(t for t, _ in filas)
        originales = [
            "hola",
            "donde esta mi pedido B4A12C3D",
            "que cubre la garantia basica",
            "tienen laptops para programar",
            "quiero asegurar un equipo nuevo",
            "receta de tacos al pastor",
        ]
        faltan = [t for t in originales if t not in textos]
        self.assertEqual(faltan, [], f"desaparecieron: {faltan}")


if __name__ == "__main__":
    unittest.main()
