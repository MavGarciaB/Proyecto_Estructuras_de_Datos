# Informe: tienda retro y el tipo de cambio

Datos: 1 126 ventas válidas de 1 200 (se descartaron 74 sin cantidad o sin precio), de enero 2025 a noviembre 2026. Las ventas son simuladas; el tipo de cambio es real.

## 1. ¿Qué categoría genera más ingresos?
![Ingresos por categoría](salida/1_ingresos_por_categoria.png)

Consolas: ₡19,3 millones (56 %). Juegos: ₡12,1 millones (35 %). Accesorios: ₡3,0 millones (9 %). Los juegos son lo que más unidades vende, pero las consolas dejan más dinero por su precio.

## 2. ¿Cómo se movió el tipo de cambio?
![Tipo de cambio](salida/2_tipo_de_cambio.png)

Pasó de ₡510,59 a ₡443,03 por dólar (-13,2 %). Estuvo bastante estable en 2025 y la caída fuerte empezó a inicios de 2026.

## 3. ¿Cuántos colones se dejaron de recibir?
![Diferencia cambiaria](salida/3_diferencia_cambiaria.png)

Frente al tipo de cambio de inicios de 2025, la tienda recibió ₡1 942 478 menos (-5,3 %). La mayor parte corresponde a 2026 (₡1 728 249).

Comparando enero a noviembre de cada año:

| | 2025 | 2026 | Cambio |
|---|---|---|---|
| Ventas en dólares | $33 495 | $35 110 | +4,8 % |
| Ventas en colones | ₡16 928 995 | ₡16 198 566 | -4,3 % |

## Conclusión
En 2026 la tienda vendió más en dólares que en 2025 y aun así recibió menos colones. Mirar solo los dólares escondería esa pérdida.

## Limitaciones
- Las ventas son simuladas: lo que se vende más no describe una tienda real.
- Se asume que los precios en dólares no cambian y que cada venta se convierte al tipo de su semana.
- El cálculo no incluye costos. Si la tienda compra en dólares, la caída también abarata sus compras.
