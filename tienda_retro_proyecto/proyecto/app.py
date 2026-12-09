"""Tienda retro: ¿cuánto le afecta el tipo de cambio a una tienda que
pone precios en dólares pero hace sus cuentas en colones?

Interfaz con Streamlit (estilo retro, colores del logo).
El ETL vive en pipeline.py; aquí solo se usa y se muestra.
    pip install -r requirements.txt
    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

import pipeline as etl

LOGO = Path(__file__).parent / "assets" / "logo.png"

# Paleta sacada del logo
VERDE, MORADO, ROJO, AMARILLO = "#1C9D79", "#5B5EA6", "#9B1C31", "#F0BE50"


# ───────── ETL (viene de pipeline.py, con caché para que la app sea rápida) ─────────
@st.cache_data(show_spinner="Leyendo la base SQL...")
def obtener_ventas():
    ventas, _ = etl.extraer_sql()
    return ventas


@st.cache_data(ttl=3600, show_spinner="Consultando el tipo de cambio...")
def obtener_cambio():
    return etl.extraer_api()


@st.cache_data(show_spinner="Limpiando y uniendo los datos...")
def preparar(ventas, cambio):
    return etl.transformar(ventas, cambio)


# ───────── PIEZA 5: ESTILO RETRO ─────────
ESTILO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');
:root{--verde:#1C9D79;--morado:#5B5EA6;--rojo:#9B1C31;--amarillo:#F0BE50;
      --aqua:#D5F8EC;--fondo:#F0FFFB;--tinta:#231F20;}

.stApp{background:var(--fondo);}
.block-container{padding-top:2rem;max-width:1300px;}

/* Texto: VT323 para leer, Press Start 2P para títulos y etiquetas */
.stApp p, .stApp li, .stApp label, [data-testid="stMarkdownContainer"],
[data-testid="stCaptionContainer"], input{
  font-family:'VT323','Courier New',monospace; font-size:1.3rem; color:var(--tinta);}
.stApp h1, .stApp h2, .stApp h3{
  font-family:'Press Start 2P',monospace !important; font-size:.85rem !important;
  line-height:1.7 !important; color:var(--tinta);}
[data-testid="stWidgetLabel"] p{
  font-family:'Press Start 2P',monospace !important; font-size:.6rem !important;}

/* Cabecera */
.titulo{font-family:'Press Start 2P',monospace;font-size:2rem;line-height:1.3;
        letter-spacing:2px;text-shadow:4px 4px 0 var(--tinta);margin:0;}
.subtitulo{font-family:'VT323',monospace;font-size:1.6rem;margin-top:.6rem;color:#444;}

/* Tarjetas de métricas */
.tarjeta{background:#fff;border:3px solid var(--tinta);padding:.8rem 1rem;height:100%;}
.t-label{font-family:'Press Start 2P',monospace;font-size:.55rem;color:#555;
         line-height:1.6;margin-bottom:.5rem;}
.t-valor{font-family:'VT323',monospace;font-size:2.4rem;line-height:1;color:var(--tinta);}
.t-nota{font-family:'VT323',monospace;font-size:1.2rem;margin-top:.2rem;}

/* Panel de búsqueda (derecha) */
.st-key-panel{background:var(--aqua);border:4px solid var(--tinta) !important;
  border-radius:0 !important;box-shadow:8px 8px 0 var(--morado);padding:1rem;}
.panel-titulo{font-family:'Press Start 2P',monospace;font-size:.8rem;
  background:var(--tinta);color:var(--amarillo);padding:.6rem .8rem;margin-bottom:1rem;}

/* Inputs cuadrados */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div{
  border-radius:0 !important;border:2px solid var(--tinta) !important;background:#fff !important;}
[data-baseweb="tag"]{background:var(--morado) !important;color:#fff !important;border-radius:0 !important;}

/* Botones */
.stButton button, .stDownloadButton button{
  border-radius:0;border:3px solid var(--tinta);background:var(--amarillo);
  color:var(--tinta);box-shadow:4px 4px 0 var(--tinta);}
.stButton button p, .stDownloadButton button p{
  font-family:'Press Start 2P',monospace !important;font-size:.55rem !important;}
.stButton button:hover, .stDownloadButton button:hover{
  background:var(--verde);color:#fff;border-color:var(--tinta);}
.stButton button:hover p, .stDownloadButton button:hover p{color:#fff;}

/* Pestañas */
button[data-baseweb="tab"] p{font-family:'Press Start 2P',monospace !important;font-size:.6rem !important;}
button[data-baseweb="tab"][aria-selected="true"] p{color:var(--morado);}
[data-baseweb="tab-highlight"]{background:var(--rojo) !important;height:4px !important;}
</style>
"""


