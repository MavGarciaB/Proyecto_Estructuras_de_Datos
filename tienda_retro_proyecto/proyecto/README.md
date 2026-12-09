# 🕹️ Tienda Retro: dólares vs colones

Pipeline ETL en Python que combina **dos fuentes de datos distintas** (una base SQL de ventas y una API de tipos de cambio) para responder una pregunta concreta de negocio:

> Una tienda de videojuegos retro pone sus precios en **dólares**, pero hace sus cuentas en **colones**. ¿Cuánto le afecta el tipo de cambio?

El proyecto incluye el pipeline por consola (`pipeline.py`) y una interfaz web con Streamlit (`app.py`) con estética retro.

---

## 1. La historia que cuentan los datos

Las tiendas de videojuegos retro en Costa Rica importan sus productos y los publican en dólares, pero cobran, pagan alquiler y planillas en colones. Si el dólar baja, el mismo juego de 45 USD se convierte en menos colones y el ingreso real de la tienda cae sin que se haya vendido ni una unidad menos.

Una sola fuente no puede contar esto:

- La **base de ventas** sabe cuánto se vendió y a qué precio en USD, pero no sabe nada del tipo de cambio.
- La **API de tipos de cambio** sabe cuánto valía el dólar cada semana, pero no sabe qué vendió la tienda.

Solo al **cruzarlas por fecha** aparece la información nueva: cuántos colones entraron realmente y cuántos se ganaron o se dejaron de ganar por el movimiento del dólar.

---

## 2. Las dos fuentes de datos

| | Fuente 1 | Fuente 2 |
|---|---|---|
| **Qué es** | Base de datos SQLite `tienda_retro.db` | API pública Frankfurter v2 |
| **Formato** | Tablas relacionales (`productos`, `ventas`), se consulta con SQL | JSON por HTTP |
| **Contenido** | Ventas de la tienda: fecha, producto, cantidad, precio en USD | Tipo de cambio USD → CRC por semana |
| **Origen** | **Simulada**: la genera `crear_base.py` con semilla fija (`random.seed(42)`). No son ventas reales. | **Real y externa**: API gratuita y de código abierto, sin llave, que reúne tasas de referencia publicadas por bancos centrales. Entre sus proveedores figura el Banco Central de Costa Rica. |
| **Quién la controla** | La tienda (nosotros) | Un tercero, cambia cada semana |

**Cómo se combinan:** cada venta toma el tipo de cambio de la semana en que ocurrió, con una unión por fecha (`pd.merge_asof`). Las columnas `ingreso_crc`, `ingreso_crc_tipo_inicial` y `diferencia_cambiaria_crc` **solo existen si se juntan las dos fuentes**; con una sola, no se pueden calcular.

> **Transparencia:** las ventas son simuladas a propósito (con errores sembrados para practicar limpieza). El tipo de cambio sí es real.

---

## 3. Arquitectura del pipeline

```
   ┌───────────────────┐        ┌──────────────────────────┐
   │ tienda_retro.db   │        │ API Frankfurter v2       │
   │ (SQL: ventas +    │        │ (JSON: USD→CRC semanal)  │
   │  productos)       │        │ + copia local de respaldo│
   └─────────┬─────────┘        └────────────┬─────────────┘
             │ EXTRACT (JOIN, GROUP BY)      │ EXTRACT (requests)
             └───────────────┬───────────────┘
                             ▼
                  TRANSFORM  (limpieza + merge_asof por fecha
                              + columnas en colones)
                             ▼
                  LOAD       (CSV + tabla SQLite en salida/)
                             ▼
                  ANALYZE    (3 preguntas → respuestas + 3 gráficos)
```

El mismo código sirve para dos interfaces: consola (`pipeline.py`) y web (`app.py`, que importa las funciones de `pipeline.py`).

---

## 4. Estructura del proyecto

```
tienda_retro_proyecto/
├── pipeline.py              # ETL completo + análisis (consola)
├── app.py                   # Interfaz Streamlit (usa pipeline.py)
├── crear_base.py            # Crea tienda_retro.db con datos simulados (empieza de cero)
├── agregar_productos.py     # Suma productos y ventas simuladas sin borrar nada
├── requirements.txt         # Dependencias
├── tienda_retro.db          # Fuente 1 (se genera con crear_base.py)
├── assets/
│   └── logo.png             # Logo de la interfaz
├── data/
│   └── tipo_cambio_cache.csv    # Copia de respaldo de la API (se crea sola)
└── salida/                  # Resultados (se crea sola)
    ├── ventas_en_colones.csv
    ├── resultado.db
    ├── respuestas.txt
    ├── 1_ingresos_por_categoria.png
    ├── 2_tipo_de_cambio.png
    └── 3_diferencia_cambiaria.png
```

