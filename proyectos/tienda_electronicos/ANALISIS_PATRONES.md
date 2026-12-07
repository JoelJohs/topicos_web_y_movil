# Análisis de patrones de diseño — web (Django) y móvil (Flutter)

> Proyecto 1 — Tienda de Electrónicos con Recomendador de Garantía.
> Todos los patrones señalados corresponden a **archivos de este repositorio**,
> no a un ejemplo ajeno. Cada entrada indica: patrón → archivo/módulo →
> inconveniente que evita.

---

## 1. Backend (web / API Django)

### Front Controller
- **Archivo:** `backend/core/urls.py` (prefijo `api/`) → `backend/tienda/urls.py`
- **Qué hace:** toda petición HTTP entra por un único punto de despacho que
  clasifica la ruta y la deriva a la vista REST correspondiente
  (`/api/productos/`, `/api/recomendar/`, `/api/ordenes/<folio>/`).
- **Inconveniente que evita:** sin él, cada vista tendría que registrarse como
  punto de entrada propio (o montarse un `urlpatterns` gigante en el proyecto):
  los filtros globales (CORS, autenticación, parsing JSON) se duplicarían por
  ruta y añadir un endpoint obligaría a tocar varios archivos.

### Strategy / Policy (reglas del recomendador)
- **Archivo:** `backend/tienda/services.py` — `EvaluadorGarantiaService.evaluar()`
- **Qué hace:** la decisión final se compone de dos fases intercambiables:
  1) la **estrategia estadística** (el `Pipeline` con `StandardScaler` +
  `RandomForestClassifier` cargado desde `garantia_model.joblib`) y
  2) las **políticas comerciales** (`Regla Reacondicionado`,
  `Regla Riesgo Alto`, `Regla Lealtad`), cada una con su condición y su motivo.
  El modelo produce `sugerencia_modelo`; las políticas lo corrigen y dejan
  registro en `motivos_reglas`.
- **Inconveniente que evita:** si las reglas vivieran dentro de la vista o
  mezcladas con el código de inferencia, cambiar una política comercial
  (p. ej. el umbral de lealtad de 10 a 15 compras) obligaría a editar la capa
  HTTP y a revalidar los endpoints; y no se podría explicar al usuario *por qué*
  se corrigió la predicción. La separación permite añadir/cambiar políticas sin
  tocar vistas ni reentrenar el modelo.

### Repository (Active Record)
- **Archivo:** `backend/tienda/models.py` — `Producto`, `OrdenGarantia`
- **Qué hace:** el acceso a SQLite queda encapsulado detrás de objetos de
  dominio: filtros (`Producto.objects.filter(Q(nombre__icontains=q) | …)`),
  persistencia (`OrdenGarantia.objects.create(...)`) y relaciones
  (`ForeignKey` con `PROTECT`).
- **Inconveniente que evita:** consultas SQL crudas repartidas por las vistas:
  difícil de auditar, propensa a errores de escapado y a cambios rotos si
  cambia el esquema, y con la lógica de negocio (p. ej. el generador de folio)
  dispersa en strings SQL.

### DTO / Data Mapper (serializers)
- **Archivo:** `backend/tienda/serializers.py` — `ProductoSerializer`,
  `OrdenGarantiaSerializer`
- **Qué hace:** traduce modelos Django (Decimal, DateTime, JSONField, enums de
  categoría) al contrato JSON que consume Flutter (`categoria_nombre` derivado
  de `get_categoria_display`, `producto_detalle` anidado).
- **Inconveniente que evita:** que el cliente dependa del esquema interno de la
  base de datos: si mañana `precio` cambia de `Decimal` a otra cosa, o se
  renombra una columna, el móvil se rompería en silencio. El serializer es la
  frontera estable del contrato.

### Singleton (inicialización perezosa)
- **Archivo:** `backend/tienda/services.py` — `obtener_modelo()`
- **Qué hace:** carga `garantia_model.joblib` una sola vez y lo cachea en
  `_modelo_cache`.
- **Inconveniente que evita:** deserializar ~unos cientos de KB de árboles de
  decisión en **cada** `POST /api/recomendar/`, multiplicando la latencia de la
  recomendación por petición.

---

## 2. Cliente (Flutter)

### Facade (fachada HTTP)
- **Archivo:** `mobile/lib/services/api_service.dart` — `ApiService`
- **Qué hace:** expone métodos tipados de alto nivel
  (`listarProductos`, `solicitarRecomendacion`, `registrarOrden`,
  `consultarFolio`) y oculta la construcción de URIs, cabeceras, `timeout` de
  8 s, decodificación UTF-8 (`utf8.decode(res.bodyBytes)`) y el mapeo
  `json → objeto`.
