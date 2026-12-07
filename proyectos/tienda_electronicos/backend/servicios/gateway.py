"""API Gateway (puerto 8000 por defecto) — único punto de entrada para Flutter.

Enruta cada prefijo al microservicio correspondiente y agrega CORS para
navegadores en red local:
  /api/productos* , /api/ordenes* -> ms-tienda       (8001)
  /api/recomendar*                -> ms-recomendador (8002)
  /api/asistente*                 -> ms-asistente    (8003)

Uso:  python servicios/gateway.py
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import error as urlerror
from urllib import request as urlrequest

_HTTP = urlrequest.build_opener(urlrequest.ProxyHandler({}))

HOST = os.environ.get("GATEWAY_HOST", "0.0.0.0")
PORT = int(os.environ.get("GATEWAY_PORT", "8000"))

DESTINOS = {
    "/api/productos": os.environ.get("TIENDA_URL", "http://127.0.0.1:8001").rstrip("/"),
    "/api/ordenes": os.environ.get("TIENDA_URL", "http://127.0.0.1:8001").rstrip("/"),
    "/api/recomendar": os.environ.get("RECOMENDADOR_URL", "http://127.0.0.1:8002").rstrip("/"),
    "/api/asistente": os.environ.get("ASISTENTE_URL", "http://127.0.0.1:8003").rstrip("/"),
}


def _resolver_destino(path: str) -> str | None:
    for prefijo, base in DESTINOS.items():
        if path.startswith(prefijo):
            return base
    return None


class GatewayHandler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _responder(self, code: int, raw: bytes, content_type="application/json; charset=utf-8"):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self._responder(200, b"")

    def _reenviar(self, method: str):
        if method == "GET" and self.path.rstrip("/") == "/health":
            payload = json.dumps({"servicio": "api-gateway", "ok": True}).encode("utf-8")
            return self._responder(200, payload)

        base = _resolver_destino(self.path)
        if not base:
            payload = json.dumps({"error": "Ruta no registrada en Gateway"}).encode("utf-8")
            return self._responder(404, payload)

        body = None
        headers = {}
        if method == "POST":
            largo = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(largo)
            headers["Content-Type"] = self.headers.get("Content-Type", "application/json")

        req = urlrequest.Request(f"{base}{self.path}", data=body, headers=headers, method=method)
        try:
            with _HTTP.open(req, timeout=5) as resp:
                self._responder(
                    resp.status,
                    resp.read(),
                    resp.headers.get("Content-Type", "application/json; charset=utf-8"),
                )
        except urlerror.HTTPError as exc:
            self._responder(
                exc.code,
                exc.read(),
                exc.headers.get("Content-Type", "application/json; charset=utf-8"),
            )
        except (urlerror.URLError, TimeoutError, OSError) as exc:
            payload = json.dumps(
                {"error": f"Servicio destino no disponible ({base}): {exc}"}
            ).encode("utf-8")
            self._responder(503, payload)

    def do_GET(self):
        self._reenviar("GET")

    def do_POST(self):
        self._reenviar("POST")


if __name__ == "__main__":
    print(f"[api-gateway] escuchando en http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), GatewayHandler).serve_forever()
