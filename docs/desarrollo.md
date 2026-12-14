# Guía de desarrollo

Para quien vaya a modificar el motor o a integrarse con él. Para usarlo sin modificarlo basta el README.

## 1. Preparar el entorno

Requisitos: Python 3.12 y [uv](https://docs.astral.sh/uv/). Docker solo hace falta para el PDF en Windows, para
el modo datawarehouse y para probar contra MariaDB.

```bash
git clone https://github.com/dannygetcode/Capa_Analitica_Ciumb.git
cd Capa_Analitica_Ciumb
uv sync                                    # crea .venv con las dependencias exactas de uv.lock
uv run python -m pytest                    # unas 800 pruebas, alrededor de un minuto
uv run python herramientas/demo_directo.py # siete informes con datos sintéticos, sin base de datos
```

No se necesita `.env` para las pruebas ni para la demostración. En Windows, si `uv run pytest` falla con
«uv trampoline», se usa `uv run python -m pytest`, como arriba.

Opcional: `uv run pre-commit install` aplica ruff y las revisiones básicas en cada commit.

## 2. Mapa del código

Todo está en `src/ciumb_analitica/`, y `tests/` repite la misma estructura.

| Paquete | Qué hace |
|---|---|
| `api/` | Rutas FastAPI y `flujo.py`, que coordina una solicitud de principio a fin |
| `spec/` | Modelo de la especificación `ciumb.spec/1.0` y validador de 7 pasos |
| `semantica/` | Capa semántica: métricas, dimensiones, compatibilidades y plantillas base |
| `compilador/` | Traduce una spec a SQL parametrizado, con huella determinista |
| `motor/` | Estadística descriptiva, series e inferencia; arma las secciones del contrato |
| `ml/` | Pronóstico, atípicos y segmentación |
| `graficos/` | Seis tipos de gráfico y el recomendador |
| `contrato/` | Contrato `ciumb.informe/2.0.0`, empaquetador y filtro de datos personales |
| `validador_cifras/` | Comprueba que cada número del texto de la IA exista en el contrato |
| `exportacion/` | HTML, PDF, DOCX, XLSX y CSV |
| `trazabilidad/` | Registro de solicitudes y resultados en `rpt_` |
| `directo/` | Modo directo sobre MariaDB: tablas virtuales, métricas y roles |
| `fuentes/`, `etl/`, `dw/` | Modo datawarehouse: extracción, carga y modelo `ana_` en PostgreSQL |

| Para | Archivo |
|---|---|
| Agregar una métrica o dimensión al modo directo | `directo/semilla.py` |
| Leer una columna real nueva o cambiar una regla de negocio | `directo/vistas.py` |
| Cambiar quién puede pedir informes | `directo/roles.py` |
| Cambiar el orden del flujo | `api/flujo.py` |
| Conectar la capa de IA | El puerto `api.flujo.Redactor` |

## 3. Reglas del motor

El código las cita como «invariante N». Un cambio que rompa alguna no se acepta.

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

## 4. Qué se acuerda antes de cambiar

| Si el cambio toca | Se acuerda con | Documento |
|---|---|---|
| `spec/`, `contrato/`, `validador_cifras/` o `schemas/` | Capa de IA | `docs/interfaz_capa_ia.md` |
| La API, los roles o lo que lee el modo directo | Integración con el sistema CIUMB | `docs/integracion_modo_directo.md` |
| El DDL de `ana_` o `rpt_` | Capa de IA e integración | `sql/ana_rpt_postgresql.sql` |

Toda decisión que se aparte del diseño se registra en `docs/decisiones.md` con contexto, decisión y consecuencia.

## 5. Flujo de trabajo

1. Crear una rama desde `main`.
2. Escribir o ajustar las pruebas junto con el cambio, en la carpeta de `tests/` que corresponda.
3. Antes del pull request: `uv run python -m pytest` y `uv run ruff check .` sin errores.
4. Si se agregó una dependencia, debe estar en la Tabla 19 del diseño (`docs/diseno/4.4.1_…`) o justificarse en
   `docs/decisiones.md`, y `uv.lock` va en el mismo commit.
5. Nunca se suben `.env`, informes generados ni datos reales; `.gitignore` ya los excluye.

## 6. Detalles que conviene conocer

- El PDF necesita bibliotecas de Linux (WeasyPrint). En Windows esa prueba se omite y la API responde 503 para PDF.
- Una razón nunca se promedia: se calcula con `<metrica>__num` y `<metrica>__den`.
- `revisar_datos` va antes de cualquier cálculo: es quien suprime los grupos pequeños.
- Toda cifra que el texto pueda necesitar debe ir como indicador en el contrato.
- El chi-cuadrado va sin corrección de Yates, la t es la de Welch y la desviación es muestral.
- SQLite no detecta diferencias propias de MariaDB, como la precisión de FLOAT o el redondeo de los promedios de
  enteros. Antes de aceptar una métrica nueva del modo directo, se corre `tests/directo` contra MariaDB con
  `MARIADB_URL_PRUEBA` (comando en el README).

## 7. Modo datawarehouse (PostgreSQL propio del motor)

No hace falta para conectarse a la base MariaDB del CIUMB; para eso está `docs/integracion_modo_directo.md`.

1. `uv sync`
2. `cp .env.example .env` y completar las contraseñas y `SAL_SEUDONIMIZACION` (16 caracteres o más).
3. `docker compose up -d --wait db`. Aplica el DDL solo al crear el volumen.
4. `uv run python -m datos_sinteticos.generar`
5. `uv run --env-file .env python -m ciumb_analitica.etl --historico 2025-01`
6. Una sola vez: sembrar la capa semántica en `rpt_` (`semantica.almacen.sembrar`) y dar LOGIN a `ciumb_lector`
   (comentario al final de `sql/ana_rpt_postgresql.sql`).
7. `uv run --env-file .env uvicorn ciumb_analitica.api.app:app`

## 8. Documentación

| Documento | Para qué |
|---|---|
| `README.md` | Qué es el motor, cómo probarlo y cómo llamar la API |
| `docs/interfaz_capa_ia.md` | Especificación y contrato entre la capa de IA y la capa analítica |
| `docs/integracion_modo_directo.md` | Conexión con la base y el sistema del CIUMB |
| `docs/decisiones.md` | Decisiones tomadas fuera del diseño |
| `docs/backlog.md` | Estado por sprint y pendientes |
| `docs/diseno/00_indice.md` | Extracto técnico del diseño y qué leer según la tarea |

Pendientes actuales: ver `docs/backlog.md`.