---

## 5. Cómo correrlo

Requiere Python 3.10 o superior. Desde la carpeta del proyecto (PowerShell en Windows):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python crear_base.py          # solo la primera vez (genera tienda_retro.db)
python pipeline.py            # pipeline por consola: ETL + respuestas + gráficos
streamlit run app.py          # interfaz web (se abre en el navegador)
```

Para detener Streamlit: **Ctrl + C** en la terminal.

Opcional: `python agregar_productos.py` agrega *Game Boy Advance* y *Pokemon rojo fuego* (con 60 ventas simuladas cada uno) sin borrar lo existente. **No vuelvas a correr `crear_base.py`** después de eso: borra y recrea toda la base.

**Requiere internet** solo para la API. Si la API falla, el pipeline usa la copia guardada en `data/tipo_cambio_cache.csv` y avisa en pantalla. Si no hay API ni copia, se detiene con un mensaje claro.

---

## 6. Documentación de las funciones

### `pipeline.py`

| Función | Qué hace | Devuelve |
|---|---|---|
| `extraer_sql()` | Se conecta a `tienda_retro.db` y ejecuta dos consultas: un **JOIN** que pega a cada venta los datos de su producto, y un **GROUP BY** que resume las unidades vendidas por producto. Lanza `FileNotFoundError` si la base no existe. | `(ventas, resumen)`, dos DataFrames |
| `extraer_api()` | Pide a la API Frankfurter el USD→CRC semanal (`group=week`) entre 2025-01-01 y 2026-11-30. Valida que la respuesta traiga las columnas `date` y `rate`. Si funciona, guarda una copia en `data/`. Si falla (sin internet, formato distinto, respuesta vacía), usa la copia; si tampoco existe, lanza `RuntimeError`. | `(datos, mensaje)` con el origen de los datos |
| `transformar(ventas, cambio)` | Limpia las dos fuentes, las une por fecha y calcula las columnas en colones (detalle abajo). Verifica con un `assert` que ninguna venta quede duplicada. | `(df, log)`, el DataFrame final y un diccionario con los conteos de la limpieza |
| `cargar(df)` | Guarda el resultado en `salida/ventas_en_colones.csv` y en la tabla `ventas_en_colones` de `salida/resultado.db`. Usa `if_exists="replace"`, así correrlo dos veces no duplica filas. | nada |
| `guardar_grafico(...)` | Auxiliar: pone título y ejes, guarda el PNG en `salida/` y cierra la figura. | nada |
| `analizar(df)` | Responde las 3 preguntas de la sección 8: imprime las tablas, escribe una respuesta en una frase por pregunta, guarda 3 gráficos y deja las respuestas en `salida/respuestas.txt`. | nada |
| `main()` | Orquesta todo: Extract → Transform → Load → Analyze. Convierte los errores de extracción en un mensaje y una salida limpia. | nada |

**Qué limpia `transformar()`:**

| Fuente | Problema | Solución |
|---|---|---|
| SQL | Categorías escritas distinto (`CONSOLAS`, `consolas `, `Consolas`) | `str.strip().str.capitalize()` las unifica |
| SQL | `cantidad` o `precio_usd` vacíos | Se descartan esas ventas y se reporta cuántas |
| API | Valores no numéricos | `pd.to_numeric(errors="coerce")` y se eliminan los vacíos |
| API | Semanas repetidas | `drop_duplicates` por fecha |
| Unión | Ventas sin tipo de cambio (fuera del rango de la API) | Se descartan y se reporta cuántas |

**Columnas nuevas que crea** (solo posibles con las dos fuentes):

| Columna | Fórmula | Significado |
|---|---|---|
| `ingreso_usd` | `cantidad × precio_usd` | Lo que vale la venta en dólares |
| `ingreso_crc` | `ingreso_usd × tipo_cambio` | Colones que realmente entraron esa semana |
| `ingreso_crc_tipo_inicial` | `ingreso_usd × primer tipo de cambio` | Colones que habrían entrado con el dólar de enero 2025 |
| `diferencia_cambiaria_crc` | `ingreso_crc − ingreso_crc_tipo_inicial` | Colones ganados (+) o perdidos (−) por el movimiento del dólar |
| `mes` | formato `AAAA-MM` | Para agrupar mensualmente |

### `app.py` (interfaz Streamlit)

| Elemento | Qué hace |
|---|---|
| `obtener_ventas()` | Llama a `etl.extraer_sql()`. Cacheada con `st.cache_data`. |
| `obtener_cambio()` | Llama a `etl.extraer_api()`. Cacheada una hora. |
| `preparar(ventas, cambio)` | Llama a `etl.transformar()`. Cacheada, así mover un filtro no repite el ETL. |
| `tarjeta(titulo, valor, color, nota)` | Genera el HTML de una tarjeta de métrica con estilo retro. |
| Panel derecho | Filtros que **empiezan vacíos**: productos (selector con los nombres reales), rango de fechas y categorías. Solo se aplican los que el usuario llena. Incluye botones para descargar el CSV y guardar en `salida/`. |
| Tarjetas | Ventas, ingresos en USD, ingresos en colones y diferencia cambiaria con su porcentaje. |
| Pestañas | **Categorías** (P1), **Tipo de cambio** (P2), **Diferencia** (P3) y **Calidad** (resumen de la limpieza y datos finales). |
| Estilo | Fuentes *Press Start 2P* y *VT323*, bordes y sombras duras, paleta del logo (verde agua, morado, rojo y amarillo). Las fuentes vienen de Google Fonts. |

### `crear_base.py`
Crea `tienda_retro.db` desde cero: 12 productos y 1 200 ventas simuladas entre 2025-01-01 y 2026-11-30, con semilla fija, así siempre sale la misma base. Siembra errores a propósito: categorías con mayúsculas y espacios distintos, un producto con precio vacío (*Cable AV*) y ~2 % de ventas con cantidad vacía. Si se agregan productos a la lista `PRODUCTOS`, la lista `pesos` debe tener el mismo número de elementos.

### `agregar_productos.py`
Inserta productos nuevos sin borrar nada: el `id` lo asigna SQLite, salta los que ya existen por nombre (se puede correr varias veces) y puede generar ventas simuladas para que el producto aparezca en el análisis (`VENTAS_POR_PRODUCTO`).

---

## 7. Diccionario del resultado (`ventas_en_colones`)

`id_venta`, `fecha`, `cantidad`, `producto`, `categoria`, `precio_usd` vienen de la base SQL. `semana` y `tipo_cambio` vienen de la API. `ingreso_usd`, `ingreso_crc`, `ingreso_crc_tipo_inicial`, `diferencia_cambiaria_crc` y `mes` se calculan al combinar ambas (ver tabla de la sección 6).

---

## 8. Preguntas de análisis

| # | Pregunta | Cómo se responde | Gráfico |
|---|---|---|---|
| P1 | ¿Qué categoría genera más ingresos en colones? | Suma de `ingreso_crc` por categoría | `1_ingresos_por_categoria.png` |
| P2 | ¿Cómo se movió el tipo de cambio en el periodo? | Primer y último valor semanal, y variación porcentual | `2_tipo_de_cambio.png` |
| P3 | ¿Cuántos colones se ganaron o se dejaron de recibir por ese movimiento? | Suma de `diferencia_cambiaria_crc`, como total, porcentaje, por mes y por año | `3_diferencia_cambiaria.png` |

### Resultados

`python pipeline.py` escribe las respuestas con los números reales en `salida/respuestas.txt`. Pegarlas aquí después de correr el pipeline con la API real:

```
[COMPLETAR: pegar el contenido de salida/respuestas.txt]
```

**Interpretación:** [COMPLETAR: 2 o 3 frases propias sobre qué significan los números para la tienda, por ejemplo si el dólar subió o bajó y qué le pasó al ingreso real].

---

## 9. Decisiones de diseño y su porqué

| Decisión | Por qué |
|---|---|
| Una base SQL + una API en vez de dos archivos | Son dos sistemas distintos (relacional y HTTP/JSON), con dueños y formatos distintos. Es la combinación realista de un ETL. |
| Tipo de cambio **semanal** (`group=week`) y no diario | Reduce el tamaño de la respuesta y alcanza para ver la tendencia. Es una aproximación: toda venta de la semana usa el mismo tipo de cambio. |
| `merge_asof` con `direction="backward"` y tolerancia de 6 días | Cada venta toma el tipo de cambio **más reciente anterior o igual a su fecha**, sin usar información del futuro. La tolerancia evita que una venta tome un valor demasiado viejo. |
| Referencia fija: el primer tipo de cambio del periodo | Permite medir el efecto del cambio contra un punto estable: "¿qué habría pasado si el dólar se hubiera quedado igual?". |
| Copia local de la API (`tipo_cambio_cache.csv`) | El pipeline no se cae si no hay internet el día de la presentación. |
| Validar el formato de la respuesta de la API | Si la API cambia su estructura, falla con un mensaje claro en vez de producir datos incorrectos. |
| `if_exists="replace"` al cargar | Hace el pipeline **idempotente**: correrlo dos veces da el mismo resultado, sin filas duplicadas. |
| `assert id_venta.is_unique` después de la unión | Comprueba que la unión no duplicó ventas; sería un error silencioso que inflaría los ingresos. |
| Descartar (y reportar) filas incompletas en vez de inventar valores | No se imputan precios ni cantidades; cada descarte queda contado en el log y en la pestaña Calidad. |
| Datos de ventas simulados con semilla fija | Reproducibilidad: todo el que corra `crear_base.py` obtiene la misma base. Los errores sembrados permiten demostrar la limpieza. |
| ETL en `pipeline.py` y la interfaz en `app.py` | Una sola lógica para consola y web, sin código duplicado. |
| Filtros que empiezan vacíos | El usuario decide qué buscar; vacío significa "sin filtro", no "sin datos". |

---

## 10. Limitaciones conocidas

- Las **ventas son simuladas**: los resultados describen el método, no el negocio de una tienda real.
- La API cubre del 2025-01-01 al 2026-11-30. Las ventas fuera de ese rango (más 6 días de tolerancia) se descartan y se cuentan en `sin_cambio`.
- El tipo de cambio es de referencia (punto medio) y semanal; una tienda real usa el tipo de compra o venta del día.
- El punto de referencia es el primer valor de la API, no el de la primera venta.
- Con `Cable AV` (sin precio) ocurre a propósito: sus ventas se descartan y el producto no aparece en el análisis.
- Si se despliega en Streamlit Community Cloud, los archivos guardados en `salida/` no son permanentes; para llevarse los resultados se usa el botón de descarga.

---

## 11. Declaración de uso de IA

**Nivel de uso: parcial.** Herramienta: **Claude (Anthropic)**, usada como asistente de programación en una conversación de chat.

> ⚠️ Los campos entre `[COMPLETAR ...]` deben llenarse con lo que realmente hizo cada integrante antes de entregar. Una declaración solo vale si coincide con la realidad.

### Qué hizo la IA (específico)

| Parte | Aporte de la IA |
|---|---|
| `app.py` | Escribió la interfaz Streamlit completa: pestañas, filtros, tarjetas y gráficos, a partir del código del pipeline que ya existía. |
| Estilo visual | Propuso y escribió el CSS retro (fuentes, bordes, sombras), eligió la paleta a partir de la imagen del logo y procesó el logo (recorte y fondo transparente). |
| Refactor de `pipeline.py` | Cambió las funciones para que puedan usarse desde la app: errores como excepciones en vez de `SystemExit`, y retorno del `log` de limpieza y del mensaje de la API. |
| `analizar()` | Agregó las frases de respuesta y el archivo `respuestas.txt`. |
| `agregar_productos.py` | Escribió el script para sumar productos sin borrar la base. |
| Depuración | Ayudó a encontrar por qué la base quedó vacía: `pesos` tenía 12 valores y la lista de productos 2. |
| Este README | Redactó el borrador a partir del código. |

### Qué hicimos nosotros

| Parte | Autoría |
|---|---|
| Idea del proyecto, elección de las dos fuentes y las 3 preguntas | [COMPLETAR: quién y cómo] |
| Código original del ETL (`extraer_sql`, `extraer_api`, `transformar`, `cargar`, `analizar`) | [COMPLETAR: escrito por nosotros / con ayuda de IA, y en qué partes] |
| `crear_base.py` (productos, errores sembrados, ventas) | [COMPLETAR] |
| Revisión y pruebas del código generado por la IA | [COMPLETAR: qué probamos nosotros, por ejemplo correr el pipeline con la API real, revisar los filtros, leer cada función] |
| Interpretación de los resultados (sección 8) | [COMPLETAR] |

### Cómo se verificó el código generado por la IA

[COMPLETAR: describir qué se ejecutó y qué se comprobó personalmente, por ejemplo que `python pipeline.py` corre sin errores, que `resultado.db` no duplica filas al correr dos veces y que los totales de la app coinciden con el CSV.]

---

## 12. Publicar la app (opcional)

La app puede publicarse gratis en **Streamlit Community Cloud**: se sube el proyecto a un repositorio de GitHub (incluyendo `tienda_retro.db`, `assets/logo.png` y, de preferencia, `data/tipo_cambio_cache.csv` como respaldo) y se crea la app desde share.streamlit.io eligiendo `app.py` como archivo principal.