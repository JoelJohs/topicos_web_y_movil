from pathlib import Path
import joblib
import re

# Folio/orden: 8 a 12 caracteres alfanuméricos con al menos un dígito, o el
# formato prefijado de la tienda (ORD-4521, POL-9981, GAR-1029).
# Sin el requisito del dígito, palabras comunes de 8+ letras (garantia,
# rastrear, electronicos) se confundirían con un folio inventado.
FOLIO_REGEX = re.compile(
    r"\b(([A-Z]{2,4}-\d{3,6})|((?=[A-Z0-9]*\d)[A-Z0-9]{8,12}))\b", re.I
)
_ruta = Path(__file__).resolve().parent / "modelo_asistente.joblib"
_modelo = None


def obtener_modelo():
    global _modelo
    if _modelo is None:
        if not _ruta.exists():
            raise FileNotFoundError(
                f"No existe {_ruta.name}. Ejecuta primero: python entrenar_asistente.py"
            )
        _modelo = joblib.load(_ruta)
    return _modelo


def sacar_folio(texto: str):
    m = FOLIO_REGEX.search(texto or "")
    return m.group(1).upper() if m else None


def responder(texto: str, buscar_orden=None, listar_catalogo=None, modelo=None):
    """Devuelve la intención detectada y la respuesta del dominio.

    `modelo` es opcional: cualquier objeto con `.predict([texto])` sirve
    (el pipeline TF-IDF por defecto, o `ClasificadorTransformer`).
    """
    texto = (texto or "").strip()
    if not texto:
        return {"intencion": "no_se", "respuesta": "Por favor escribe tu duda sobre garantías o compras.", "folio": None}

    clasificador = modelo if modelo is not None else obtener_modelo()
    intencion = clasificador.predict([texto])[0]
    folio = sacar_folio(texto)

    if intencion == "saludo":
        return {
            "intencion": intencion,
            "respuesta": "¡Hola! Soy el asistente de la tienda. Puedo ayudarte a rastrear tu orden/póliza, resolver dudas sobre tipos de garantía o buscar electrónicos.",
            "folio": folio,
        }

    if intencion == "rastreo_folio":
        if not folio:
            return {
                "intencion": intencion,
                "respuesta": "Por favor incluye tu folio o número de orden (ejemplo: 8A1B2C3D) para revisar el estatus de tu garantía.",
                "folio": None,
            }
        orden = buscar_orden(folio) if buscar_orden else None
        if not orden:
            return {
                "intencion": intencion,
                "respuesta": f"No se encontró ninguna orden o póliza con el folio {folio}.",
                "folio": folio,
            }
        detalle = (
            f"Orden {folio}: Artículo '{orden.get('articulo')}' con nivel de "
            f"cobertura '{orden.get('garantia')}'."
        )
        if orden.get("fue_corregido"):
            motivos = "; ".join(orden.get("motivos_reglas") or [])
            detalle += (
                f" El modelo sugirió {orden.get('sugerencia_modelo')}, pero se "
                f"ajustó por regla de negocio: {motivos}"
            )
        return {
            "intencion": intencion,
            "respuesta": detalle,
            "folio": folio,
            "orden": orden,
        }

    if intencion == "pregunta_garantias":
        return {
            "intencion": intencion,
            "respuesta": "Manejamos 3 niveles: 1) Garantía Básica (fábrica 12 meses), 2) Extendida (24-36 meses mano de obra y piezas), y 3) Total Daños/Robo (cubre caídas accidentales, derrame de líquidos y robo).",
            "folio": folio,
        }

    if intencion == "pedir_cotizacion":
        return {
            "intencion": intencion,
            "respuesta": "Para calcular el nivel de garantía o seguro exacto requiero el precio del equipo, categoría y si es reacondicionado. Usa la pestaña del Recomendador para obtener la cotización calculada por el modelo.",
            "folio": folio,
        }

    if intencion == "buscar_producto":
        catalogo = listar_catalogo() if listar_catalogo else []
        nombres = ", ".join(catalogo[:5]) if catalogo else "Laptops, Smartphones, Monitores y Periféricos"
        return {
            "intencion": intencion,
            "respuesta": f"Disponibles en tienda: {nombres}.",
            "folio": folio,
        }

    return {
        "intencion": "no_se",
        "respuesta": "Disculpa, solo puedo resolver dudas sobre compras, garantías y catálogo de nuestra tienda de electrónicos.",
        "folio": folio,
    }
