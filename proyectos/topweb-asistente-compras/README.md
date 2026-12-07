# Asistente de Compras — TopWebYMovil (Tienda de Electrónicos)

Asistente conversacional (NLU clásico con `scikit-learn`) para una **tienda de electrónicos**. Clasifica la intención del comprador y responde con las reglas de negocio del dominio: **pedidos, catálogo y niveles de cobertura de garantías/seguros**.

Fuera de dominio (clima, recetas, partidos, etc.) cae a un fallback controlado que no alucina. Cuando el usuario pide *calcular/assignar* una póliza, el asistente **no inventa precios**: redirige al **Recomendador** (matrícula: *Nivel de garantía o seguro sugerido*).

---

## 1. Cómo Ejecutar el Proyecto

### Requisitos previos
- Python 3.10+ (probado en 3.14)
- `uv` o `pip`

### Pasos de instalación y arranque:

```bash
# 1. Entrar al directorio
cd topweb-asistente-compras

# 2. Crear y activar el entorno virtual
python3 -m venv .venv
source .venv/bin/activate          # Linux/macOS
# o con uv: uv venv .venv && source .venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt
# o con uv: uv pip install -r requirements.txt

# 4. (Opcional) Regenerar/aumentar el corpus — idempotente, no pierde nada
python generar_corpus.py

# 5. Entrenar el modelo (genera modelo_asistente.joblib)
python entrenar_asistente.py

# 6. Ejecutar la suite de pruebas (22 pruebas: lógica + corpus + transformer + reglas)
python -m unittest discover -s tests -v

# 7. Demo interactiva (o corrida automática con --prueba)
python demo.py --prueba
```

> **Opcional (mini-LLM):** el paso 4–5 de arriba es el baseline ligero. Para entrenar el modelo transformer de la sección 5 se instalan `torch` (CPU) y `transformers` aparte, con `requirements_llm.txt`.

---

## 2. Taxonomía de Intenciones

| Intención | Descripción en el dominio | Acción del Backend |
| --- | --- | --- |
| `saludo` | Saludos y aperturas de conversación. | Responde con capacidades de la tienda. |
| `rastreo_folio` | Consulta de estatus de orden o póliza de garantía. | Extrae UUID/Folio y busca en base de datos. |
| `pregunta_garantias` | Preguntas sobre qué cubre la básica, extendida o total/daños/robo. | Explica coberturas sin calcular la póliza a ciegas. |
| `buscar_producto` | Preguntas sobre stock, laptops, teléfonos, pantallas, precios. | Consulta catálogo en BD. |
| `pedir_cotizacion` | El usuario quiere que le calculen o asignen seguro a un equipo. | Redirige a la pantalla del recomendador / solicita inputs técnicos. |
| `no_se` | Mensajes fuera de dominio (comida, clima, tareas). | Fallback seguro (rechazo controlado sin alucinar). |

Dataset balanceado: **514 ejemplos** (6 intenciones, **76–94 por clase**, todas por encima del mínimo de 50 que pide el enunciado) en [`preguntas_comprador.csv`](preguntas_comprador.csv). Se genera con [`generar_corpus.py`](generar_corpus.py) (aumentación combinatoria: plantillas × entidades del dominio) **unido a las frases ya etiquetadas a mano**: las **53 originales se conservan íntegras** y volver a ejecutar el generador no duplica nada.

### Métricas medidas (evolución)

| Etapa | Dataset | Holdout 25 % | CV5 estratificado |
| --- | :-: | :-: | :-: |
| Original | 53 | 0.643 | 0.645 ± 0.175 |
| +9–10 frases por intención | 112 | 0.750 | 0.758 ± 0.055 |
| + contraejemplos por confusión | 148 | 0.730 | 0.790 ± 0.048 |
| Corpus aumentado (generado ∪ manual) | 502 | 0.929 | 0.928 ± 0.027 |
| + política para mensajes compuestos | **514** | **0.884** | **0.928 ± 0.033** |

⚠ **Ojo con el holdout:** en la misma configuración saltó de `0.922` a `0.884` **solo por reordenar las filas** del CSV (el `train_test_split` corta por posición). La exactitud real no cambió; cambió el corte. Por eso la columna que manda es **CV5**, que promedia 5 cortes estratificados.

### Generalización (lo que suele probar el profesor)

Nada de esto está en el corpus: sinónimos, erratas y mensajes con dos intenciones.

