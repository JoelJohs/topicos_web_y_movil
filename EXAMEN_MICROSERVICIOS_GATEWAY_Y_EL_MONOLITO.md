           ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
             EXAMEN — MICROSERVICIOS, GATEWAY Y EL MONOLITO
                                CON API
              Tópicos Selectos de Tecnologías Web y Móvil

                            Eduardo Alcaraz
           ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


Nombre: Joel Josafat Hernández Saucedo Calificación :_________


Indicaciones
════════════

  Este examen *no* se aprueba de memoria. Casi todas las preguntas
  tienen una respuesta que «suena bien» y está mal, o dos opciones
  defendibles donde se califica el argumento.

  Reglas:

  • Expliquen el *porqué*. Una conclusión sin razonamiento vale la mitad
    (o menos).
  • Cuando digan «depende», digan *de qué*.
  • No hace falta código que compile; sí hace falta que el diseño cierre
    (quién llama a quién, qué pasa si algo falla, qué ve el cliente).
  • Pueden dibujar. Un dibujo contradictorio con el texto resta.

  Puntaje: *100 puntos* (10 × 10).


1 — La frase del compañero (10 puntos)
══════════════════════════════════════

  En el pizarrón quedó:

        La API separa clientes del servidor; los microservicios
        separan servidores entre sí.

  Un compañero dice: «Entonces, si mi monolito Django expone una API y
  además lo meto en Docker, ya cumplí las dos mitades de la frase.»

  a) Desarmen su argumento.

    - ¿Qué parte de la frase cree cumplir con la API? Al exponer los endpoints ya esta desacoplado el cliente del bakcned

    - ¿Qué parte cree cumplir con Docker? Que al tener docker es lo mimo que separar servidores

    - ¿En qué se equivoca en cada una? La api no garantiza desacoplamiento y docker es solo empaquetado aislado y no una parte de la arquitectura

  b) Den un contraejemplo mínimo: mismo código Django, *con* API y *con* Docker, que *sigamos* pudiendo llamar monolito. ¿Qué tendría que añadir (o partir) para que deje de serlo?
    - Añadir modulos, exponer la API REST y correr con docker conectado a una unica BD
    - Sigue siendo un monolito porque sigue desplegando de forma atomica y acopla datos y memoria
    - Para dejar de serlo requiere separar ciclos de vida y la persistencia en los servicio sde la BD

  c) ¿La frase del pizarrón habla de *tecnologías* (Docker, REST) o de *límites de proceso / despliegue*? Defiendan su lectura con lo que vieron en clase.

    - De límites de proceso / despliegue. Docker solo empaqueta y REST solo comunica; ninguno separa servidores por sí solo.
    - Puedo tener microservicios sin Docker (procesos en máquinas distintas) y Docker sin microservicios (un contenedor con todo).


2 — Tres rutas, una trampa (10 puntos)
══════════════════════════════════════

  El equipo muestra este `urls.py' de un solo proyecto Django:

  ┌────
  │ path("usuarios/", ...),
  │ path("pedidos/", ...),
  │ path("recomendar/", ...),
  └────

  y este `docker-compose.yml':

  ┌────
  │ services:
  │   api:
  │     build: .
  │     ports: ["8000:8000"]
  │     deploy:
  │       replicas: 3
  └────

  Afirman: «Tres rutas + tres réplicas = microservicios con alta
  disponibilidad.»

  a) Separen las dos ideas que mezclaron (rutas vs réplicas). ¿Qué problema resuelve cada una y cuál *no* resuelve? 
    
    - Resuelve el problema de las peticiones, mapea las rutas a funciones o vistas, pero no resuelve el asilamiento de recursos, fallos ni despliegue

  b) Si una de las tres réplicas se cae a mitad de un `POST /pedidos', ¿el sistema dejó de ser monolito? ¿Por qué sí o por qué no? 
    
    - No, ya que existen partes que aun funcionan 

  c) Rediseñen *solo con palabras* el `compose' para que sí ilustre microservicios (nombres de servicios y responsabilidades; no hace falta YAML perfecto). ¿Cuántas *imágenes distintas* mínimo y por qué esa cantidad?
    
    - gateway
    - servicio-usuario
    - servicio-pedido
    - bases de datos independientes

    - 3 imagenes para despliegue independiente


