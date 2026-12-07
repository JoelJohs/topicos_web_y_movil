"""Genera el corpus aumentado del asistente de la tienda de electrónicos.

Uso:  python generar_corpus.py

Idempotente y reproducible:
  * Une el corpus generado con las frases que ya existen en
    `preguntas_comprador.csv` (frases originales del enunciado + contraejemplos),
    así nunca se pierden y volver a ejecutarlo no duplica nada.
  * El dedupe conserva el orden de la lista original (`dict.fromkeys`) en lugar
    de `set(...)`, cuyo orden de iteración varía entre ejecuciones y cambiaría
    el `train_test_split` (mismo código, otra exactitud).
"""
import random
from pathlib import Path

import pandas as pd

random.seed(42)

ROOT = Path(__file__).resolve().parent
SALIDA = ROOT / "preguntas_comprador.csv"

# Entidades del dominio de electrónicos
dispositivos = [
    "laptop", "computadora portatil", "macbook", "celular", "smartphone", "iphone",
    "samsung galaxy", "tablet", "ipad", "monitor gamer", "pantalla smart tv",
    "consola de videojuegos", "nintendo switch", "playstation 5", "audifonos bluetooth",
    "teclado mecanico", "tarjeta grafica", "pc de escritorio", "impresora", "camara reflex",
    "reloj inteligente", "smartwatch", "disco duro externo", "proyector", "bocina inteligente"
]

adjetivos_uso = [
    "para la escuela", "para programar", "para oficina", "para gaming", "para diseño grafico",
    "uso rudo", "para mi hijo", "para viajar", "económico", "de gama alta", "reacondicionado",
    "nuevo", "en oferta", "de buena calidad", "barato", "potente"
]

folios_ejemplo = [
    "A1B2C3D4", "9F8E7D6C", "5A6B7C8D", "E1F2A3B4", "C9D8E7F6", "1A2B3C4D",
    "4D3C2B1A", "77AABB88", "F00D1234", "D2757CBE", "8899CCDD", "1122EEFF",
    "99887766", "ABC12345", "XYZ98765", "ORD-4521", "POL-9981", "GAR-1029"
]

# 1. INTENCIÓN: saludo (60 ejemplos)
saludos_base = [
    "hola", "buenos dias", "buenas tardes", "buenas noches", "que tal", "hey",
    "hola buenas", "hola que tal", "buen dia", "saludos", "holi", "que onda",
    "hola asistente", "buenas tardes tienda", "hola necesito ayuda", "buenos dias equipo",
    "hola estan disponibles", "hey hola", "que tal buen dia", "saludos cordiales",
    "hola buenas tardes", "hola buenos dias", "buenas noches soporte", "alo hola",
    "hola me pueden atender", "buen dia quiero hacer una consulta", "hola bot",
    "hey que tal", "hola tienda de electronicos", "buenas"
]
# Duplicar con variaciones de puntuación/cortesía
saludos = saludos_base + [s + " por favor" for s in saludos_base[:15]] + [s + " como estan" for s in saludos_base[:15]]

# 2. INTENCIÓN: rastreo_folio (60 ejemplos)
plantillas_rastreo = [
    "donde esta mi pedido {folio}",
    "rastrear folio {folio}",
    "como va mi compra {folio}",
    "quiero ver el estado de mi orden {folio}",
    "que paso con mi garantia folio {folio}",
    "cual es el estatus de mi paquete {folio}",
    "rastreo de compra {folio}",
    "mi folio es {folio} que paso",
    "revisar poliza {folio}",
    "consultar orden numero {folio}",
    "ya salio mi pedido {folio}",
    "informacion sobre el folio {folio}",
    "status del pedido {folio}",
    "me das el seguimiento de {folio}",
    "verificar garantia con codigo {folio}"
]
sin_folio = [
    "donde veo el estado de mi compra", "quiero rastrear un pedido", "como checo mi orden",
    "no se donde esta mi paquete", "quiero saber el estatus de mi garantia",
    "donde consulto mi folio", "me ayudan a rastrear mi compra", "seguimiento de mi envio",
    "como va mi pedido", "quiero revisar mi poliza de seguro", "estatus de mi orden por favor",
    "tengo un problema con el seguimiento de mi pedido", "cuando llega mi compra",
    "quiero verificar el estado de mi solicitud", "en que estado esta mi compra"
]
rastreo = [p.format(folio=random.choice(folios_ejemplo)) for p in plantillas_rastreo * 3] + sin_folio

