"""Tablas virtuales del modo directo: el modelo en estrella que ve el compilador (D-33).

Ninguna de estas tablas existe en la base del CIUMB. Cada una es el nombre de una CTE (`WITH dir_practica AS ...`)
que `directo.vistas` calcula en el momento desde las tablas reales. Cumplen el mismo papel que `dw.esquema` en el
modo datawarehouse: son la lista blanca de identificadores del compilador (invariante 2).

El prefijo `dir_` las distingue de las de `ana_`: un mismo nombre nunca significa dos cosas.

`Table.info` usa las claves de `dw.esquema`. Un hecho sin `col_tiempo` es una foto del estado actual: el periodo de
la solicitud no lo filtra y no se puede cruzar con el tiempo, porque la fuente no guarda historia de estados.
"""

from __future__ import annotations

from sqlalchemy import Column, Date, Float, ForeignKey, Integer, MetaData, String, Table

from ciumb_analitica.dw.esquema import TRANSACCION

ESTADO_ACTUAL = "estado_actual"

metadatos_directo = MetaData()


def _fk(nombre: str, destino: str, tipo=Integer) -> Column:
    return Column(nombre, tipo, ForeignKey(destino))


def _hecho(nombre: str, clave: str, *columnas: Column, col_tiempo: str | None = None) -> Table:
    info = {"tipo": TRANSACCION if col_tiempo else ESTADO_ACTUAL, "col_tiempo": col_tiempo, "grano": (clave,)}
    return Table(nombre, metadatos_directo, Column(clave, Integer, primary_key=True), *columnas, info=info)


# --- Dimensiones -------------------------------------------------------------------------------------------------

dir_tiempo = Table(
    "dir_tiempo",
    metadatos_directo,
    Column("sk_fecha", Integer, primary_key=True),  # AAAAMMDD
    Column("fecha", Date),
    Column("anio", Integer),
    Column("mes", Integer),
    Column("trimestre", Integer),
    Column("semestre", Integer),
    Column("periodo_academico", String(6)),
)

dir_programa = Table(
    "dir_programa",
    metadatos_directo,
    Column("id_programa", Integer, primary_key=True),
    Column("programa", String(200)),
    Column("nivel", String(30)),
)

dir_empresa = Table(
    "dir_empresa",
    metadatos_directo,
    Column("sk_empresa", Integer, primary_key=True),
    Column("sector", String(150)),
    Column("ciudad", String(100)),
    Column("tipo", String(20)),
    Column("tamano", String(20)),
)

dir_grupo = Table(
    "dir_grupo",
    metadatos_directo,
    Column("id_grupo", Integer, primary_key=True),
    Column("grupo", String(200)),
)

# Catálogos de una sola columna: permiten que hechos distintos compartan la misma dimensión.
dir_estado = Table("dir_estado", metadatos_directo, Column("estado", String(20), primary_key=True))
dir_modalidad = Table("dir_modalidad", metadatos_directo, Column("modalidad", String(20), primary_key=True))
dir_cohorte = Table("dir_cohorte", metadatos_directo, Column("cohorte", String(50), primary_key=True))

# --- Hechos con fecha propia: el periodo de la solicitud los filtra ------------------------------------------------

dir_macroproyecto = _hecho(
    "dir_macroproyecto",
    "id_macroproyecto",
    _fk("sk_fecha", "dir_tiempo.sk_fecha"),  # fecha de inicio
    Column("tipo", String(60)),
    Column("fuente_financiacion", String(20)),
    Column("tipo_financiacion", String(20)),
    Column("valor", Float),
    Column("con_proyectos", Integer),
    Column("con_empresas", Integer),
    col_tiempo="sk_fecha",
)


def _columnas_proyecto() -> tuple[Column, ...]:
    return (
        _fk("sk_fecha", "dir_tiempo.sk_fecha"),  # inicio del semestre académico
        _fk("estado", "dir_estado.estado", String),
        _fk("id_programa", "dir_programa.id_programa"),
        _fk("modalidad", "dir_modalidad.modalidad", String),
        _fk("cohorte", "dir_cohorte.cohorte", String),
        _fk("id_macroproyecto", "dir_macroproyecto.id_macroproyecto"),
        Column("id_estudiante", Integer),  # solo para contar personas distintas (grupos < 5); nunca se exporta
        Column("activo", Integer),
        Column("finalizado", Integer),
        Column("en_prorroga", Integer),
    )


dir_practica = _hecho(
    "dir_practica",
    "id_practica",
    *_columnas_proyecto(),
    _fk("sk_empresa", "dir_empresa.sk_empresa"),
    col_tiempo="sk_fecha",
)

dir_trabajo_grado = _hecho(
    "dir_trabajo_grado",
    "id_trabajo_grado",
    *_columnas_proyecto(),
    Column("con_macroproyecto", Integer),
    col_tiempo="sk_fecha",
)

dir_consultoria = _hecho(
    "dir_consultoria",
    "id_consultoria",
    _fk("sk_fecha", "dir_tiempo.sk_fecha"),  # fecha de inicio
    _fk("estado", "dir_estado.estado", String),
    _fk("sk_empresa", "dir_empresa.sk_empresa"),
    _fk("id_grupo", "dir_grupo.id_grupo"),
    Column("duracion_dias", Integer),
    Column("n_participantes", Integer),
    Column("calidad_pendiente", Integer),
    col_tiempo="sk_fecha",
)

# --- Hechos de estado actual: foto de hoy -----------------------------------------------------------------------

dir_convenio = _hecho(
    "dir_convenio",
    "id_convenio",
    _fk("estado", "dir_estado.estado", String),
    _fk("sk_empresa", "dir_empresa.sk_empresa"),
    Column("tipo", String(50)),
    Column("sede", String(20)),
    Column("vigente", Integer),
    Column("vencido", Integer),
    Column("por_vencer", Integer),
    Column("renovacion_automatica", Integer),
    Column("dias_para_vencer", Integer),
)

dir_convenio_programa = _hecho(
    "dir_convenio_programa",
    "id_vinculo",
    _fk("id_convenio", "dir_convenio.id_convenio"),
    _fk("estado", "dir_estado.estado", String),
    _fk("id_programa", "dir_programa.id_programa"),
)

dir_empresa_activa = _hecho(
    "dir_empresa_activa",
    "id_empresa",
    _fk("sk_empresa", "dir_empresa.sk_empresa"),
)

# --- Convenios por fecha de firma -----------------------------------------------------------------------------------

dir_convenio_firma = _hecho(
    "dir_convenio_firma",
    "id_firma",
    _fk("sk_fecha", "dir_tiempo.sk_fecha"),
    _fk("id_convenio", "dir_convenio.id_convenio"),
    _fk("sk_empresa", "dir_empresa.sk_empresa"),
    col_tiempo="sk_fecha",
)
