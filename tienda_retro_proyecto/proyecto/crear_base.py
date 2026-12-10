"""Crea tienda_retro.db con datos SIMULADOS (no son ventas reales).
Se corre una sola vez; la semilla fija hace que siempre salga la misma base."""
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)

# (id, nombre, categoria, precio_usd)
# Hay errores puestos a propósito para limpiarlos después: mayúsculas
# distintas, espacios de más y un precio vacío (None).
# OJO: si agregas o quitas productos aquí, la lista `pesos` de más abajo
# debe tener EXACTAMENTE la misma cantidad de números que productos.
PRODUCTOS = [
    (1, "NES clásica", "Consolas", 120.0),
    (2, "Super Nintendo", "consolas ", 150.0),
    (3, "Sega Genesis", "Consolas", 95.0),
    (4, "PlayStation 1", "CONSOLAS", 80.0),
    (5, "Super Mario World", "Juegos", 35.0),
    (6, "Sonic 2", "juegos", 20.0),
        (7, "Zelda: A Link to the Past", "Juegos", 45.0),
    (8, "Crash Bandicoot", "Juegos ", 25.0),
    (9, "Control NES", "Accesorios", 18.0),
    (10, "Control SNES", "accesorios", 22.0),
    (11, "Memory Card PS1", "Accesorios", 12.0),
    (12, "Cable AV", "Accesorios", None),
]

con = sqlite3.connect("tienda_retro.db")
cur = con.cursor()
cur.executescript("""
DROP TABLE IF EXISTS ventas;
DROP TABLE IF EXISTS productos;
CREATE TABLE productos (
    id_producto INTEGER PRIMARY KEY,
    nombre      TEXT NOT NULL,
    categoria   TEXT NOT NULL,
    precio_usd  REAL
);
CREATE TABLE ventas (
    id_venta    INTEGER PRIMARY KEY,
    fecha       TEXT NOT NULL,
    id_producto INTEGER NOT NULL REFERENCES productos(id_producto),
    cantidad    INTEGER
);
""")
cur.executemany("INSERT INTO productos VALUES (?, ?, ?, ?)", PRODUCTOS)

inicio, fin = date(2025, 1, 1), date(2026, 11, 30)
dias = (fin - inicio).days
pesos = [3, 4, 2, 4, 9, 7, 8, 6, 5, 5, 4, 2]  # unos productos salen más que otros

ventas = []
for i in range(1, 1201):
    fecha = inicio + timedelta(days=random.randint(0, dias))
    producto = random.choices(PRODUCTOS, weights=pesos)[0][0]
    cantidad = random.choices([1, 2, 3, None], weights=[75, 18, 5, 2])[0]
    ventas.append((i, fecha.isoformat(), producto, cantidad))

cur.executemany("INSERT INTO ventas VALUES (?, ?, ?, ?)", ventas)
con.commit()
con.close()
print(f"Base creada: {len(PRODUCTOS)} productos y {len(ventas)} ventas")