# 3. INTENCIÓN: pregunta_garantias (60 ejemplos)
garantias = [
    "que cubre la garantia basica",
    "que cubre el seguro total contra robo",
    "diferencia entre garantia extendida y basica",
    "el seguro cubre si se me cae el celular",
    "la garantia extendida cubre piezas y mano de obra",
    "que pasa si se moja mi laptop con el seguro",
    "por que me toco garantia basica y no total",
    "cuanto tiempo dura la garantia extendida",
    "si es reacondicionado tiene seguro contra robo",
    "que beneficios tiene la garantia total",
    "la garantia fabrica cubre accidentes",
    "si me roban la laptop en la calle aplica el seguro",
    "que es la cobertura contra danos accidentales",
    "cuantos meses da la garantia normal",
    "la garantia extendida cubre fallas electricas",
    "si se rompe la pantalla de mi telefono lo cubre la garantia basica",
    "como funciona el seguro contra robo y extravio",
    "cuales son los niveles de garantia que manejan",
    "por que no me dieron garantia extendida en un equipo reacondicionado",
    "que incluye la poliza total danos y robo",
    "cubre derrame de liquidos la garantia extendida",
    "diferencia entre seguro total y garantia extendida",
    "si falla la bateria al año me cubre la basica",
    "que restricciones tienen los articulos reacondicionados",
    "el seguro cubre descargas electricas o apagones",
    "hasta cuantos años puedo extender la garantia",
    "si se me cae al agua el celular aplica la garantia",
    "que significa garantia legal o de fabrica",
    "por que el sistema me recomendo garantia total",
    "como se hace valida una garantia en la tienda",
    "cubre golpes accidentales la cobertura total",
    "la garantia basica incluye mano de obra",
    "si compro un accesorio barato que garantia tiene",
    "que pasa si el equipo sale defectuoso de fabrica",
    "el seguro contra robo pide denuncia ante el ministerio",
    "puedo cambiar de garantia basica a extendida",
    "por que me subieron a garantia extendida gratis",
    "que exclusiones tiene el seguro total",
    "cubre robo sin violencia el seguro",
    "si se quema la fuente de poder entra en garantia",
    "explicame los tipos de cobertura disponibles",
    "como funcionan las reglas de asignacion de seguros",
    "cual es la mejor cobertura que ofrecen",
    "que cubre exactamente el plan basico",
    "el plan extendido cubre caidas",
    "si mi hijo tira la tablet la cubre el seguro total",
    "garantia contra defectos de fabricacion cuanto dura",
    "que diferencias hay entre los tres planes de proteccion",
    "vale la pena la garantia extendida en monitores",
    "los productos refurbished tienen garantia de fabrica",
    "que cubre la poliza contra sobretension",
    "si se estrelló el display entra en garantia extendida",
    "cobertura por robo con violencia como aplica",
    "detalles de la garantia de 12 meses",
    "detalles de la garantia de 24 y 36 meses",
    "informacion sobre polizas de proteccion",
    "quiero entender las coberturas de la tienda",
    "como protegen mis compras contra accidentes",
    "que cubre el seguro mas completo",
    "porque me sugirieron proteccion total"
]

# 4. INTENCIÓN: buscar_producto (60 ejemplos)
plantillas_buscar = [
    "tienen {disp} disponibles",
    "busco {disp} {adj}",
    "que modelos de {disp} manejan",
    "venden {disp} en la tienda",
    "muestrame opciones de {disp}",
    "quiero comprar {disp} {adj}",
    "hay stock de {disp}",
    "precios de {disp} por favor",
    "que {disp} me recomiendan comprar",
    "tienen catalogo de {disp}"
]
buscar_extra = [
    "muestrame el catalogo de productos", "que electronicos tienen en venta",
    "que hay disponible en la tienda", "lista de articulos en stock",
    "venden equipos reacondicionados", "que marcas de computadoras manejan",
    "busco algo para regalar de tecnologia", "tienen ofertas en electronica",
    "que productos tienen ahorita", "ver inventario de la tienda"
]
buscar = [
    p.format(disp=random.choice(dispositivos), adj=random.choice(adjetivos_uso))
    for p in plantillas_buscar * 5
] + buscar_extra

# 5. INTENCIÓN: pedir_cotizacion (60 ejemplos)
plantillas_cotizar = [
    "que seguro le queda a una {disp}",
    "cotizar garantia para {disp} {adj}",
    "que nivel de proteccion me recomiendan para un {disp}",
    "quiero asegurar mi {disp} cuanto seria",
    "calculame la garantia de una {disp}",
    "cual seguro me sugieren si compro una {disp} {adj}",
    "necesito recomendar garantia para {disp}",
    "que cobertura necesita un {disp} caro",
    "me conviene seguro contra caidas para mi {disp}",
    "asignar nivel de seguro a un {disp}"
]
cotizar_extra = [
    "quiero calcular el seguro de un equipo", "como cotizo una garantia",
    "dame una recomendacion de seguro para mi compra", "evaluar riesgo de un producto electronico",
    "que poliza le toca a un articulo de 25000 pesos", "calcular cobertura para equipo reacondicionado",
    "quiero usar el recomendador de garantias", "sugerencia de seguro para compra nueva",
    "cotizacion de proteccion para equipo de oficina", "que garantia le corresponde a un equipo de uso rudo"
]
cotizar = [
    p.format(disp=random.choice(dispositivos), adj=random.choice(adjetivos_uso))
    for p in plantillas_cotizar * 5
] + cotizar_extra

