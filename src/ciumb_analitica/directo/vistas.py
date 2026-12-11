"""Vistas del modo directo sobre la base real del CIUMB (esquema v3.9, MariaDB 10.11; D-33).

Es el ÚNICO lugar del modo directo que conoce los nombres de tablas y columnas reales. Dos partes:

1. `metadatos_real`: las tablas reales con SOLO las columnas que el motor puede leer. Lo que no está aquí no se
   puede seleccionar. No figuran nombres de personas, correos, documentos, teléfonos, direcciones, NIT, títulos
   ni textos libres.
2. `ctes(...)`: una CTE por cada tabla virtual de `directo.esquema`, con las mismas reglas de negocio que
   `src/Repository/Analytics` del backend (borrado lógico, estados en vigor, ventana de 30 días).

Los valores de catálogo son los de `src/Enum` del backend y viajan siempre como parámetros.
Pruebas: `tests/directo/test_vistas.py`.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import date, timedelta

from sqlalchemy import (
    CTE,
    DOUBLE,
    Column,
    ColumnElement,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    Select,
    SmallInteger,
    String,
    Table,
    and_,
    case,
    cast,
    exists,
    extract,
    func,
    or_,
    select,
    union,
)
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.functions import FunctionElement

from ciumb_analitica.directo.esquema import metadatos_directo

# --- Valores de los enums del backend (src/Enum) --------------------------------------------------------------------

PRACTICA = "Práctica empresarial"
TRABAJO_GRADO = "Trabajo de grado"
PROYECTO_FINALIZADO = "Finalizado"
PROYECTO_EN_PRORROGA = "En prórroga"
PROYECTO_ACTIVOS = ("Activo", PROYECTO_EN_PRORROGA)  # la prórroga cuenta también como activa
CONVENIO_EN_VIGOR = ("Vigente", "Por vencer")  # AgreementRepository::IN_FORCE
CONVENIO_VENCIDO = "Vencido"
CONSULTORIA_FINALIZADA = "Finalizada"
ACTOR_ESTUDIANTE = "Estudiante"

DIAS_ALERTA_VENCIMIENTO = 30
"""Parámetro `app.agreement.expiration_alert_days` del backend."""

# --- 1. Tablas reales: lista blanca de columnas ---------------------------------------------------------------------

metadatos_real = MetaData()


def _id() -> Column:
    return Column("id", Integer, primary_key=True)


def _borrado() -> Column:
    return Column("deleted_at", DateTime)


usuario = Table("user", metadatos_real, _id(), Column("actor", String(50)), _borrado())
sector = Table("sector", metadatos_real, _id(), Column("name", String(150)))
empresa = Table(
    "company", metadatos_real, _id(), Column("city", String(100)), Column("id_sector", Integer),
    Column("size", String(20)), Column("type", String(20)), _borrado(),
)  # fmt: skip
macroproyecto = Table(
    "macroproject", metadatos_real, _id(), Column("project_type", String(60)), Column("start_date", Date),
    Column("funding_type", String(20)), Column("funding_source", String(20)),
    Column("project_value", Numeric(18, 2)), _borrado(),
)  # fmt: skip
macroproyecto_empresa = Table(
    "macroproject_company", metadatos_real, _id(), Column("id_macroproject", Integer), Column("id_company", Integer),
)  # fmt: skip
proyecto = Table(
    "project", metadatos_real, _id(), Column("id_macroproject", Integer), Column("project_kind", String(30)),
    Column("id_academic_program", Integer), Column("course_year", SmallInteger), Column("cohort", String(50)),
    Column("modality", String(20)), Column("status", String(20)), _borrado(),
)  # fmt: skip
proyecto_usuario = Table(
    "project_user", metadatos_real, _id(), Column("id_project", Integer), Column("id_user", Integer),
)  # fmt: skip
practica_empresa = Table(
    "project_internship_company", metadatos_real, _id(), Column("id_project", Integer), Column("id_company", Integer),
    _borrado(),
)  # fmt: skip
programa = Table(
    "academic_program", metadatos_real, _id(), Column("name", String(200)), Column("level", String(30)), _borrado(),
)  # fmt: skip
convenio = Table(
    "agreement", metadatos_real, _id(), Column("id_company", Integer), Column("campus", String(20)),
    Column("signing_date", Date), Column("end_date", Date), Column("auto_renewal", SmallInteger),
    Column("agreement_type", String(50)), Column("status", String(20)), _borrado(),
)  # fmt: skip
convenio_programa = Table(
    "agreement_academic_program", metadatos_real, _id(), Column("id_agreement", Integer),
    Column("id_academic_program", Integer),
)  # fmt: skip
grupo = Table("research_group", metadatos_real, _id(), Column("name", String(200)), _borrado())
consultoria = Table(
    "consultancy", metadatos_real, _id(), Column("id_company", Integer), Column("id_research_group", Integer),
    Column("start_date", Date), Column("end_date", Date), Column("status", String(20)),
    Column("quality_validated", SmallInteger), _borrado(),
)  # fmt: skip
consultoria_usuario = Table(
    "consultancy_user", metadatos_real, _id(), Column("id_consultancy", Integer), Column("id_user", Integer),
)  # fmt: skip


# --- Expresiones portables entre MariaDB y SQLite ------------------------------------------------------------------


class dias_entre(FunctionElement):  # noqa: N801 - se usa como función SQL
    """Días entre dos fechas (fin - inicio). Es la única operación que cada motor escribe distinto."""

    type = Integer()
    inherit_cache = True


@compiles(dias_entre)
def _dias_entre(elemento, compilador, **kw):
    return f"DATEDIFF({compilador.process(elemento.clauses, **kw)})"


@compiles(dias_entre, "sqlite")
def _dias_entre_sqlite(elemento, compilador, **kw):
    fin, inicio = [compilador.process(c, **kw) for c in elemento.clauses]
    return f"CAST(julianday({fin}) - julianday({inicio}) AS INTEGER)"


def _medida(expresion) -> ColumnElement:
    """Entero que se va a promediar: MariaDB redondea a 4 decimales el promedio de un entero, no el de un DOUBLE."""
    return cast(expresion, DOUBLE())


def _si(condicion) -> ColumnElement:
    """Indicador 0/1: se puede sumar en cualquier motor."""
    return case((condicion, 1), else_=0)


def _activo(tabla: Table) -> ColumnElement:
    return tabla.c.deleted_at.is_(None)


def _clave_fecha(columna: Column) -> ColumnElement:
    """Fecha -> entero AAAAMMDD."""
    return extract("year", columna) * 10000 + extract("month", columna) * 100 + extract("day", columna)


def _clave_semestre() -> ColumnElement:
    """Inicio del semestre académico del proyecto, AAAAMMDD.

    El backend lee el semestre del sufijo de la cohorte (`2026-I`, `2026-II`). La cohorte es texto libre: sin ese
    sufijo, el proyecto se ubica al comienzo de su año académico.
    """
    return proyecto.c.course_year * 10000 + case((proyecto.c.cohort.like("%-II"), 701), else_=101)


# --- 2. Una CTE por tabla virtual -------------------------------------------------------------------------------------


def _tiempo(_hoy: date) -> Select:
    """Las fechas que aparecen en los datos, con sus atributos. No hace falta un calendario completo."""
    fechas = union(
        select(_clave_semestre().label("sk_fecha")).where(_activo(proyecto)),
        select(_clave_fecha(macroproyecto.c.start_date)).where(_activo(macroproyecto)),
        select(_clave_fecha(consultoria.c.start_date)).where(_activo(consultoria)),
        select(_clave_fecha(convenio.c.signing_date)).where(_activo(convenio)),
    ).subquery("fechas")
    sk = fechas.c.sk_fecha
    anio, mes = sk // 10000, (sk // 100) % 100
    semestre = case((mes <= 6, 1), else_=2)
    texto = cast(sk, String(8))
    iso = func.substr(texto, 1, 4) + "-" + func.substr(texto, 5, 2) + "-" + func.substr(texto, 7, 2)
    return select(
        sk,
        iso.label("fecha"),
        anio.label("anio"),
        mes.label("mes"),
        ((mes - 1) // 3 + 1).label("trimestre"),
        semestre.label("semestre"),
        (cast(anio, String(4)) + "-" + cast(semestre, String(1))).label("periodo_academico"),
    )


def _estado(_hoy: date):
    return union(select(proyecto.c.status.label("estado")), select(convenio.c.status), select(consultoria.c.status))


def _modalidad(_hoy: date) -> Select:
    return select(proyecto.c.modality.label("modalidad")).where(proyecto.c.modality.is_not(None)).distinct()


def _cohorte(_hoy: date) -> Select:
    return select(proyecto.c.cohort.label("cohorte")).distinct()


def _programa(_hoy: date) -> Select:
    p = programa.c
    return select(p.id.label("id_programa"), p.name.label("programa"), p.level.label("nivel")).where(_activo(programa))


def _empresa(_hoy: date) -> Select:
    """Incluye las inactivadas: sus convenios son historial y sí cuentan (docs/api/analitica.md del backend)."""
    e = empresa.c
    return select(
        e.id.label("sk_empresa"),
        sector.c.name.label("sector"),
        e.city.label("ciudad"),
        e.type.label("tipo"),
        e.size.label("tamano"),
    ).select_from(empresa.outerjoin(sector, sector.c.id == e.id_sector))


def _empresa_activa(_hoy: date) -> Select:
    return select(empresa.c.id.label("id_empresa"), empresa.c.id.label("sk_empresa")).where(_activo(empresa))


def _grupo(_hoy: date) -> Select:
    return select(grupo.c.id.label("id_grupo"), grupo.c.name.label("grupo")).where(_activo(grupo))


def _macroproyecto(_hoy: date) -> Select:
    m = macroproyecto.c
    con_proyectos = exists().where(proyecto.c.id_macroproject == m.id, _activo(proyecto))
    con_empresas = exists().where(
        macroproyecto_empresa.c.id_macroproject == m.id,
        empresa.c.id == macroproyecto_empresa.c.id_company,
        _activo(empresa),
    )
    return select(
        m.id.label("id_macroproyecto"),
        _clave_fecha(m.start_date).label("sk_fecha"),
        m.project_type.label("tipo"),
        m.funding_source.label("fuente_financiacion"),
        m.funding_type.label("tipo_financiacion"),
        m.project_value.label("valor"),
        _si(con_proyectos).label("con_proyectos"),
        _si(con_empresas).label("con_empresas"),
    ).where(_activo(macroproyecto))


def _proyecto(clave: str, tipo: str, *extra: ColumnElement) -> Select:
    p = proyecto.c
    # Un estudiante por proyecto: con varios se cuenta de menos, nunca de más (protege los grupos pequeños).
    estudiante = (
        select(func.min(usuario.c.id))
        .join(proyecto_usuario, proyecto_usuario.c.id_user == usuario.c.id)
        .where(proyecto_usuario.c.id_project == p.id, usuario.c.actor == ACTOR_ESTUDIANTE, _activo(usuario))
        .scalar_subquery()
    )
    return select(
        p.id.label(clave),
        _clave_semestre().label("sk_fecha"),
        p.status.label("estado"),
        p.id_academic_program.label("id_programa"),
        p.modality.label("modalidad"),
        p.cohort.label("cohorte"),
        p.id_macroproject.label("id_macroproyecto"),
        estudiante.label("id_estudiante"),
        _si(p.status.in_(PROYECTO_ACTIVOS)).label("activo"),
        _si(p.status == PROYECTO_FINALIZADO).label("finalizado"),
        _si(p.status == PROYECTO_EN_PRORROGA).label("en_prorroga"),
        *extra,
    ).where(_activo(proyecto), p.project_kind == tipo)


def _practica(_hoy: date) -> Select:
    vinculo = practica_empresa
    union_empresa = and_(vinculo.c.id_project == proyecto.c.id, _activo(vinculo))
    return _proyecto("id_practica", PRACTICA, vinculo.c.id_company.label("sk_empresa")).select_from(
        proyecto.outerjoin(vinculo, union_empresa)
    )


def _trabajo_grado(_hoy: date) -> Select:
    vinculado = exists().where(macroproyecto.c.id == proyecto.c.id_macroproject, _activo(macroproyecto))
    return _proyecto("id_trabajo_grado", TRABAJO_GRADO, _si(vinculado).label("con_macroproyecto"))


def _consultoria(_hoy: date) -> Select:
    c = consultoria.c
    participantes = (
        select(func.count(usuario.c.id))
        .join(consultoria_usuario, consultoria_usuario.c.id_user == usuario.c.id)
        .where(consultoria_usuario.c.id_consultancy == c.id, _activo(usuario))
        .scalar_subquery()
    )
    finalizada = c.status == CONSULTORIA_FINALIZADA
    return select(
        c.id.label("id_consultoria"),
        _clave_fecha(c.start_date).label("sk_fecha"),
        c.status.label("estado"),
        c.id_company.label("sk_empresa"),
        c.id_research_group.label("id_grupo"),
        _medida(case((finalizada, dias_entre(c.end_date, c.start_date)))).label("duracion_dias"),
        _medida(participantes).label("n_participantes"),
        _si(and_(finalizada, c.quality_validated == 0)).label("calidad_pendiente"),
    ).where(_activo(consultoria))


def _convenio(hoy: date) -> Select:
    a = convenio.c
    en_vigor = a.status.in_(CONVENIO_EN_VIGOR)
    vigente = and_(en_vigor, a.end_date >= hoy)
    return select(
        a.id.label("id_convenio"),
        a.status.label("estado"),
        a.id_company.label("sk_empresa"),
        a.agreement_type.label("tipo"),
        a.campus.label("sede"),
        _si(vigente).label("vigente"),
        _si(or_(a.status == CONVENIO_VENCIDO, and_(en_vigor, a.end_date < hoy))).label("vencido"),
        _si(and_(vigente, a.auto_renewal == 0, a.end_date <= hoy + timedelta(days=DIAS_ALERTA_VENCIMIENTO))).label(
            "por_vencer"
        ),
        a.auto_renewal.label("renovacion_automatica"),
        _medida(case((vigente, dias_entre(a.end_date, hoy)))).label("dias_para_vencer"),
    ).where(_activo(convenio))


def _convenio_programa(_hoy: date) -> Select:
    """Un convenio cuenta una vez en cada programa no eliminado al que está vinculado."""
    v = convenio_programa.c
    return (
        select(
            v.id.label("id_vinculo"),
            v.id_agreement.label("id_convenio"),
            convenio.c.status.label("estado"),
            v.id_academic_program.label("id_programa"),
        )
        .join(convenio, and_(convenio.c.id == v.id_agreement, _activo(convenio)))
        .join(programa, and_(programa.c.id == v.id_academic_program, _activo(programa)))
    )


def _convenio_firma(_hoy: date) -> Select:
    a = convenio.c
    return select(
        a.id.label("id_firma"),
        _clave_fecha(a.signing_date).label("sk_fecha"),
        a.id.label("id_convenio"),
        a.id_company.label("sk_empresa"),
    ).where(_activo(convenio))


_DEFINICIONES: dict[str, Callable] = {
    "dir_tiempo": _tiempo,
    "dir_estado": _estado,
    "dir_modalidad": _modalidad,
    "dir_cohorte": _cohorte,
    "dir_programa": _programa,
    "dir_empresa": _empresa,
    "dir_empresa_activa": _empresa_activa,
    "dir_grupo": _grupo,
    "dir_macroproyecto": _macroproyecto,
    "dir_practica": _practica,
    "dir_trabajo_grado": _trabajo_grado,
    "dir_consultoria": _consultoria,
    "dir_convenio": _convenio,
    "dir_convenio_programa": _convenio_programa,
    "dir_convenio_firma": _convenio_firma,
}


def ctes(nombres: Iterable[str], hoy: date) -> list[CTE]:
    """CTE de cada tabla virtual que usa una consulta, en el orden recibido.

    `hoy` es la fecha de la solicitud: los convenios se evalúan contra ella y entra en la huella del SQL, de modo
    que una solicitud guardada se reproduce igual otro día (invariante 6).
    """
    return [_DEFINICIONES[n](hoy).cte(n) for n in nombres if n in metadatos_directo.tables]