def tarjeta(titulo, valor, color, nota="", color_nota="#444"):
    return (f'<div class="tarjeta" style="box-shadow:6px 6px 0 {color}">'
            f'<div class="t-label">{titulo}</div>'
            f'<div class="t-valor">{valor}</div>'
            f'<div class="t-nota" style="color:{color_nota}">{nota}&nbsp;</div></div>')


# ───────── PIEZA 6: INTERFAZ ─────────
st.set_page_config(page_title="Tienda retro", page_icon=str(LOGO) if LOGO.exists() else "🕹️",
                   layout="wide")
st.markdown(ESTILO, unsafe_allow_html=True)

# Cabecera: logo + título con letras en los colores del logo
colores = [MORADO, VERDE, AMARILLO, ROJO]
titulo = "".join(f'<span style="color:{colores[i % 4]}">{c}</span>' if c != " " else " "
                 for i, c in enumerate("TIENDA RETRO"))
c_logo, c_titulo = st.columns([1, 6], vertical_alignment="center")
with c_logo:
    if LOGO.exists():
        st.image(str(LOGO), width=120)
with c_titulo:
    st.markdown(f'<p class="titulo">{titulo}</p>'
                '<p class="subtitulo">Precios en dólares, cuentas en colones. '
                '¿Cuánto pesa el tipo de cambio?</p>', unsafe_allow_html=True)

# Cargar y transformar (con manejo de errores amigable)
try:
    ventas = obtener_ventas()
    cambio, msg_api = obtener_cambio()
    df, log = preparar(ventas, cambio)
except (FileNotFoundError, RuntimeError) as error:
    st.error(str(error))
    st.stop()

# Layout: contenido a la izquierda, panel de búsqueda a la derecha
cuerpo, panel = st.columns([3, 1], gap="large")

with panel:
    with st.container(key="panel"):
        st.markdown('<div class="panel-titulo">BUSCAR</div>', unsafe_allow_html=True)
        buscar = st.text_input("Producto", placeholder="ej. Game Boy")
        f_min, f_max = df["fecha"].min().date(), df["fecha"].max().date()
        rango = st.date_input("Fechas", (f_min, f_max), min_value=f_min, max_value=f_max)
        categorias = sorted(df["categoria"].unique())
        elegidas = st.multiselect("Categorías", categorias, default=categorias)

if len(rango) != 2:
    with cuerpo:
        st.info("Elige la fecha final del rango para continuar.")
    st.stop()

filtrado = df[(df["fecha"].dt.date >= rango[0]) & (df["fecha"].dt.date <= rango[1])
              & (df["categoria"].isin(elegidas))]
if buscar:
    filtrado = filtrado[filtrado["producto"].str.contains(buscar, case=False, na=False, regex=False)]

with panel:
    with st.container(key="panel_botones"):
        st.download_button("DESCARGAR CSV", filtrado.to_csv(index=False, encoding="utf-8-sig"),
                           file_name="ventas_en_colones.csv", mime="text/csv", width="stretch")
        if st.button("GUARDAR EN SALIDA/", width="stretch"):
            etl.cargar(filtrado)
            st.success(f"Guardadas {len(filtrado)} ventas.")

