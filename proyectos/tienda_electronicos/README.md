# Proyecto 1 — Tienda de Electrónicos con Recomendador de Garantía (ML + Reglas)

Sistema completo **backend Django + cliente Flutter** que recomienda el
**nivel de cobertura de garantía o seguro** de un producto electrónico
(`GARANTIA_BASICA` | `EXTENDIDA` | `TOTAL_DANOS_ROBO`) usando un modelo de
scikit-learn **corregido por reglas de negocio**.

> **Diferencia frente al ejemplo de clase:** el proyecto visto en clase resuelve
> un problema logístico de última milla prediciendo el **medio de transporte**
> (`moto`, `dron`, `bicicleta`, `camioneta`) a partir de peso, distancia y zona
> geográfica. Este sistema adapta la tubería completa a una **tienda de
> electrónicos** para recomendar el **nivel de cobertura de garantía o seguro**.
> En lugar de variables físicas de envío, evalúa el valor comercial del equipo,
> su categoría tecnológica, el entorno de exposición al riesgo del usuario, la
> condición de reacondicionado y la antigüedad del cliente.

## Estructura

```text
tienda_electronicos/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── core/
│   │   ├── settings.py          # DRF + CORS + SQLite
│   │   └── urls.py              # Front Controller: /api/ -> tienda.urls
│   └── tienda/
│       ├── ml/
│       │   ├── entrenar_recomendador.py   # Genera garantia_model.joblib
│       │   └── garantia_model.joblib      # Artefacto (gitignoreado)
│       ├── management/commands/
│       │   └── cargar_catalogo.py         # 7 productos de prueba
│       ├── migrations/
│       ├── models.py           # Producto + OrdenGarantia (folio de 8)
│       ├── serializers.py      # DTOs JSON para Flutter
│       ├── services.py         # Modelo ML + 3 reglas de negocio
│       ├── views.py            # 5 endpoints REST
│       └── urls.py
└── mobile/
    ├── pubspec.yaml            # http + material_ui
    └── lib/
        ├── main.dart
        ├── config/api_config.dart       # URL base editable en runtime
        ├── models/
        │   ├── producto.dart
        │   └── recomendacion.dart       # + RankingItem
        ├── services/api_service.dart    # Fachada HTTP
        └── screens/
            ├── catalogo_screen.dart     # Lista + búsqueda + consulta folio
            ├── detalle_producto_screen.dart  # Parámetros al recomendador
            ├── recomendacion_screen.dart     # Resultado + confirmar orden
            └── config_screen.dart       # URL configurable
```

## Instalación y ejecución

### 1. Backend (Django + SQLite)

```bash
cd backend

# Con uv (como se hizo aquí; Python 3.12):
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# O con venv/pip tradicional:
# python -m venv .venv && source .venv/bin/activate
# pip install -r requirements.txt

.venv/bin/python tienda/ml/entrenar_recomendador.py   # genera garantia_model.joblib
.venv/bin/python manage.py makemigrations && .venv/bin/python manage.py migrate
.venv/bin/python manage.py cargar_catalogo            # 7 productos de prueba
.venv/bin/python manage.py runserver 0.0.0.0:8000
```

### 2. Cliente Flutter

```bash
cd mobile
flutter pub get
flutter run
```

**Compilar APK** (requiere Android SDK; en esta máquina se instaló manualmente
en `~/Android/Sdk` con `platform-tools`, `platforms;android-36` y
`build-tools;36.0.0`):

```bash
export ANDROID_HOME=$HOME/Android/Sdk
flutter build apk --debug
```

> ⚠ **Red IPv6 sin ruta en esta máquina:** el `sdkmanager` oficial (binario
> nativo) y Gradle fallan con `Network is unreachable (os error 101)` porque
> Java prefiere IPv6 y la interfaz no tiene ruta. Solución aplicada:
> `~/.gradle/gradle.properties` con
> `-Djava.net.preferIPv4Stack=true`, y descarga manual de los paquetes del SDK
> con `curl -4` desde `dl.google.com/android/repository/`.
>
> **Licencias:** el `sdkmanager --licenses` oficial no funciona por lo anterior;
> se aceptaron escribiendo los hashes oficiales de Google en
> `~/Android/Sdk/licenses/android-sdk-license` (equivalente a `yes | sdkmanager --licenses`).
>
> **`android-cli`:** el binario `cmdline-tools/latest/bin/android` que trae el
> zip es un arrancador que se auto-descarga de `dl.google.com` (y falla por
> IPv6). Se reemplazó con la descarga directa (`curl -4` del mismo URL) y se
> aceptaron los TOS con `yes | android --version`.
>
> **NDK:** el template de Flutter inyecta `ndkVersion = flutter.ndkVersion`
> (28.2, ~1 GB). Como esta app es Dart puro sin plugins nativos, la línea se
> retiró de `android/app/build.gradle.kts`; si algún plugin la exigiera,
> restaurar `ndkVersion = flutter.ndkVersion` y dejar que Gradle lo descargue.

