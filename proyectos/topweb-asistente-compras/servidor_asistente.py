"""Microservicio ms-asistente (puerto 8003 por defecto).

Expone POST /api/asistente/ y GET /health/.
Usa el mini-LLM transformer afinado (`modelo_transformer/`, RoBERTuito) cuando
está disponible, con respaldo automático a `modelo_asistente.joblib`, y consulta
datos vivos de ms-tienda (:8001) por HTTP usando el patrón Adapter.

Uso:  python servidor_asistente.py
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import error as urlerror
from urllib import request as urlrequest

from asistente import responder
from transformer_asistente import ClasificadorTransformer

TIENDA_URL = os.environ.get("TIENDA_URL", "http://127.0.0.1:8001").rstrip("/")
HOST = os.environ.get("ASISTENTE_HOST", "0.0.0.0")
PORT = int(os.environ.get("ASISTENTE_PORT", "8003"))
_HTTP = urlrequest.build_opener(urlrequest.ProxyHandler({}))

_TRANSFORMER = ClasificadorTransformer()
MODELO_ACTIVO = _TRANSFORMER if _TRANSFORMER.disponible else None
TIPO_MODELO = "transformer (robertuito)" if MODELO_ACTIVO is not None else "tfidf (fallback)"


def buscar_orden_http(folio: str) -> dict | None:
    """Adapter HTTP: consulta GET /api/ordenes/<folio>/ en ms-tienda y adapta campos."""
    try:
        with _HTTP.open(f"{TIENDA_URL}/api/ordenes/{folio}/", timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urlerror.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    return {
        "articulo": data["producto_detalle"]["nombre"],
        "garantia": data["garantia_asignada"],
        "fue_corregido": data.get("fue_corregido", False),
        "sugerencia_modelo": data.get("sugerencia_modelo"),
        "motivos_reglas": data.get("motivos_reglas", []),
    }


def listar_catalogo_http() -> list[str]:
    """Consulta GET /api/productos/ en ms-tienda y devuelve nombres con precio."""
    with _HTTP.open(f"{TIENDA_URL}/api/productos/", timeout=5) as resp:
        items = json.loads(resp.read().decode("utf-8"))
    return [f"{p['nombre']} (${float(p['precio']):.0f})" for p in items]


def adaptar_respuesta_http(salida: dict) -> dict:
    """Adapter de salida: contrato JSON estable para el Gateway y Flutter."""
    return {
        "intencion": salida["intencion"],
        "respuesta": salida["respuesta"],
        "folio": salida.get("folio"),
        "ir_a_recomendador": salida["intencion"] == "pedir_cotizacion",
    }


class AsistenteHandler(BaseHTTPRequestHandler):
    def _json(self, code: int, body: dict):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.rstrip("/") == "/health":
            return self._json(200, {"servicio": "ms-asistente", "modelo": TIPO_MODELO, "ok": True})
        return self._json(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if self.path.rstrip("/") != "/api/asistente":
            return self._json(404, {"error": "Ruta no encontrada"})

        try:
            largo = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
            mensaje = data.get("mensaje")
            if not isinstance(mensaje, str) or not mensaje.strip():
                raise ValueError("El campo 'mensaje' es obligatorio y no puede estar vacío.")
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": str(exc)})

        try:
            salida = responder(
                mensaje,
                buscar_orden=buscar_orden_http,
                listar_catalogo=listar_catalogo_http,
                modelo=MODELO_ACTIVO,
            )
        except (urlerror.URLError, TimeoutError, OSError) as exc:
            return self._json(503, {"error": f"ms-tienda no disponible: {exc}"})

        return self._json(200, adaptar_respuesta_http(salida))


if __name__ == "__main__":
    if MODELO_ACTIVO is not None:
        MODELO_ACTIVO.predict(["hola"])  # precarga en RAM para evitar timeout en la 1ra petición
    print(f"[ms-asistente] escuchando en http://{HOST}:{PORT} (modelo={TIPO_MODELO}, tienda={TIENDA_URL})")
    ThreadingHTTPServer((HOST, PORT), AsistenteHandler).serve_forever()