- **Inconveniente que evita:** que cada pantalla reimplemente `http.get/post`
  con sus propias conversiones; centraliza los errores de red en un solo lugar
  y hace que la pantalla solo consuma **objetos**, nunca JSON crudo.

### MVC / separación por capas (modelo – vista – controlador)
- **Archivos:**
  - **Modelo:** `mobile/lib/models/producto.dart`, `recomendacion.dart`
    (solo datos y `fromJson`).
  - **Vista:** `mobile/lib/screens/*.dart` (widgets y `setState`).
  - **"Controlador":** `ApiService` + la lógica de cada `State` que decide
    cuándo mostrar carga, error o navegación.
- **Inconveniente que evita:** que la UI maneje JSON, la red y el estado a la
  vez: un `Text('producto')` construido desde `json['…']` disperso por los
  widgets vuelve intocable el contrato y hace imposible reutilizar el modelo en
  otra pantalla (p. ej. el detalle reutiliza `Producto` del catálogo).

### Composición de UI
- **Archivo:** `mobile/lib/screens/catalogo_screen.dart` (y las demás)
- **Qué hace:** cada pantalla se compone de widgets reutilizables
  (`AppBar` con íconos de acción, `TextField` con `prefixIcon`/`suffixIcon`,
  `ListView.builder`, `Card`, `SwitchListTile`, `DropdownButtonFormField`) y
  las pantallas mismas se componen entre sí (`DetalleProductoScreen` →
  `RecomendacionScreen`).
- **Inconveniente que evita:** copy-paste de layouts monolíticos: un error de
  maquetación se corrige en un solo widget y las pantallas comparten
  apariencia Material sin duplicar estilos.

### Navegación por rutas (`Navigator`)
- **Archivo:** `mobile/lib/screens/catalogo_screen.dart`,
  `detalle_producto_screen.dart`
- **Qué hace:** `Navigator.push(MaterialPageRoute(...))` encadena
  catálogo → detalle → recomendación → (regreso) folio, pasando **objetos
  tipados** como argumentos (`DetalleProductoScreen(producto: p)`).
- **Inconveniente que evita:** flags booleanos compartidos
  (`mostrarDetalle = true`) que acoplan las pantallas entre sí y generan
  estados imposibles (detalle visible sin producto). La pila de navegación
  además devuelve el "atrás" del sistema gratis.

### Manejo de estado local (`StatefulWidget` + `setState`)
- **Archivo:** `mobile/lib/screens/catalogo_screen.dart` (`_cargando`,
  `_error`, `_productos`), `detalle_producto_screen.dart` (`_enviando`),
  `recomendacion_screen.dart` (`_folioGenerado`, `_guardando`)
- **Qué hace:** cada pantalla modela explícitamente sus estados de vida:
  *cargando → éxito | error (con botón Reintentar)*, *botón deshabilitado
  mientras envía*, *tras registrar: formulario → folio*.
- **Inconveniente que evita:** pantallas que pintan datos vacíos o botones
  dobles durante una petición; y sin `mounted`/`setState` controlados, la app
  crashearía al responder la red después de salir de la pantalla. Para este
  alcance (4 pantallas, un solo hilo de flujo) `setState` es la decisión de
  diseño correcta; si el estado fuera global (sesión, carrito), el siguiente
  paso natural sería un *state manager* (Riverpod/Bloc), no antes.

---

## 3. Extensión Proyecto 2 + Arquitectura de Microservicios

### API Gateway (punto de entrada único)
- **Archivo:** `backend/servicios/gateway.py` (puerto `:8000`)
- **Qué hace:** recibe todas las peticiones de Flutter (y maneja CORS en un solo lugar) y las enruta por prefijo hacia 3 microservicios independientes:
  - `/api/productos*` y `/api/ordenes*` → **`ms-tienda` (`:8001`)** (Django + SQLite, único dueño de la base de datos).
  - `/api/recomendar*` → **`ms-recomendador` (`:8002`)** (`backend/servicios/recomendador_http.py`, solo `garantia_model.joblib` + 3 reglas).
  - `/api/asistente*` → **`ms-asistente` (`:8003`)** (`topweb-asistente-compras/servidor_asistente.py`, `modelo_asistente.joblib` + consultas HTTP a `ms-tienda`).
- **Inconveniente que evita:** sin Gateway, Flutter tendría que conocer 3 puertos/IPs distintas y cada microservicio repetiría CORS; además, si un servicio cae, el Gateway responde `503 Service Unavailable` con timeout de 5 s sin tumbar los demás.

