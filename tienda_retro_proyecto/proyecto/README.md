# Tienda retro y el tipo de cambio

Proyecto 2 de BIS08 Estructuras de Datos, Universidad Latina de Costa Rica.

**Pregunta:** ¿cuánto le afecta el tipo de cambio a una tienda que pone precios en dólares pero hace sus cuentas en colones?

## Fuentes
| Fuente | Qué aporta | ¿Real? |
|---|---|---|
| `tienda_retro.db` (SQLite) | Productos y ventas, 2025-01 a 2026-11 | **No: datos simulados** con `crear_base.py` |
| [API de Frankfurter](https://frankfurter.dev) | Tipo de cambio semanal USD a CRC | Sí |

## Cómo correrlo
Requiere Python 3.10 o más nuevo.

    pip install -r requirements.txt
    python pipeline.py

La base ya viene incluida. Para generarla de nuevo: `python crear_base.py`.

Si la API no responde, se usa la copia en `data/tipo_cambio_cache.csv`.

## Qué genera (carpeta `salida/`)
- `ventas_en_colones.csv` y `resultado.db`: datos limpios y combinados
- Tres gráficos en PNG

El informe está en [INFORME.md](INFORME.md).

## Declaración de uso de IA
- **Herramienta:** Claude (Anthropic).
- **Qué hizo la IA:** propuso la pregunta y la API; escribió `crear_base.py`, `pipeline.py`, este README y el informe.
- **Qué decidió el equipo:** usar el tema de la tienda retro.
- **Cómo lo comprobamos:** _(completar solo con lo que de verdad hayan hecho)_
