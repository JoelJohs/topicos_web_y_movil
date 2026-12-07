"""Toma las capturas del flujo completo del Proyecto 1 y Proyecto 2 (con microservicios).

  Proyecto 1: entradas -> recomendación -> reglas -> registro -> folio -> consulta
  Proyecto 2: chat saludo -> chat folio real -> chat dominio/cotización -> chat fuera de dominio

Cómo funciona:
- Flutter web pinta en canvas; este script carga la app con `?a11y=1`
  (hook de main.dart que activa el árbol de semántica) para localizar
  botones y textos reales, y usa el `<input>` HTML que Flutter posiciona
  sobre los TextField para escribir.
- Verifica las respuestas HTTP reales a través del API Gateway (:8000).
- Cada paso guarda su PNG numerado en capturas/ (01..06 P1, 07..10 P2).

Requiere:
  - microservicios + gateway corriendo:  ./iniciar_microservicios.sh
  - app web corriendo en http://127.0.0.1:8080:
      cd tienda_electronicos/mobile && flutter run -d web-server --web-hostname 127.0.0.1 --web-port 8080
  - playwright:  uv run --with playwright playwright install firefox

Uso:
  uv run --with playwright python tienda_electronicos/capturas/tomar_capturas.py
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

WEB = "http://127.0.0.1:8080/?a11y=1"
SALIDA = Path(__file__).resolve().parent
VIEWPORT = {"width": 420, "height": 900}  # formato celular

PRODUCTO = "MacBook Air M2 (Reacondicionada)"  # caso: reacondicionado (Regla 1)


def main():
    with sync_playwright() as p:
        browser = p.firefox.launch()
        page = browser.new_page(viewport=VIEWPORT)
        page.set_default_timeout(30000)

        # Éxito de registro/consulta/chat confirmado por la respuesta HTTP real
        # (la semántica se invalida tras algunos POST; el canvas no).
        red = {"folio": None, "consulta": False, "chat": []}

        def _al_recibir(respuesta):
            try:
                if "/api/ordenes/" in respuesta.url:
                    if respuesta.request.method == "POST":
                        m = re.search(r'"folio"\s*:\s*"([0-9A-Fa-f]+)"',
                                      respuesta.text() or "")
                        if m:
                            red["folio"] = m.group(1)
                    elif respuesta.request.method == "GET":
                        red["consulta"] = True
                elif "/api/asistente/" in respuesta.url and respuesta.request.method == "POST":
                    data = json.loads(respuesta.text() or "{}")
                    red["chat"].append((respuesta.status, data))
            except Exception:
                pass  # body no disponible u otro error: se reintenta abajo

        page.on("response", _al_recibir)

        def capturar(nombre, descripcion):
            # viewport (420x900): la captura full-page incluiría el desbord
            # invisible del engine (elemento hidden de medición de fuentes)
            ruta = SALIDA / nombre
            page.screenshot(path=str(ruta))
            print(f"  [{descripcion}] -> {ruta.name}")

        def boton(texto):
            """Botón de la capa de semántica cuyo contenido contiene `texto`."""
            return page.get_by_role("button", name=re.compile(re.escape(texto))).first

        def clic_hasta(locator, esperado, descripcion=""):
            """Clic con reintento: el tap sintético a veces no llega al engine
            de Flutter (intermitente); se reintenta hasta que aparezca `esperado`."""
            for intento in range(4):
                locator.click()
                try:
                    esperado.wait_for(timeout=6000)
                    return
                except PWTimeout:
                    print(f"     clic sin efecto ({descripcion}), reintento {intento + 1}")
            esperado.wait_for()  # lanza el timeout real

        def campo_busqueda(valor):
            """El input proxy de Flutter solo es visible con el campo enfocado:
            se enfoca con clic (posición fija del buscador) y luego se escribe."""
            page.mouse.click(210, 92)
            page.wait_for_timeout(400)
            page.keyboard.press("Control+a")
            if valor:
                page.keyboard.type(valor, delay=40)
            else:
                page.keyboard.press("Backspace")
            page.keyboard.press("Enter")
            page.wait_for_timeout(1200)

        def escribir_en_campo(x, y, valor):
            """Los TextField no exponen su label en la semántica; se enfocan por
            posición fija (viewport 420x900 con layout determinista) y se escribe
            en el input proxy de Flutter."""
            page.mouse.click(x, y)
            page.wait_for_timeout(500)
            page.keyboard.press("Control+a")
            page.keyboard.type(valor, delay=40)
            page.keyboard.press("Tab")  # aplica el valor y suelta el foco
            page.wait_for_timeout(400)

        # --- 1. Catálogo ------------------------------------------------
        print("1) Catálogo...")
        page.goto(WEB)
        page.get_by_text("Electrónicos & Garantías").wait_for()
        page.wait_for_timeout(3000)  # carga del backend
        n = page.get_by_role("button", name=re.compile(r"\$")).count()
        print(f"     {n} productos en lista")
        capturar("01_catalogo.png", "catálogo (lista + búsqueda)")

        # --- 2. Búsqueda -------------------------------------------------
        print("2) Búsqueda...")
        campo_busqueda("MacBook")
        assert page.get_by_role("button", name=re.compile("ThinkPad")).count() == 0, \
            "la búsqueda no filtró"
        capturar("02_busqueda.png", "búsqueda en el catálogo")

        # --- 3. Detalle + formulario (entradas) --------------------------
        print("3) Detalle + formulario...")
        campo_busqueda("")
        par = page.get_by_text("Parámetros para el Recomendador de Garantía")
        clic_hasta(boton(PRODUCTO), par, "abrir detalle")
        page.wait_for_timeout(800)
        escribir_en_campo(210, 313, "3")  # campo "Compras previas del cliente"
        capturar("03_formulario_entradas.png",
                 "entradas: uso Oficina, historial 3, reacondicionado")

        # --- 4. Recomendación + corrección por reglas --------------------
        print("4) Recomendación...")
        dec = page.get_by_text("DECISIÓN FINAL ASIGNADA")
        clic_hasta(boton("Calcular Nivel de Garantía"), dec, "calcular")
        page.wait_for_timeout(600)
        capturar("04_recomendacion_reglas.png",
                 "recomendación corregida por la Regla 1")

        # --- 5. Registro y folio -----------------------------------------
        print("5) Registro + folio...")
        for intento in range(4):
            try:
                boton("Confirmar Orden y Generar Folio").click(timeout=6000)
            except PWTimeout:
                pass  # botón ya reemplazado por la card: registro en curso
            for _ in range(24):  # hasta ~12 s esperando el 201
                page.wait_for_timeout(500)
                if red["folio"]:
                    break
            if red["folio"]:
                break
            print(f"     clic sin efecto (confirmar), reintento {intento + 1}")
        assert red["folio"], "no llegó el POST /api/ordenes/"
        folio = red["folio"]
        page.wait_for_timeout(1200)  # deja pintar la card con el folio
        print(f"     folio = {folio}  (semántica card: "
              f"{page.get_by_text('ORDEN REGISTRADA').count()})")
        capturar("05_registro_folio.png", "registro y folio")

        # --- 6. Consulta por folio (GET) ----------------------------------
        print("6) Consulta por folio...")
        # recarga: tras el POST la capa de semántica queda stale; una carga
        # nueva regenera el árbol y vuelve a localizables los botones
        page.goto(WEB)
        page.get_by_text("Electrónicos & Garantías").wait_for()
        page.wait_for_timeout(3000)  # carga del catálogo
        dlg = page.get_by_text("Consultar Orden por Folio")
        clic_hasta(boton("Consultar Folio"), dlg, "abrir diálogo folio")
        page.wait_for_timeout(600)
        # TextField del diálogo: sin label en la semántica; se enfoca por la
        # posición del rectángulo del título (+ desplazamiento) y se escribe
        # en el input proxy, verificando que el valor aterrice en él.
        caja = dlg.last.bounding_box()
        assert caja, "sin caja para el título del diálogo"
        cx = caja["x"] + caja["width"] / 2
        cy = caja["y"] + caja["height"]
        escrito = False
        for dy in (44, 70, 24, 95):
            page.mouse.click(cx, cy + dy)
            page.wait_for_timeout(450)
            page.keyboard.press("Control+a")
            page.keyboard.type(folio, delay=40)
            valores = page.locator("input").evaluate_all(
                "els => els.map(e => e.value)")
            if folio in valores:
                escrito = True
                break
        assert escrito, f"el folio no entró al campo (valores={valores})"
        for intento in range(4):
            try:
                boton("Buscar").click(timeout=6000)
            except PWTimeout:
                pass  # diálogo ya cerrado: el GET salió
            for _ in range(20):  # hasta ~10 s
                page.wait_for_timeout(500)
                if red["consulta"]:
                    break
            if red["consulta"]:
                break
            print(f"     clic sin efecto (buscar), reintento {intento + 1}")
        assert red["consulta"], "no llegó el GET /api/ordenes/<folio>/"
        page.wait_for_timeout(1000)  # deja pintar el diálogo de resultado
        print(f"     consulta OK (semántica resultado: "
              f"{page.get_by_text('Garantía asignada:').count()})")
        capturar("06_consulta_folio.png", "GET /api/ordenes/<folio>/")

        # --- Proyecto 2: Chat del Asistente (07..10) ----------------------
        def abrir_chat():
            page.goto(WEB)
            page.get_by_text("Electrónicos & Garantías").wait_for()
            page.wait_for_timeout(2000)
            titulo_chat = page.get_by_role("heading", name="Asistente de Compras")
            clic_hasta(boton("Asistente de Compras"), titulo_chat, "abrir chat")
            page.wait_for_timeout(800)

        def enviar_chat(mensaje, intencion_esperada):
            antes = len(red["chat"])
            # El campo del chat está abajo en el viewport 420x900
            for y in (858, 845, 870):
                page.mouse.click(180, y)
                page.wait_for_timeout(400)
                page.keyboard.press("Control+a")
                page.keyboard.type(mensaje, delay=25)
                valores = page.locator("input").evaluate_all(
                    "els => els.map(e => e.value)")
                if any(mensaje in v for v in valores):
                    break
            page.keyboard.press("Enter")
            for _ in range(20):
                page.wait_for_timeout(400)
                if len(red["chat"]) > antes:
                    break
            if len(red["chat"]) == antes:
                boton("Enviar").click()
                for _ in range(20):
                    page.wait_for_timeout(400)
                    if len(red["chat"]) > antes:
                        break
            assert len(red["chat"]) > antes, f"no llegó POST /api/asistente/ para {mensaje!r}"
            status_code, data = red["chat"][-1]
            assert status_code == 200, f"HTTP {status_code}: {data}"
            assert data.get("intencion") == intencion_esperada, (
                f"esperaba {intencion_esperada}, llegó {data}"
            )
            page.wait_for_timeout(900)
            return data

        print("7) Chat — saludo...")
        abrir_chat()
        enviar_chat("hola buenas tardes", "saludo")
        capturar("07_chat_saludo.png", "chat: saludo")

        print("8) Chat — consulta con folio real...")
        r_folio = enviar_chat(f"donde esta mi pedido {folio}", "rastreo_folio")
        assert "Regla Reacondicionado" in r_folio["respuesta"], r_folio
        capturar("08_chat_folio.png", "chat: consulta con folio real + regla")

        print("9) Chat — pregunta del dominio y cotización...")
        abrir_chat()
        enviar_chat("que cubre la garantia basica", "pregunta_garantias")
        r_cot = enviar_chat("quiero cotizar un seguro para mi laptop", "pedir_cotizacion")
        assert r_cot.get("ir_a_recomendador") is True, r_cot
        capturar("09_chat_dominio.png", "chat: garantías y remisión al recomendador")

        print("10) Chat — fuera de dominio...")
        abrir_chat()
        enviar_chat("receta de tacos al pastor", "no_se")
        capturar("10_chat_fuera_dominio.png", "chat: fuera de dominio (fallback)")

        browser.close()

    print("\nListo. Capturas en:", SALIDA)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except PWTimeout as exc:
        print(f"TIMEOUT esperando un elemento: {exc}", file=sys.stderr)
        sys.exit(1)
    except AssertionError as exc:
        print(f"ASSERT falló: {exc}", file=sys.stderr)
        sys.exit(2)
