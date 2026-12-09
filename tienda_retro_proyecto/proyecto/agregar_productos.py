"""Agrega productos nuevos a tienda_retro.db SIN borrar lo que ya existe.

A diferencia de crear_base.py (que borra y recrea todo), este script solo añade.
Es seguro correrlo varias veces: si un producto ya existe por nombre, lo salta.
Con VENTAS_POR_PRODUCTO > 0 también agrega ventas SIMULADAS para los productos
nuevos; sin ventas un producto no aparece en la app.

Se corre así:  python agregar_productos.py
"""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).parent / "tienda_retro.db"

# (nombre, categoria, precio_usd)  <- sin id: SQLite le asigna el siguiente libre
NUEVOS = [
    ("Game Boy Advance", "CONSOLAS", 100.0),
    ("Pokemon rojo fuego", "Juegos", 125.0),
]

VENTAS_POR_PRODUCTO = 60                 # 0 = solo agregar el producto, sin ventas
INICIO, FIN = date(2025, 1, 1), date(2026, 11, 30)   # mismo rango que la API

if not DB.exists():
    raise SystemExit("No existe tienda_retro.db. Corre primero: python crear_base.py")

con = sqlite3.connect(DB)
cur = con.cursor()

for nombre, categoria, precio in NUEVOS:
    ya_existe = cur.execute("SELECT id_producto FROM productos WHERE nombre = ?",
                            (nombre,)).fetchone()
    if ya_existe:
        print(f"Ya existe: {nombre} (id {ya_existe[0]}), se salta")
        continue

    cur.execute("INSERT INTO productos (nombre, categoria, precio_usd) VALUES (?, ?, ?)",
                (nombre, categoria, precio))
    id_producto = cur.lastrowid
    print(f"Agregado: {nombre} con id {id_producto}")

    if VENTAS_POR_PRODUCTO > 0:
        siguiente = (cur.execute("SELECT MAX(id_venta) FROM ventas").fetchone()[0] or 0) + 1
        dias = (FIN - INICIO).days
        ventas = []
        for i in range(VENTAS_POR_PRODUCTO):
            fecha = INICIO + timedelta(days=random.randint(0, dias))
            cantidad = random.choices([1, 2, 3], weights=[75, 18, 7])[0]
            ventas.append((siguiente + i, fecha.isoformat(), id_producto, cantidad))
        cur.executemany("INSERT INTO ventas VALUES (?, ?, ?, ?)", ventas)
        print(f"   + {len(ventas)} ventas simuladas")

con.commit()
con.close()
