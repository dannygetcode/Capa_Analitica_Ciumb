# Guía de desarrollo

## Reglas del motor

El código las cita como «invariante N».

1. Toda cifra sale de SQL, pandas, SciPy, statsmodels o scikit-learn. La IA no produce ninguna.
2. La IA no escribe SQL. Los identificadores salen de la capa semántica y los valores van parametrizados.
3. Se lee con un usuario de solo lectura, con límite de filas y de tiempo.
4. A la capa de IA solo viajan agregados. Los grupos de menos de 5 personas se suprimen.
5. No se extraen nombres, documentos ni correos; los ids de personas se guardan como SHA-256 con sal.
6. La misma especificación produce el mismo SQL y la misma huella.
7. Las muestras pequeñas llevan advertencia o no se publican.
8. El contrato de datos tiene versión: cambiarlo exige subirla.
9. Solo librerías de código abierto.
10. Sin IA, el informe sale igual con texto de plantilla.

Antes de cambiar `spec/`, `contrato/`, `validador_cifras/`, `schemas/` o el DDL de `ana_` y `rpt_`, hay que
acordarlo con las demás partes.

## Levantar el modo datawarehouse (PostgreSQL propio del motor)

No hace falta para conectarse a la base MariaDB del CIUMB: para eso, ver `docs/integracion_modo_directo.md`.

1. `uv sync`
2. `cp .env.example .env` y completar las contraseñas y `SAL_SEUDONIMIZACION` (16 caracteres o más).
3. `docker compose up -d --wait db`. Aplica el DDL solo al crear el volumen.
4. `uv run python -m datos_sinteticos.generar`
5. `uv run --env-file .env python -m ciumb_analitica.etl --historico 2025-01`
6. Una sola vez: sembrar la capa semántica en `rpt_` (`semantica.almacen.sembrar`) y dar LOGIN a `ciumb_lector`
   (comentario al final de `sql/ana_rpt_postgresql.sql`).
7. `uv run --env-file .env uvicorn ciumb_analitica.api.app:app`

## Detalles que conviene conocer

- En Windows, `uv run pytest` puede fallar con «uv trampoline»: usar `uv run python -m pytest`.
- El PDF necesita bibliotecas de Linux (WeasyPrint). En Windows esa prueba se omite.
- Una razón nunca se promedia: se calcula con `<metrica>__num` y `<metrica>__den`.
- `revisar_datos` va antes de cualquier cálculo: es quien suprime los grupos pequeños.
- Toda cifra que el texto pueda necesitar debe ir como indicador en el contrato.
- El chi-cuadrado va sin corrección de Yates, la t es la de Welch y la desviación es muestral.

## Pendiente

- Cliente HTTP de la capa de IA (puerto `api.flujo.Redactor`).
- Rol de base de datos con escritura solo en `rpt_`.
- Las otras 10 plantillas base.
- Colores definitivos según el manual de marca.
- Probar el modo directo con los datos reales del CIUMB.

## Al cambiar el modo directo

SQLite no detecta diferencias propias de MariaDB, como la precisión de FLOAT o el redondeo de los promedios de
enteros. Antes de aceptar una métrica nueva, correr `tests/directo` con `MARIADB_URL_PRUEBA` (ver el README).
