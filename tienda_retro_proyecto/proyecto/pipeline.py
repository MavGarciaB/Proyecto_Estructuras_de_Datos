"""Tienda retro: ¿cuánto le afecta el tipo de cambio a una tienda que
pone precios en dólares pero hace sus cuentas en colones?"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # guarda los gráficos sin abrir ventanas
import matplotlib.pyplot as plt
import pandas as pd
import requests

BASE = Path(__file__).parent
DB = BASE / "tienda_retro.db"
CACHE = BASE / "data" / "tipo_cambio_cache.csv"
SALIDA = BASE / "salida"

API_URL = "https://api.frankfurter.dev/v2/rates"
PARAMETROS = {"base": "USD", "quotes": "CRC", "from": "2025-01-01",
              "to": "2026-11-30", "group": "week"}


# ───────── PIEZA 1: EXTRACT desde SQL ─────────
def extraer_sql():
    if not DB.exists():
        raise SystemExit("No existe tienda_retro.db. Corre primero: python crear_base.py")
    con = sqlite3.connect(DB)

    # JOIN: a cada venta le pegamos los datos de su producto
    ventas = pd.read_sql_query("""
        SELECT v.id_venta, v.fecha, v.cantidad,
               p.nombre AS producto, p.categoria, p.precio_usd
        FROM ventas v
        JOIN productos p ON p.id_producto = v.id_producto
    """, con)

    # GROUP BY: resumen de unidades por producto
    resumen = pd.read_sql_query("""
        SELECT p.nombre AS producto, SUM(v.cantidad) AS unidades
        FROM ventas v
        JOIN productos p ON p.id_producto = v.id_producto
        GROUP BY p.nombre
        ORDER BY unidades DESC
    """, con)
    con.close()
    return ventas, resumen


# ───────── PIEZA 2: EXTRACT desde la API ─────────
def extraer_api():
    try:
        respuesta = requests.get(API_URL, params=PARAMETROS, timeout=15)
        respuesta.raise_for_status()                  # error si no responde 200
        datos = pd.DataFrame(respuesta.json())        # JSON -> DataFrame
        if datos.empty or not {"date", "rate"} <= set(datos.columns):
            raise ValueError("la API cambió su formato o vino vacía")
        CACHE.parent.mkdir(exist_ok=True)
        datos[["date", "rate"]].to_csv(CACHE, index=False)  # copia de respaldo
        print("API: datos descargados")
        return datos[["date", "rate"]]
    except (requests.RequestException, ValueError) as error:
        if CACHE.exists():
            print(f"API no disponible ({error}). Uso la copia guardada.")
            return pd.read_csv(CACHE)
        raise SystemExit(f"API no disponible y no hay copia guardada: {error}")


# ───────── PIEZA 3: TRANSFORM ─────────
def transformar(ventas, cambio):
    ventas = ventas.copy()
    cambio = cambio.copy()

    # Limpieza de la base SQL
    ventas["fecha"] = pd.to_datetime(ventas["fecha"])
    ventas["categoria"] = ventas["categoria"].str.strip().str.capitalize()
    antes = len(ventas)
    ventas = ventas.dropna(subset=["cantidad", "precio_usd"])
    print(f"Ventas descartadas por datos faltantes: {antes - len(ventas)} de {antes}")

    # Limpieza de la API: fechas, valores vacíos y semanas repetidas
    cambio["date"] = pd.to_datetime(cambio["date"])
    cambio["rate"] = pd.to_numeric(cambio["rate"], errors="coerce")
    repetidas = cambio.duplicated(subset="date").sum()
    cambio = (cambio.dropna().drop_duplicates(subset="date")
              .rename(columns={"date": "semana", "rate": "tipo_cambio"})
              .sort_values("semana"))
    print(f"Semanas repetidas eliminadas de la API: {repetidas}")

    # Unión por fecha: cada venta toma el tipo de cambio de su semana
    df = pd.merge_asof(ventas.sort_values("fecha"), cambio,
                       left_on="fecha", right_on="semana",
                       direction="backward", tolerance=pd.Timedelta(days=6))

    sin_cambio = df["tipo_cambio"].isna().sum()
    df = df.dropna(subset=["tipo_cambio"])
    print(f"Ventas sin tipo de cambio: {sin_cambio}")

    # Verificación: ninguna venta puede quedar repetida
    assert df["id_venta"].is_unique, "Hay ventas duplicadas después de unir"

    # Columnas nuevas (solo existen si se combinan las DOS fuentes)
    tipo_inicial = cambio["tipo_cambio"].iloc[0]
    df["ingreso_usd"] = df["cantidad"] * df["precio_usd"]
    df["ingreso_crc"] = df["ingreso_usd"] * df["tipo_cambio"]
    df["ingreso_crc_tipo_inicial"] = df["ingreso_usd"] * tipo_inicial
    df["diferencia_cambiaria_crc"] = df["ingreso_crc"] - df["ingreso_crc_tipo_inicial"]
    df["mes"] = df["fecha"].dt.strftime("%Y-%m")
    return df


# ───────── PIEZA 4: LOAD ─────────
def cargar(df):
    SALIDA.mkdir(exist_ok=True)
    df.to_csv(SALIDA / "ventas_en_colones.csv", index=False, encoding="utf-8-sig")
    con = sqlite3.connect(SALIDA / "resultado.db")
    # "replace" evita que correr dos veces duplique las filas
    df.to_sql("ventas_en_colones", con, if_exists="replace", index=False)
    con.close()
    print(f"Guardadas {len(df)} ventas en la carpeta salida/")


# ───────── PIEZA 5: ANALYZE & REPORT ─────────
def guardar_grafico(titulo, eje_x, eje_y, archivo):
    plt.title(titulo)
    plt.xlabel(eje_x)
    plt.ylabel(eje_y)
    plt.tight_layout()
    plt.savefig(SALIDA / archivo, dpi=150)
    plt.close()


def analizar(df):
    # Pregunta 1: ¿qué categoría genera más ingresos en colones?
    por_categoria = df.groupby("categoria")["ingreso_crc"].sum().sort_values(ascending=False)
    print("\n1) Ingresos por categoría (colones)\n", por_categoria.round(0).to_string())
    plt.figure(figsize=(8, 5))
    plt.bar(por_categoria.index, por_categoria / 1_000_000)
    guardar_grafico("Ingresos por categoría", "Categoría", "Millones de colones",
                    "1_ingresos_por_categoria.png")

    # Pregunta 2: ¿cómo se movió el tipo de cambio?
    semanal = df.groupby("semana")["tipo_cambio"].first()
    variacion = (semanal.iloc[-1] / semanal.iloc[0] - 1) * 100
    print(f"\n2) Tipo de cambio: de {semanal.iloc[0]:.2f} a {semanal.iloc[-1]:.2f} ({variacion:.1f}%)")
    plt.figure(figsize=(10, 5))
    plt.plot(semanal.index, semanal.values)
    guardar_grafico("Tipo de cambio USD a CRC (semanal)", "Fecha", "Colones por dólar",
                    "2_tipo_de_cambio.png")

    # Pregunta 3: ¿cuántos colones se dejaron de recibir por ese cambio?
    mensual = df.groupby("mes")["diferencia_cambiaria_crc"].sum()
    total = df["diferencia_cambiaria_crc"].sum()
    porcentaje = total / df["ingreso_crc_tipo_inicial"].sum() * 100
    anual = df.groupby(df["fecha"].dt.year)[["ingreso_usd", "ingreso_crc", "diferencia_cambiaria_crc"]].sum()
    print(f"\n3) Diferencia cambiaria total: {total:,.0f} colones ({porcentaje:.1f}%)")
    print(anual.round(0).to_string())
    plt.figure(figsize=(11, 5))
    plt.bar(mensual.index, mensual / 1000)
    plt.xticks(rotation=90)
    guardar_grafico("Diferencia por tipo de cambio frente a enero 2025", "Mes",
                    "Miles de colones", "3_diferencia_cambiaria.png")


def main():
    ventas, resumen = extraer_sql()
    print("Productos más vendidos:\n", resumen.head().to_string(index=False))
    cambio = extraer_api()
    df = transformar(ventas, cambio)
    cargar(df)
    analizar(df)


if __name__ == "__main__":
    main()