3 — El gateway que «hace de más» (10 puntos)
════════════════════════════════════════════

  Les proponen este diseño «para no complicar»:

        Un solo contenedor nginx+Python que: valida el JWT, elige
        el medio con el `.joblib', guarda el pedido en SQLite,
        manda el correo y devuelve el HTML.

  Lo llaman «API Gateway».

  a) ¿Es un gateway? Si no, ¿qué es? Usen la analogía del recepcionista (o otra) y digan qué oficios mezclaron.
   
    - No lo es, es un monolito, un gateway se limita a acciones de red y conexion.

  b) Mencionen *tres* consecuencias malas de ese diseño cuando el modelo pesado se reentrena cada semana y el correo empieza a fallar.
   
    1. Caida en cascada
    2. downtimes innecesarios
    3. concurrencias corruptas 

  c) Partan ese contenedor en piezas. Para cada pieza digan: ¿queda en el borde (gateway) o detrás? No inventen diez servicios: el mínimo que separe borde, logística e (si hace falta) aviso.
    - No se, supongo que Gateway y servicios, la api para recibir el trafico externo y los servicios para el trabajo de logica interna


4 — `localhost', la trampa favorita (10 puntos)
═══════════════════════════════════════════════

  Pedidos corre en un contenedor. Recomendar en otro, misma Compose.
  Alguien «arregla» la conexión así:

  ┌────
  │ RECOMENDAR_URL=http://127.0.0.1:8002
  └────

  En su laptop, *sin* Docker, ese `curl' a `127.0.0.1:8002' sí
  funcionaba.

  a) Expliquen por qué en Compose ese arreglo suele fallar *aunque* Recomendar esté sano. ¿A qué proceso apunta `127.0.0.1' desde dentro de Pedidos?
    
    - Porque no todas las interfaces son copartidas por toda la maquina host o sus contenedores

  b) ¿Por qué `http://recomendar:8002' sí tiene chance de funcionar? ¿Quién «inventa» el nombre `recomendar'?
    
    - Docker crea una red virtual donde los contenedores pueden comunicarse entre si
    - los "inventa" un servidor dns interno


  c) Ahora Recomendar se muda a la laptop de otro alumno (`192.168.0.57'). Escriban la URL que pondrían *y* dos cosas que tienen que ser verdad en la WiFi para que no sea teatro (puertos, firewall, etc.). Si solo cambian la URL y nada más, ¿qué puede seguir zfallando?

    - URL: `http://192.168.0.57:8002`
    - Que estén en la misma red sin AP isolation y que el firewall de esa laptop permita el puerto 8002.
    - Si solo cambian la URL: la IP puede cambiar, el firewall puede bloquear o el servicio puede estar escuchando en localhost.


5 — Fallo parcial con números (10 puntos)
═════════════════════════════════════════

  Escenario medido en laboratorio (inventado pero coherente):

  • 1000 `POST /pedidos' por hora en promedio.
  • Recomendar tarda 200 ms cuando está bien.
  • El 5 % del tiempo Recomendar no responde (timeout 3 s).
  • Pedidos, si hay timeout, usa plan B (moto) y responde 200 en 50 ms.
  • El gateway añade 5 ms.

  a) En la hora «normal» (Recomendar bien), ¿el cliente espera ~200 ms o ~3 s? ¿Quién pone el tiempo dominante?
    - El servidor

  b) En el 5 % malo, con plan B: ¿el cliente ve error o pedido creado? ¿Qué «mentira útil» están aceptando (medio quizá no óptimo)?
    - Desde la vista del cliente la petición no falla
    - la mentira util es que el sistema asegura al cliente que el pedido fue asignado

  c) Un compañero dice: «Mejor que Pedidos *reintente* 10 veces hasta que Recomendar vuelva; así nunca usamos plan B.» ¿Qué le pasa a la cola de peticiones y al gateway si Recomendar está caído 10 minutos? ¿Plan B siempre es peor que reintentar? Argumenten.

    - La cola se llena: cada petición espera hasta 30 s (10 × 3 s), se agotan los workers y el gateway empieza a tirar 502/504.
    - No, plan B no siempre es peor: para despachar, responder en 50 ms con moto es mejor que esperar 30 s o fallar. Reintentar solo sirve si el fallo es temporal y con límite/backoff.


6 — Apagan el «edificio equivocado» (10 puntos)
═══════════════════════════════════════════════

  Tres contenedores: gateway, pedidos, recomendar. Hacen tres
  experimentos *por separado*:

  1. `docker compose stop gateway'
  2. `docker compose stop pedidos'
  3. `docker compose stop recomendar'

  Para *cada* experimento digan qué ve el navegador en `http://IP:8080/' (página / crear pedido) y qué sigue vivo por dentro. No basta «no jala»: digan *qué* no jala y qué sí podría seguir respondiendo si alguien hablara por dentro de la red.

  Luego: ¿en cuál de los tres el sistema «parece» más muerto hacia afuera aunque más piezas sigan arriba? ¿Qué les enseña eso del borde?

    - En el experimento 1 porque en el navegador ni siquiera recibe una respuesta


7 — WiFi del salón, conflicto de roles (10 puntos)
══════════════════════════════════════════════════

  Cuatro alumnos:

  • Ana: gateway + HTML
  • Beto: pedidos
  • Carla: recomendar
  • Diana: «yo también levanté un gateway en mi laptop por si Ana falla»

  Todos en la misma WiFi. El cliente (otro equipo) configura a veces la
  IP de Ana y a veces la de Diana.

  a) ¿Qué problema de *diseño* introdujo Diana aunque «todo responda 200»? (Piensen en una sola puerta vs dos puertas.)

    - Dos puertas de entrada. El cliente no sabe cuál es la buena y puede haber respuestas distintas o pedidos duplicados.

  b) Beto configuró `RECOMENDAR_URL=http://localhost:8002' porque en su máquina desarrolló Pedidos y Recomendar juntos. En el salón Recomendar está en la laptop de Carla. ¿Qué falla y cómo lo corrigen *sin* juntar otra vez los dos servicios en la laptop de Beto?

    - `localhost` apunta a la laptop de Beto, no a la de Carla. Se corrige con `RECOMENDAR_URL=http://IP-de-Carla:8002`, sin mover el servicio.

  c) La WiFi del campus aísla clientes («AP isolation»). `ping' entre alumnos falla. ¿Pueden hacer la práctica tal cual? Si no, propongan *un* plan B de laboratorio que preserve la lección «procesos separados» (aunque no sea WiFi del salón).

    - Tal cual no, porque AP isolation impide que se vean entre laptops.
    - Plan B: una red overlay (Tailscale/ZeroTier) o un switch de laboratorio sin aislamiento; los procesos siguen separados.


8 — El front que conoce demasiado (10 puntos)
═════════════════════════════════════════════

  El HTML hace esto al enviar el formulario:

  ┌────
  │ await fetch("http://192.168.1.20:8002/sugerir", { ... }); // Recomendar
  │ await fetch("http://192.168.1.30:8001/pedidos", { ... }); // Pedidos
  └────

  El autor dice: «Más rápido: me salto el gateway.»

  a) Listen *tres* problemas (seguridad, cambio de IP, orden de
  llamadas, consistencia del folio, CORS, etc.).

    1. Seguridad: quedan expuestos Pedidos y Recomendar sin auth ni rate limit.
    2. Cambio de IP: si se mueve un servicio, el HTML se rompe.
    3. Consistencia: dos llamadas no son atómicas; se puede duplicar el folio o quedar a medias.

  b) Rediseñen la secuencia correcta con gateway: *una* llamada desde el
  navegador. ¿Quién habla con Recomendar y por qué no el navegador?

    - Navegador → gateway (`POST /pedidos`) → Pedidos. Pedidos habla con Recomendar por dentro.
    - El navegador no debe hablar con Recomendar: no conoce su IP, evita CORS y el folio se crea en un solo lugar.

  c) El selector de modelo (`arbol=|=bosque=|=red') va en el JSON. Si el
  front llama directo a Recomendar *y* a Pedidos, ¿quién debería crear
  el folio para no duplicar lógica? ¿Qué invariante rompen si los dos
  «crean» algo?

    - El folio lo debe crear Pedidos, que es el dueño del pedido.
    - Si los dos crean algo se rompe «un pedido = un folio» y salen folios duplicados.