Por defecto la app web apunta automáticamente al **mismo host** desde el que
se abre (puerto `:8000/api`), y en emulador Android apunta a
`http://10.0.2.2:8000/api`. La URL es **editable en tiempo real** desde el
ícono de engranaje → `Configuración de Servidor`.

### 3. Demo en red local (microservicios + navegador del docente + celular físico)

1. Obtén la IP local de tu laptop (`hostname -I`, ej. `192.168.1.50`) y
   asegúrate de que ambos dispositivos estén en la misma Wi-Fi (puertos `8000`
   y `8080` permitidos en el firewall).
2. Levanta los 3 microservicios y el API Gateway en un solo comando desde la
   raíz del repositorio (`proyectos/`):
   ```bash
   ./iniciar_microservicios.sh
   ```
   Esto inicia:
   - **API Gateway** (`:8000`) — entrada única para Flutter (con CORS).
   - **ms-tienda** (`:8001`) — Django + SQLite (catálogo y órdenes).
   - **ms-recomendador** (`:8002`) — `garantia_model.joblib` + 3 reglas.
   - **ms-asistente** (`:8003`) — `topweb-asistente-compras/servidor_asistente.py` (`modelo_asistente.joblib`).
3. **Para que el docente abra la app en su navegador:**
   ```bash
   cd tienda_electronicos/mobile && flutter run -d web-server --web-hostname 0.0.0.0 --web-port 8080
   ```
   El docente abre `http://<TU-IP>:8080` en su PC; la app detecta `<TU-IP>`
   automáticamente y llama al Gateway en `http://<TU-IP>:8000/api`.
4. **Para instalar el APK en tu celular apuntando a tu laptop:**
   ```bash
   cd tienda_electronicos/mobile && flutter build apk --release --dart-define=API_URL=http://<TU-IP>:8000/api
   ```
   *(También puedes compilar sin `--dart-define` y cambiar la IP en caliente
   desde el ícono de engranaje dentro de la app.)*

## Endpoints REST

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/productos/?q=…` | Catálogo con búsqueda por nombre/marca/SKU |
| GET | `/api/productos/<id>/` | Detalle de producto |
| POST | `/api/recomendar/` | Evalúa modelo ML + reglas de negocio |
| POST | `/api/ordenes/` | Registra la orden, devuelve folio de 8 |
| GET | `/api/ordenes/<folio>/` | Consulta de estatus por folio |
| POST | `/api/asistente/` | Chat del comprador: clasifica intención y consulta datos vivos |

## Proyecto 2 — Microservicio asistente inteligente del comprador (`ms-asistente`)

- **Dataset y entrenamiento:** `../topweb-asistente-compras/preguntas_comprador.csv` (514 ejemplos en 6 intenciones: `saludo`, `rastreo_folio`, `pregunta_garantias`, `buscar_producto`, `pedir_cotizacion`, `no_se`) y `../topweb-asistente-compras/entrenar_asistente.py` (pipeline `TF-IDF (1,2-gramas) + LogisticRegression`).
- **Regenerar modelo y ver métrica:**
  ```bash
  cd ../topweb-asistente-compras && .venv/bin/python entrenar_asistente.py
  # Exactitud en test: 0.884 (macro-F1: 0.88)
  ```
- **Enfoque y separación de responsabilidades:** `ms-asistente` (`:8003`) clasifica texto libre y consulta datos vivos a `ms-tienda` (`:8001`) por HTTP (estatus de folios incluyendo el motivo de corrección por reglas, y catálogo vigente). **No inventa ni sustituye al recomendador (`ms-recomendador` `:8002`):** cuando el comprador pide cotizar una garantía (`pedir_cotizacion`), responde explicando que esa decisión requiere las variables estructuradas del equipo y ofrece un acceso directo al catálogo/recomendador en Flutter. Fuera de dominio (`no_se`) devuelve un rechazo controlado sin alucinar.

## Motor de recomendación: modelo + reglas

**Modelo:** `RandomForestClassifier` (80 árboles, profundidad 8) sobre 2000
muestras sintéticas con features `precio`, `categoria`, `uso`, `historial`,
`reacondicionado`. Exactitud en test: **1.0** (el dataset sintético es
determinista por construcción; en producción sustituir por datos reales).

**3 reglas de negocio** aplicadas *después* de la predicción
(`tienda/services.py`):

| # | Regla | Efecto |
| --- | --- | --- |
| 1 | **Reacondicionado** no aplica a Extendida | `EXTENDIDA` → `GARANTIA_BASICA` |
| 2 | Equipo ≥ $22,000 en movilidad alta | cualquier cosa → `TOTAL_DANOS_ROBO` |
| 3 | Lealtad: ≥ 10 compras y no reacondicionado | `GARANTIA_BASICA` → `EXTENDIDA` |

### Caso documentado donde las reglas corrigen al modelo

- **Entrada:** producto `LAP-002` (*MacBook Air M2 Reacondicionada*, precio
  **$13,800.00**, categoría `0 = Portátil`, uso `0 = Oficina`, reacondicionado).
- **Predicción del modelo ML:** `EXTENDIDA` (el precio supera $4,500; en el
  dataset sintético `reacondicionado` no filtra la clase).
- **Intervención de la regla:** la **Regla 1** detecta que un artículo
  *refurbished* no es elegible para extensión de garantía por política comercial
  y corrige a `GARANTIA_BASICA`, marcando `corregido: true` con el motivo
  explícito, que Flutter muestra en ámbar.

Verificado contra el servidor corriendo:

```json
POST /api/recomendar/  {"producto_id": 2, "uso_previsto": 0, "historial_cliente": 3}
{
  "sugerencia_modelo": "EXTENDIDA",
  "clase_recomendada": "GARANTIA_BASICA",
  "corregido": true,
  "motivos_reglas": ["Regla Reacondicionado: Artículos refurbished no aplican para Garantía Extendida; se ajusta a Básica."]
}
```

## Pruebas

```bash
# Backend: 15 pruebas (catálogo, las 3 reglas, órdenes/folios, validaciones)
cd backend && .venv/bin/python manage.py test tienda

