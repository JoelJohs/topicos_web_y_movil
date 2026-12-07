"""Demo interactiva del asistente de la tienda de electrónicos.

Uso:
    python demo.py                 # baseline TF-IDF (default)
    python demo.py --transformer   # modelo transformer fine-tuneado
    python demo.py --prueba        # corrida automática con frases de ejemplo

Las órdenes y el catálogo son un simulacro en memoria, para que se vea el
rastreo funcionando sin necesidad de base de datos.
"""
import argparse
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from asistente import responder

# --- Simulacro de dominio (aquí iría la BD real) --------------------------
ORDENES = {
    "B4A12C3D": {"articulo": 'Laptop Gamer 15"', "garantia": "Total Daños/Robo"},
    "9F8E7D6C": {"articulo": "iPhone 14 128GB", "garantia": "Extendida 24 meses"},
    "5A6B7C8D": {"articulo": "Monitor LG 27\" 4K", "garantia": "Básica 12 meses"},
    "GAR-1029": {"articulo": "MacBook Air M2", "garantia": "Extendida 36 meses"},
}

CATALOGO = [
    "MacBook Air M2",
    "iPhone 14 128GB",
    'Monitor LG 27" 4K',
    "Audífonos Sony WH-1000XM5",
    "Teclado mecánico Redragon",
]

FRASES_PRUEBA = [
    "hola",
    "donde esta mi pedido B4A12C3D",
    "quiero rastrear un pedido",
    "que cubre la garantia basica",
    "tienen laptops para programar",
    "quiero asegurar un equipo nuevo",
    "mi folio es GAR-1029 que paso",
    "receta de tacos al pastor",
]


def buscar_orden(folio):
    return ORDENES.get(folio)


def listar_catalogo():
    return CATALOGO


def mostrar(respuesta):
    folio = respuesta["folio"]
    print(f"     [{respuesta['intencion']}]"
          + (f"  folio={folio}" if folio else ""))
    print(f"asistente > {respuesta['respuesta']}\n")


def main():
    ap = argparse.ArgumentParser(description="Demo del asistente")
    ap.add_argument("--transformer", action="store_true",
                    help="usar el mini-LLM en vez del TF-IDF")
    ap.add_argument("--prueba", action="store_true",
                    help="correr una tanda de frases y salir")
    args = ap.parse_args()

    modelo = None
    nombre = "TF-IDF + LogisticRegression"
    if args.transformer:
        from transformer_asistente import ClasificadorTransformer
        bert = ClasificadorTransformer()
        if not bert.disponible:
            print("No hay modelo transformer. Ejecuta: python entrenar_transformer.py")
            return
        modelo, nombre = bert, "RoBERTuito fine-tuneado"

    print("=" * 70)
    print(f"  Asistente de la tienda de electrónicos — modelo: {nombre}")
    print("  Escribe 'salir' para terminar.")
    print("=" * 70, "\n")

    if args.prueba:
        for frase in FRASES_PRUEBA:
            print(f"tú > {frase}")
            mostrar(responder(frase, buscar_orden=buscar_orden,
                              listar_catalogo=listar_catalogo, modelo=modelo))
        return

    while True:
        try:
            texto = input("tú > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not texto:
            continue
        if texto.lower() in {"salir", "exit", "quit"}:
            break
        mostrar(responder(texto, buscar_orden=buscar_orden,
                          listar_catalogo=listar_catalogo, modelo=modelo))


if __name__ == "__main__":
    main()