with cuerpo:
    if filtrado.empty:
        st.warning("No hay ventas con esos filtros.")
        st.stop()

    # Métricas principales
    total_dif = filtrado["diferencia_cambiaria_crc"].sum()
    pct = total_dif / filtrado["ingreso_crc_tipo_inicial"].sum() * 100
    color_dif = VERDE if total_dif >= 0 else ROJO
    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(tarjeta("VENTAS", f"{len(filtrado):,}", MORADO), unsafe_allow_html=True)
    m2.markdown(tarjeta("INGRESOS USD", f"${filtrado['ingreso_usd'].sum():,.0f}", AMARILLO),
                unsafe_allow_html=True)
    m3.markdown(tarjeta("INGRESOS CRC", f"₡{filtrado['ingreso_crc'].sum():,.0f}", VERDE),
                unsafe_allow_html=True)
    m4.markdown(tarjeta("DIF. CAMBIARIA", f"₡{total_dif:,.0f}", ROJO,
                        f"{pct:+.1f}% vs enero 2025", color_dif), unsafe_allow_html=True)
    st.write("")

    # Pestañas con las 3 preguntas
    tab1, tab2, tab3, tab4 = st.tabs(["CATEGORÍAS", "TIPO DE CAMBIO", "DIFERENCIA", "CALIDAD"])

    with tab1:
        st.subheader("¿Qué categoría genera más ingresos en colones?")
        por_categoria = (filtrado.groupby("categoria")["ingreso_crc"].sum()
                         .sort_values(ascending=False) / 1_000_000)
        st.bar_chart(por_categoria, y_label="Millones de colones", color=VERDE)
        top = (filtrado.groupby("producto")["cantidad"].sum()
               .sort_values(ascending=False).head(5).rename("unidades").reset_index())
        st.markdown("**Productos más vendidos**")
        st.dataframe(top, hide_index=True, width="stretch")

    with tab2:
        st.subheader("¿Cómo se movió el tipo de cambio?")
        semanal = filtrado.groupby("semana")["tipo_cambio"].first()
        variacion = (semanal.iloc[-1] / semanal.iloc[0] - 1) * 100
        st.write(f"De **{semanal.iloc[0]:.2f}** a **{semanal.iloc[-1]:.2f}** colones por dólar "
                 f"({variacion:+.1f}%).")
        st.line_chart(semanal, y_label="Colones por dólar", color=MORADO)

    with tab3:
        st.subheader("¿Cuántos colones se dejaron de recibir por ese cambio?")
        st.caption("Comparado con el tipo de cambio de enero 2025. Verde: a favor. Rojo: en contra.")
        mensual = filtrado.groupby("mes")["diferencia_cambiaria_crc"].sum() / 1000
        barras = pd.DataFrame({"A favor": mensual.clip(lower=0), "En contra": mensual.clip(upper=0)})
        st.bar_chart(barras, y_label="Miles de colones", color=[VERDE, ROJO])
        anual = (filtrado.groupby(filtrado["fecha"].dt.year)
                 [["ingreso_usd", "ingreso_crc", "diferencia_cambiaria_crc"]].sum().round(0))
        anual.index.name = "año"
        st.dataframe(anual, width="stretch")

    with tab4:
        st.subheader("Resumen de la limpieza")
        st.write(msg_api)
        calidad = pd.DataFrame({
            "Chequeo": ["Ventas descartadas por datos faltantes",
                        "Semanas repetidas eliminadas de la API",
                        "Ventas sin tipo de cambio"],
            "Cantidad": [log["descartadas"], log["repetidas"], log["sin_cambio"]],
        })
        st.dataframe(calidad, hide_index=True, width="stretch")
        with st.expander("Ver datos finales"):
            st.dataframe(filtrado, width="stretch")