# Cliente: smoke test
cd mobile && flutter test
```

## Capturas del flujo (Proyecto 1 + Proyecto 2)

En [`capturas/`](capturas/) están las **10 imágenes** del flujo completo probadas
con Playwright contra el Gateway y los 3 microservicios:
- **Proyecto 1 (`01`–`06`):** catálogo, búsqueda, formulario con las entradas,
  recomendación corregida por la Regla 1, registro con folio y consulta por folio.
- **Proyecto 2 (`07`–`10`):** chat saludo (`07_chat_saludo.png`), consulta con
  folio real y explicación de regla (`08_chat_folio.png`), pregunta de garantías
  y remisión al recomendador (`09_chat_dominio.png`) y fuera de dominio
  (`10_chat_fuera_dominio.png`).

**Cómo regenerarlas:**

```bash
# terminal 1 (desde proyectos/): microservicios + API Gateway
./iniciar_microservicios.sh

# terminal 2: app web
cd tienda_electronicos/mobile && flutter run -d web-server --web-hostname 127.0.0.1 --web-port 8080

# terminal 3: capturas (Playwright + Firefox)
uv run --with playwright playwright install firefox
uv run --with playwright python tienda_electronicos/capturas/tomar_capturas.py
```

El script recorre el caso documentado (MacBook reacondicionado) y guarda los
PNG numerados. Carga la app con `?a11y=1`, el hook de `main.dart` que activa
la capa de semántica de Flutter para que Playwright pueda localizar botones y
textos (Flutter web pinta en canvas). Es el mismo flujo que la app Android;
solo cambia el *host* donde se sirve.

## Análisis de patrones de diseño (web y móvil)

Apartado escrito completo en **[ANALISIS_PATRONES.md](ANALISIS_PATRONES.md)**:
10 patrones identificados en *este* código (5 de backend, 5 de cliente), cada
uno con su archivo/módulo y el inconveniente que evita — incluye el resumen
final en tabla para la entrega.

## Notas de implementación

- **Folio corto:** `uuid4().hex[:8].upper()` como *primary key* de
  `OrdenGarantia` (ej. `4CA502D2`), con `PROTECT` sobre el producto para no
  perder el historial.
- **`utf8.decode(res.bodyBytes)`** en el cliente: evita mojibake en los
  acentos del catálogo cuando el servidor no envía `charset`.
- **Flutter 3.50:** `package:flutter/material.dart` está deprecado desde la
  v3.47 a favor de `package:material_ui/material_ui.dart` (paquete oficial en
  pub.dev); el proyecto ya usa el import nuevo.
- **CORS** abierto (`CORS_ALLOW_ALL_ORIGINS = True`) para desarrollo con el
  emulador; restringir en producción.