9 — El LLM vendedor (10 puntos)
═══════════════════════════════

  Producto: tienda + envíos.

  • Modelo `.joblib': medio de transporte.
  • LLM: texto para convencer al cliente en la ficha del producto.

  Un arquitecto propone *un solo* microservicio `cerebro' que: recibe el
  carrito, elige el medio con el árbol *y* genera el pitch de ventas con
  el LLM, todo en la misma petición `/inteligente'.

  a) Critiquen el nombre y el corte. ¿Qué dos oficios distintos
  mezclaron? ¿Qué falla cuando el LLM tarda 8 s y el despacho necesita
  responder en < 500 ms?

    - «Cerebro» mezcla dos oficios: elegir transporte con el `.joblib` (rápido) y generar texto con el LLM (lento).
    - Con un LLM de 8 s, el despacho no llega a < 500 ms: se bloquea la petición y se cae el flujo.

  b) Propongan dos endpoints (o dos servicios) y digan cuál usa el
  *front de tienda* y cuál el *flujo de pedido/envío*.

    - `POST /despacho/sugerir` (`.joblib`): lo usa el flujo de pedido/envío.
    - `POST /producto/{id}/pitch` (LLM): lo usa el front de tienda.

  c) El LLM vive en un server con GPU en otra red. El front de tienda
  ¿apunta a la GPU o al gateway? Si mañana cambian de proveedor LLM
  (otro host), ¿qué archivo/config quieren tocar *una sola vez*?

    - El front apunta al gateway, no a la GPU.
    - Si cambian de proveedor, se toca solo la config del servicio LLM (`LLM_BASE_URL`/API key) una vez.


10 — El inversionista y la semana imposible (10 puntos)
═══════════════════════════════════════════════════════

  Hoy:

  • Panel interno: monolito Django (funciona, poco tráfico).
  • App clientes: gateway + pedidos + recomendar.
  • Idea: LLM de ventas (aún no).
  • Equipo: 5 personas.
  • Inversionista: «Todo a microservicios en 7 días, incluido el panel,
    o no hay dinero.»

  a) Escriban la respuesta al inversionista (máx. 8 líneas) con postura
  *y* riesgo concreto si obedecen a ciegas.

    - «No partimos el panel en 7 días: los microservicios son herramienta, no meta. Con 5 personas, partirlo a ciegas nos deja más fallos y el panel que ya funciona se vuelve el riesgo. Esta semana: auth + rate limit, sacar el reentrenamiento del camino de Pedidos y el LLM con plan B. En 30 días medimos y partimos solo lo que duela.»

  b) Ordenen *estas cuatro* iniciativas de más a menos urgente para
  *esta* semana y justifiquen el orden (no el catálogo soñado):

  1. Partir el panel Django en 6 microservicios.
  2. Sacar el reentrenamiento del `.joblib' a un pipeline que no tumbe
     Pedidos.
  3. Meter auth + rate limit en el gateway público.
  4. Subir el LLM de ventas a producción sin timeouts ni plan B.

    - Orden: 3 → 2 → 4 → 1.
    - 3: seguridad inmediata y barata.
    - 2: el reentrenamiento ya puede tumbar Pedidos.
    - 4: el LLM da valor pero no bloquea.
    - 1: partir el panel no tiene problema medido y es lo más riesgoso.

  c) Inventen *una* métrica que les diga «ya toca partir X del monolito»
  (no «porque está de moda»). Tiene que ser observable (tiempo, errores,
  despliegues, equipo…).

    - Cuando un cambio en un módulo obligue a desplegar todo el panel y el 30 % de los despliegues se retrase por conflictos (o su p95 pase de 2 s), ese módulo se parte.

  d) Cierren con una frase propia (no copien el apunte) que capture:
  ¿microservicios son el objetivo o la herramienta?

    - «Los microservicios son una herramienta para cambiar una parte sin tumbar el todo; si no hay problema, solo agregas formas de caerte.»