# 6. INTENCIÓN: no_se (60 ejemplos)
no_se = [
    "cual es el clima en morelia hoy", "receta de tacos al pastor", "quien gano el partido de ayer",
    "resuelve esta ecuacion matematica", "como hacer un pastel de chocolate", "cuentame un chiste",
    "quien descubrio america", "donde queda la luna", "a que hora cierra el banco",
    "como llegar al centro en camion", "dame consejos para bajar de peso", "traduce esto al ingles",
    "quien es el presidente actual", "cual es la capital de francia", "escribeme un poema de amor",
    "como curar un dolor de cabeza", "cuanto cuesta el dolar hoy", "resultados de la liga mx",
    "como programar un bucle en c++", "que pelicula me recomiendas ver", "como hacer arroz rojo",
    "cuantos habitantes tiene mexico", "cuando es el proximo eclipse", "significado de soñar con agua",
    "dame una rutina de ejercicio", "como reparar una llanta ponchada", "receta de enchiladas",
    "quien escribio don quijote", "cual es la velocidad de la luz", "como plantar un arbol",
    "dime el horoscopo de hoy", "como hacer cafe capuchino", "historia de la segunda guerra mundial",
    "cuantos planetas hay en el sistema solar", "como entrenar a un perro", "que hora es en japon",
    "dame numeros para la loteria", "como quitar una mancha de ropa", "canciones mas escuchadas",
    "quien pinto la mona lisa", "como preparar agua de horchata", "cual es el rio mas largo",
    "reglas del futbol soccer", "como hacer una carta formal", "sinonimo de inteligente",
    "cuanto mide el monte everest", "como funciona un motor de gasolina", "que es la fotosintesis",
    "dime un dato curioso de animales", "como hacer pan casero", "mejores playas de mexico",
    "quien invento el telefono", "como ahorrar dinero facil", "que significa lol",
    "cual es el animal mas rapido", "como hacer guacamole", "temperatura de ebullicion del agua",
    "recomendacion de libros de ciencia ficcion", "como se dice gracias en portugues",
    "donde comprar boletos de avion baratos"
]

# Construir DataFrame unificado
# dict.fromkeys deduplica conservando el orden (set() lo desordena y rompe la
# reproducibilidad del train_test_split entre ejecuciones).
data = []
for texto in dict.fromkeys(saludos):
    data.append({"texto": texto, "intencion": "saludo"})
for texto in dict.fromkeys(rastreo):
    data.append({"texto": texto, "intencion": "rastreo_folio"})
for texto in dict.fromkeys(garantias):
    data.append({"texto": texto, "intencion": "pregunta_garantias"})
for texto in dict.fromkeys(buscar):
    data.append({"texto": texto, "intencion": "buscar_producto"})
for texto in dict.fromkeys(cotizar):
    data.append({"texto": texto, "intencion": "pedir_cotizacion"})
for texto in dict.fromkeys(no_se):
    data.append({"texto": texto, "intencion": "no_se"})

df = pd.DataFrame(data)

# --- Combinación con el corpus existente (adición sobre el script original) ---
# Nunca se pierden las frases ya etiquetadas a mano; volver a ejecutar el
# script no añade duplicados porque el dedupe es por texto exacto.
if SALIDA.exists():
    previo = pd.read_csv(SALIDA)
    unido = pd.concat([previo, df], ignore_index=True)

    conteo = unido.groupby("texto")["intencion"].nunique()
    conflictos = conteo[conteo > 1].index.tolist()
    if conflictos:
        print("⚠ Textos con dos etiquetas distintas (se conserva la existente):")
        for texto in conflictos:
            etiquetas = sorted(unido.loc[unido["texto"] == texto, "intencion"].unique())
            print(f"   - {texto!r}: {etiquetas}")

    # keep="first": manda la etiqueta del corpus ya existente (etiquetado a mano)
    df = unido.drop_duplicates(subset="texto", keep="first")

# Orden canónico antes del shuffle: si no, el barajedo se aplica sobre el orden
# anterior del archivo y cada corrida produce un train_test_split distinto
# (mismo código, otras métricas). Con esto el CSV sale byte a byte idéntico.
df = (
    df.sort_values("texto", kind="stable")
    .sample(frac=1, random_state=42)
    .reset_index(drop=True)
)
df.to_csv(SALIDA, index=False, encoding="utf-8")

print(f"Total de ejemplos únicos generados: {len(df)}")
print("\nDistribución por intención:")
print(df["intencion"].value_counts().to_string())
