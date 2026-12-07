"""Microservicio ms-recomendador (puerto 8002 por defecto).

Expone solo el motor ML (garantia_model.joblib) + 3 reglas de negocio, sin
acceso directo a SQLite. Si recibe `producto_id` sin precio/categoría,
consulta a ms-tienda por HTTP.

Uso:  python servicios/recomendador_http.py
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import error as urlerror
from urllib import request as urlrequest

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from tienda.services import EvaluadorGarantiaService, motor_activo

TIENDA_URL = os.environ.get("TIENDA_URL", "http://127.0.0.1:8001").rstrip("/")
HOST = os.environ.get("RECOMENDADOR_HOST", "0.0.0.0")
PORT = int(os.environ.get("RECOMENDADOR_PORT", "8002"))


_HTTP = urlrequest.build_opener(urlrequest.ProxyHandler({}))


def _consultar_producto_http(producto_id: int) -> dict:
    with _HTTP.open(
        f"{TIENDA_URL}/api/productos/{producto_id}/", timeout=5
    ) as resp:
        return json.loads(resp.read().decode("utf-8"))


class RecomendadorHandler(BaseHTTPRequestHandler):
    def _json(self, code: int, body: dict):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.rstrip("/") == "/health":
            return self._json(200, {"servicio": "ms-recomendador", "modelo": motor_activo(), "ok": True})
        return self._json(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if self.path.rstrip("/") != "/api/recomendar":
            return self._json(404, {"error": "Ruta no encontrada"})

        try:
            largo = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
            uso = int(data["uso_previsto"])
            historial = int(data.get("historial_cliente", 0))
            if uso not in (0, 1, 2):
                raise ValueError("uso_previsto debe ser 0, 1 o 2")
            if historial < 0:
                raise ValueError("historial_cliente no puede ser negativo")

            producto_id = data.get("producto_id")
            producto_nombre = data.get("producto_nombre", "")
            if "precio" in data and "categoria" in data:
                precio = float(data["precio"])
                categoria = int(data["categoria"])
                reacondicionado = int(data.get("reacondicionado", 0))
            else:
                if producto_id is None:
                    raise KeyError("producto_id")
                producto = _consultar_producto_http(int(producto_id))
                precio = float(producto["precio"])
                categoria = int(producto["categoria"])
                producto_nombre = producto["nombre"]
                reacondicionado = int(
                    data.get("reacondicionado", int(producto["es_reacondicionado"]))
                )

            if reacondicionado not in (0, 1):
                raise ValueError("reacondicionado debe ser 0 o 1")
        except urlerror.HTTPError as exc:
            return self._json(exc.code, {"error": f"Producto no encontrado ({exc.code})"})
        except (urlerror.URLError, TimeoutError, OSError) as exc:
            return self._json(503, {"error": f"ms-tienda no disponible: {exc}"})
        except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": f"Datos inválidos: {exc}"})

        resultado = EvaluadorGarantiaService.evaluar(
            precio=precio,
            categoria=categoria,
            uso=uso,
            historial=historial,
            reacondicionado=reacondicionado,
        )
        if producto_id is not None:
            resultado["producto_id"] = int(producto_id)
        if producto_nombre:
            resultado["producto_nombre"] = producto_nombre
        return self._json(200, resultado)


if __name__ == "__main__":
    motor = motor_activo()  # precarga el mini-LLM en RAM antes de atender HTTP
    print(f"[ms-recomendador] escuchando en http://{HOST}:{PORT} (modelo={motor}, tienda={TIENDA_URL})")
    ThreadingHTTPServer((HOST, PORT), RecomendadorHandler).serve_forever()