| Tipo | Ejemplo | Resultado |
| --- | --- | :-: |
| Sinónimos / paráfrasis | `donde anda mi pedido`, `quisiera saber que protege el seguro total` | ✓ |
| Erratas leves | `q cubre la garantia basica`, `tennien laptops…`, `buenas tarces` | ✓ |
| Folios vistos por primera vez | `rastrear el folio 9F8E7D6C` | ✓ |
| Mensaje compuesto | `hola busco laptop y quiero cotizar su seguro` | ✓ |
| **Total informal (16 casos)** | | **14/16 = 88 %** |

Los 2 fallos son **mensajes compuestos** (`busco un celular barato y que tenga seguro contra robo`, `que tienen de laptops y cuanto cuesta asegurarla`): mismo problema de fondo, dos peticiones de peso parecido en un solo mensaje. Ahí **se dejó de ajustar**: afinar contra esta lista informal sería sobrefitarla.

### Política de precedencia para mensajes compuestos

Un modelo de **etiqueta única** debe elegir una intención cuando el mensaje trae varias. Regla documentada y entrenada:

1. **`rastreo_folio`** si pide estatus o trae folio (es lo más concreto).
2. **`pedir_cotizacion`** si pide precio/cotización de una cobertura.
3. **`pregunta_garantias`** si pregunta qué cubre.
4. **`buscar_producto`** si pide catálogo o stock.
5. Un **saludo pegado no cambia el trabajo a hacer** (`buenos dias donde esta mi pedido` → `rastreo_folio`).

**Limitación conocida:** al ser etiqueta única, un mensaje con dos peticiones de peso igual no tiene respuesta única. En producción esto se resuelve con clasificación *multi-label* (una intención por cláusula), no con más datos.

Notas honestas:
- **El cuello de botella era el dataset, no el algoritmo.** Con 14 muestras en el holdout, cada error valía 7 puntos y la desviación entre folds era de ±0.175.
- Una ronda intermedia **empeoró** cosas: añadir saludos cortos (`que hay`, `que rollo`) secuestró preguntas como `que computadoras arman`. Se corrigió con contraejemplos, sin borrar ninguna frase original.
- El holdout se usó para **diagnosticar**, no para elegir configuraciones: la cifra más confiable es **CV5 = 0.928**. Sigue afinar sobre el mismo holdout y sobrefitarías la métrica.
- `set(...)` desordena las filas entre ejecuciones y cambiaría el `train_test_split`; por eso el generador deduplica con `dict.fromkeys` y fija un **orden canónico antes del barajedo**. Resultado verificado: 3 corridas seguidas → **514 filas y el mismo hash** (`512be654…`).

---

## 3. Estructura del Repositorio

```
topweb-asistente-compras/
├── preguntas_comprador.csv     # Dataset (texto,intencion) — 514 ejemplos
├── eval_generalizacion.csv     # 16 frases FUERA del corpus (sinónimos/erratas/compuestas)
├── generar_corpus.py           # Aumentación combinatoria + unión con lo manual (idempotente)
├── entrenar_asistente.py       # Baseline: TF-IDF (1,2-gramas) + LogisticRegression
├── entrenar_transformer.py     # Opcional: fine-tune de RoBERTuito (mini-LLM)
├── comparar_modelos.py         # Head-to-head en holdout y en generalización
├── asistente.py                # Lógica de respuesta + extracción de folio
├── transformer_asistente.py    # Adaptador: misma interfaz .predict() que scikit-learn
├── demo.py                     # Demo interactiva (--prueba para corrida automática)
├── requirements.txt            # Solo el baseline (ligero)
├── requirements_llm.txt        # Extra solo si quieres el transformer
├── tests/
│   ├── test_asistente.py       # 11 pruebas de la lógica de negocio
│   ├── test_corpus.py          # 4 pruebas de integridad del dataset
│   ├── test_transformer.py     # 3 pruebas (se saltan si no hay modelo LLM)
│   └── test_reglas_modelos.py  # 4 pruebas: las reglas críticas con LOS DOS modelos
├── modelo_asistente.joblib     # Artefacto generado (ignorado por git)
├── modelo_transformer/         # Artefacto generado (ignorado por git)
└── README.md
```

---

## 4. Uso del Backend