### Adapter (traducción entre servicios y hacia Flutter)
- **Archivo:** `topweb-asistente-compras/servidor_asistente.py` — `buscar_orden_http()` y `adaptar_respuesta_http()`
- **Qué hace:** traduce en dos fronteras: (1) el JSON de `ms-tienda` (`producto_detalle.nombre`, `garantia_asignada`, `motivos_reglas`) al formato interno que espera `asistente.responder()`, y (2) la salida del asistente al contrato JSON estable de Flutter (`intencion`, `respuesta`, `folio`, `ir_a_recomendador`).
- **Inconveniente que evita:** cambiar el clasificador TF-IDF por otro modelo (o ajustar campos de `ms-tienda`) no rompe ni la lógica del asistente ni la pantalla de chat en Flutter.

### Separación cliente / servidor (modelos `.joblib` solo en microservicios)
- **Archivos:** `backend/tienda/ml/garantia_model.joblib` (`ms-recomendador`) y `topweb-asistente-compras/modelo_asistente.joblib` (`ms-asistente`) vs `mobile/lib/services/api_service.dart`
- **Qué hace:** los modelos entrenados viven aislados en sus respectivos microservicios; Flutter solo habla JSON con el Gateway (`:8000`).
- **Inconveniente que evita:** empaquetar modelos o lógica de negocio dentro del APK inflaría la app, obligaría a recompilar al reentrenar y desincronizaría web y móvil.

### Qué cambia en el cliente frente al backend
- **Cliente Flutter (`mobile/lib/screens/chat_asistente_screen.dart`, `mobile/lib/models/respuesta_asistente.dart`):** agrega historial de mensajes en memoria, burbujas usuario/asistente, indicador de envío (`_enviando`), manejo de error de red y un botón rápido al catálogo/recomendador cuando `ir_a_recomendador` es `true`.
- **Backend en microservicios (`servicios/gateway.py`, `servicios/recomendador_http.py`, `topweb-asistente-compras/servidor_asistente.py`):** cada responsabilidad corre en su propio proceso con `/health/`, comunicación HTTP con `timeout=5` y sin compartir SQLite fuera de `ms-tienda`.

### Diferencia de responsabilidad: recomendador vs asistente
- **Recomendador (`ms-recomendador` — `backend/tienda/services.py`):** toma variables estructuradas del dominio (precio, categoría, uso, historial, reacondicionado), ejecuta el `RandomForest` + las 3 reglas de negocio y produce la decisión oficial auditable con confianza y ranking.
- **Asistente (`ms-asistente` — `topweb-asistente-compras/asistente.py`):** recibe texto libre, clasifica la intención del comprador (`saludo`, `rastreo_folio`, `pregunta_garantias`, `buscar_producto`, `pedir_cotizacion`, `no_se`), consulta datos vivos a `ms-tienda` por HTTP (incluyendo explicar por qué un folio fue corregido por reglas) y **nunca inventa una garantía**: cuando detecta `pedir_cotizacion`, remite explícitamente al recomendador.

---

## Resumen

| Patrón / Decisión | Archivo | Inconveniente evitado |
| --- | --- | --- |
| API Gateway | `backend/servicios/gateway.py` | Flutter acoplado a múltiples puertos; CORS duplicado |
| Front Controller | `core/urls.py`, `tienda/urls.py` | Entradas dispersas en `ms-tienda` |
| Strategy / Policy | `tienda/services.py` (`ms-recomendador`) | Reglas de negocio atadas a HTTP; correcciones inexplicables |
| Repository | `tienda/models.py` (`ms-tienda`) | SQL crudo repartido y acceso directo a SQLite desde otros servicios |
| DTO / Data Mapper | `tienda/serializers.py` | Contrato JSON acoplado al esquema SQLite |
| Singleton perezoso | `services.py`, `topweb-asistente-compras/asistente.py` | Recargar los `.joblib` en cada petición |
| Adapter | `topweb-asistente-compras/servidor_asistente.py` | Acoplar el asistente a la API de `ms-tienda` o Flutter al modelo |
| Facade | `api_service.dart` | JSON/HTTP/UTF-8 duplicados en cada pantalla |
| MVC por capas | `models/`, `screens/`, `api_service.dart` | UI que maneja red y serialización |
| Composición de UI | `screens/*.dart` | Layouts monolíticos y estilos duplicados |
| Navegación por rutas | `catalogo_screen.dart` → `detalle` / `recomendacion` / `chat` | Flags booleanos que acoplan pantallas |
| Estado local explícito | `setState` en cada pantalla | Carga/error fantasma, envíos duplicados, crashes al navegar |
| Separación recomendador / asistente | `ms-recomendador` vs `ms-asistente` | Que el chat invente pólizas sin pasar por el modelo + reglas |