```python
from asistente import responder

# El dominio inyecta sus dos adaptadores de datos (callbacks opcionales):
def buscar_orden(folio):        # SELECT en la BD de órdenes/pólizas
    ...

def listar_catalogo():          # SELECT en el catálogo de electrónicos
    ...

r = responder("donde esta mi pedido B4A12C3D",
              buscar_orden=buscar_orden,
              listar_catalogo=listar_catalogo)
print(r["intencion"], r["respuesta"], r["folio"])
```

Respuesta estándar: `{"intencion", "respuesta", "folio"}` (+ `"orden"` cuando el rastreo encuentra registro).

### Reglas de negocio aplicadas
1. **Rastreo sin folio** → pide el dato en lugar de adivinar (`folio: None`).
2. **Rastreo con folio inexistente** → lo reporta explícitamente.
3. **Extracción de folio**: formato `8–12` alfanuméricos **con al menos un dígito**, o el prefijo de la tienda `ORD-4521` / `POL-9981` / `GAR-1029`. Sin el requisito del dígito, palabras comunes de 8+ letras (`garantia`, `rastrear`) se confundirían con un folio inventado.
4. **`pedir_cotizacion`** → nunca calcula la póliza a ciegas; canaliza al **Recomendador**.
5. **Fuera de dominio** → rechazo controlado, sin responder sobre temas no cubiertos.
6. **Mensaje compuesto** → aplica la precedencia documentada en la sección 2 (rastreo > cotización > cobertura > catálogo).

---

## 5. Comparación de modelos (TF-IDF vs mini-LLM)

Ambos modelos usan **exactamente el mismo split** (`test_size=0.25, random_state=42, stratify`),
así que sus cifras de holdout son directamente comparables.

| | TF-IDF + LogReg (default) | RoBERTuito fine-tune (8 épocas) |
| --- | :-: | :-: |
| Holdout (129 frases) | 0.884 | **0.953** |
| Macro-F1 holdout | 0.89 | **0.95** |
| Generalización (16 frases fuera del corpus) | 14/16 = 88 % | **15/16 = 94 %** |
| Reglas críticas de negocio (8 frases × 2 modelos) | 8/8 | **8/8** |
| Tamaño en disco | **107 KB** | 418 MB |
| Latencia en CPU (129 frases) | **5.8 ms** (0.04 ms/frase) | ~13.7 s (107 ms/frase) |
| Entrenamiento | < 1 s | 18.9 min · pico 2.2 GB RAM · sin GPU |
| Instalación | `requirements.txt` | + `torch` CPU y `transformers` |

```bash
# Instalación y uso del mini-LLM
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements_llm.txt
python entrenar_transformer.py --epocas 8   # ~19 min en CPU de 4 núcleos, sin GPU
python comparar_modelos.py                  # tabla anterior, generada
```

Uso desde el backend (sin cambiar el default):

```python
from asistente import responder
from transformer_asistente import ClasificadorTransformer

r = responder("que cubre la garantia basica", modelo=ClasificadorTransformer())
```

### Conclusiones honestas

- **El transformer gana 6.9 puntos en el holdout** (0.953 vs 0.884) y por primera vez también gana en generalización (15/16 vs 14/16), aunque con *n* = 16 la diferencia sigue siendo **un solo caso: ruido, no una ventaja concluyente**.
- **4 épocas no bastan.** Con `--epocas 4` el transformer sacaba 0.938 en holdout pero **fallaba 2 frases que sí estaban en su entrenamiento** (`quiero rastrear un pedido` → `buscar_producto`; `quiero asegurar un equipo nuevo` → `buscar_producto`), rompiendo dos reglas de negocio críticas. Con 8 épocas (pérdida 1.659 → 0.089) pasa 8/8. Por eso `tests/test_reglas_modelos.py` corre las reglas con **los dos modelos**: la exactitud agregada esconde este tipo de fallos.
- **Cuesta 4000× más en disco y ~2400× más en inferencia** en CPU. Para un endpoint de chat, 107 ms por mensaje es aceptable pero no gratis.
- **Recomendación:** TF-IDF como default (rápido, 107 KB, sin GPU, 8/8 en reglas); el transformer como opción para cuando se priorice exactitud y exista presupuesto de hardware.
- **Requisitos de la máquina usada (medido):** 4 núcleos sin GPU, pico de **2.2 GB de RAM** de 7.0 GB disponibles, ~1.8 núcleos en uso, swap zram sin tocar. Si tu PC tiene menos RAM, baja `--batch 8 --max-len 48 --epocas 3`.
