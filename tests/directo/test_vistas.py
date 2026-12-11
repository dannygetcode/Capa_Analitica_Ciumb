"""Vistas del modo directo: lista blanca, privacidad y cálculos contrastados con Python puro.

El contraste no reutiliza el SQL: recalcula cada métrica desde las filas sintéticas con las definiciones de
`docs/api/analitica.md` del backend.
"""

from __future__ import annotations

import re
import statistics
from collections import Counter
from datetime import date, timedelta

import pytest

from ciumb_analitica.compilador.compilador import compilar, ejecutar
from ciumb_analitica.directo import vistas
from ciumb_analitica.directo.esquema import metadatos_directo
from ciumb_analitica.directo.semilla import METRICAS_DIRECTAS, capa_directa
from ciumb_analitica.spec.validador import validar
from datos_sinteticos import ciumb_v39
from tests.api.conftest import HOY

CAPA = capa_directa()
TODO = {"desde": "2015-01-01", "hasta": "2026-10-31"}
CIERRE = date(2026, 10, 31)

PROHIBIDAS = {
    "full_name", "institutional_email", "password_hash", "id_number", "nit", "phone", "email", "address",
    "legal_representative", "representative_id_number", "practices_contact_name", "external_tutor_name",
    "external_tutor_email", "signatory_name", "signatory_email", "signatory_phone", "signatory_id_number", "title",
}  # fmt: skip


def _plan(metrica, *dimensiones, hoy=HOY, **spec):
    datos = {
        "esquema": "ciumb.spec/1.0", "origen": "prompt", "metricas": [{"id": metrica}], "periodo": TODO,
        "dimensiones": [{"id": d} for d in dimensiones], "analisis": {"metodo": "frecuencias"},
        "alcance": {"rol": "administrador"},
    } | spec  # fmt: skip
    resultado = validar(datos, CAPA, hoy=hoy)
    assert resultado.spec is not None, resultado.problemas
    return compilar(resultado.spec, CAPA, hoy=hoy)


def _consultar(base, metrica, *dimensiones, **spec):
    """{valores de las dimensiones: valor de la métrica}; sin dimensiones, el valor."""
    with base[0].connect() as con:
        (datos,) = ejecutar(con, _plan(metrica, *dimensiones, **spec)).values()
    if not dimensiones:
        return datos[metrica].iloc[0]
    claves = [c for c in datos.columns if c in dimensiones or c.startswith("tiempo_")]
    filas = datos[claves].astype(object).where(datos[claves].notna(), None).itertuples(index=False)
    return {(f[0] if len(claves) == 1 else tuple(f)): v for f, v in zip(filas, datos[metrica], strict=True)}


def _vivos(filas):
    return [f for f in filas if f["deleted_at"] is None]


def _proyectos(datos, tipo):
    inicio = {f["id"]: date(f["course_year"], 7 if f["cohort"].endswith("-II") else 1, 1) for f in datos["project"]}
    return [p for p in _vivos(datos["project"]) if p["project_kind"] == tipo and inicio[p["id"]] <= CIERRE]


def _cerrados(filas, columna="start_date"):
    return [f for f in _vivos(filas) if f[columna] <= CIERRE]


# --- Lista blanca y privacidad --------------------------------------------------------------------------------------


def test_las_vistas_no_pueden_leer_columnas_sensibles():
    leidas = {c.name for t in vistas.metadatos_real.tables.values() for c in t.columns}
    assert not leidas & PROHIBIDAS


def test_las_columnas_existen_en_el_esquema_v39():
    ddl = ciumb_v39.DDL.read_text(encoding="utf-8")
    definidas = {
        nombre: set(re.findall(r"(?:\(|, )(\w+) [A-Z]", cuerpo))
        for nombre, cuerpo in re.findall(r"CREATE TABLE `?(\w+)`? (\(.*\));", ddl)
    }
    for tabla in vistas.metadatos_real.tables.values():
        assert {c.name for c in tabla.columns} <= definidas[tabla.name], tabla.name


def test_cada_tabla_virtual_tiene_su_definicion_y_sus_columnas():
    assert set(vistas._DEFINICIONES) == set(metadatos_directo.tables)
    for nombre, tabla in metadatos_directo.tables.items():
        (cte,) = vistas.ctes([nombre], HOY)
        assert {c.name for c in cte.columns} == {c.name for c in tabla.columns}, nombre


@pytest.mark.parametrize("metrica", [m.codigo for m in METRICAS_DIRECTAS])
def test_toda_metrica_se_puede_consultar_por_cada_dimension_que_publica(base, metrica):
    for dimension in CAPA.dimensiones_compatibles(metrica):
        sql = _plan(metrica, dimension).sql_texto()
        assert sql.count("SELECT") and not re.search(r"\b(INSERT|UPDATE|DELETE|DROP)\b", sql)
        assert not any(re.search(rf"\.{c}\b", sql) for c in PROHIBIDAS)
        _consultar(base, metrica, dimension)


def test_misma_spec_misma_huella_y_la_fecha_cuenta():
    assert _plan("convenios_vigentes").huella == _plan("convenios_vigentes").huella
    assert _plan("convenios_vigentes").huella != _plan("convenios_vigentes", hoy=HOY + timedelta(days=1)).huella


# --- Cálculos: prácticas y trabajos de grado ------------------------------------------------------------------------


def test_practicas_por_estado_excluye_borradas(base):
    esperado = Counter(p["status"] for p in _proyectos(base[1], "Práctica empresarial"))
    assert _consultar(base, "practicas", "estado") == esperado


def test_practicas_activas_incluyen_las_prorrogas(base):
    esperado = sum(p["status"] in ("Activo", "En prórroga") for p in _proyectos(base[1], "Práctica empresarial"))
    assert _consultar(base, "practicas_activas") == esperado


def test_practicas_por_programa_dejan_sin_nombre_las_del_programa_eliminado(base):
    nombres = {p["id"]: p["name"] for p in _vivos(base[1]["academic_program"])}
    esperado = Counter(nombres.get(p["id_academic_program"]) for p in _proyectos(base[1], "Práctica empresarial"))
    assert _consultar(base, "practicas", "programa") == esperado


def test_trabajos_de_grado_por_semestre(base):
    esperado = Counter(
        (p["course_year"], 2 if p["cohort"].endswith("-II") else 1) for p in _proyectos(base[1], "Trabajo de grado")
    )
    dimension = [{"id": "tiempo", "granularidad": "semestre"}]
    assert _consultar(base, "trabajos_grado", "tiempo", dimensiones=dimension) == esperado


def test_trabajos_de_grado_vinculados_solo_cuentan_macroproyectos_vivos(base):
    vivos = {m["id"] for m in _vivos(base[1]["macroproject"])}
    trabajos = _proyectos(base[1], "Trabajo de grado")
    esperado = 100 * sum(t["id_macroproject"] in vivos for t in trabajos) / len(trabajos)
    assert _consultar(base, "pct_trabajos_con_macroproyecto") == pytest.approx(esperado)


# --- Cálculos: macroproyectos, consultorías y empresas ----------------------------------------------------------------


def test_valor_de_macroproyectos_suma_y_promedio_sin_nulos(base):
    valores = [m["project_value"] for m in _cerrados(base[1]["macroproject"]) if m["project_value"] is not None]
    assert _consultar(base, "valor_macroproyectos") == sum(valores)  # exacto: son pesos
    promedio = _consultar(
        base, "valor_macroproyectos", metricas=[{"id": "valor_macroproyectos", "agregacion": "promedio"}]
    )
    assert promedio == pytest.approx(statistics.mean(valores))


def test_macroproyectos_con_proyectos(base):
    macros = _cerrados(base[1]["macroproject"])
    con = {p["id_macroproject"] for p in _vivos(base[1]["project"])}
    esperado = 100 * sum(m["id"] in con for m in macros) / len(macros)
    assert _consultar(base, "pct_macroproyectos_con_proyectos") == pytest.approx(esperado)


def test_duracion_solo_de_consultorias_finalizadas(base):
    dias = [
        (c["end_date"] - c["start_date"]).days for c in _cerrados(base[1]["consultancy"]) if c["status"] == "Finalizada"
    ]
    assert _consultar(base, "duracion_consultoria") == pytest.approx(statistics.mean(dias))


def test_consultorias_sin_validar(base):
    esperado = sum(
        c["status"] == "Finalizada" and c["quality_validated"] == 0 for c in _cerrados(base[1]["consultancy"])
    )
    assert _consultar(base, "consultorias_sin_validar") == esperado


def test_participantes_no_cuenta_usuarios_borrados(base):
    vivos = {u["id"] for u in _vivos(base[1]["user"])}
    equipo = Counter(v["id_consultancy"] for v in base[1]["consultancy_user"] if v["id_user"] in vivos)
    consultorias = _cerrados(base[1]["consultancy"])
    esperado = statistics.mean(equipo[c["id"]] for c in consultorias)
    assert _consultar(base, "n_participantes") == pytest.approx(esperado)


def test_empresas_por_tamano(base):
    assert _consultar(base, "empresas", "tamano_empresa") == Counter(e["size"] for e in _vivos(base[1]["company"]))


# --- Cálculos: convenios (definiciones de docs/api/analitica.md del backend) -----------------------------------------


def _en_vigor(a):
    return a["status"] in ("Vigente", "Por vencer")


@pytest.mark.parametrize(
    ("metrica", "regla"),
    [
        ("convenios_vigentes", lambda a: _en_vigor(a) and a["end_date"] >= HOY),
        ("convenios_vencidos", lambda a: a["status"] == "Vencido" or (_en_vigor(a) and a["end_date"] < HOY)),
        (
            "convenios_por_vencer",
            lambda a: _en_vigor(a) and not a["auto_renewal"] and HOY <= a["end_date"] <= HOY + timedelta(days=30),
        ),
    ],
)
def test_convenios_segun_las_reglas_del_backend(base, metrica, regla):
    esperado = sum(regla(a) for a in _vivos(base[1]["agreement"]))
    assert esperado > 0
    assert _consultar(base, metrica) == esperado


def test_convenios_son_una_foto_que_el_periodo_no_filtra(base):
    total = len(_vivos(base[1]["agreement"]))
    assert _consultar(base, "convenios") == total
    assert _consultar(base, "convenios", periodo={"desde": "2026-01-01", "hasta": "2026-01-31"}) == total
    assert not CAPA.es_compatible("convenios", "tiempo")


def test_convenios_firmados_si_dependen_del_periodo(base):
    esperado = Counter(a["signing_date"].year for a in _cerrados(base[1]["agreement"], "signing_date"))
    assert _consultar(base, "convenios_firmados", "anio") == esperado


def test_un_convenio_cuenta_en_cada_programa_vivo(base):
    programas = {p["id"]: p["name"] for p in _vivos(base[1]["academic_program"])}
    convenios = {a["id"] for a in _vivos(base[1]["agreement"])}
    esperado = Counter(
        programas[v["id_academic_program"]]
        for v in base[1]["agreement_academic_program"]
        if v["id_agreement"] in convenios and v["id_academic_program"] in programas
    )
    assert _consultar(base, "convenios_programa", "programa") == esperado


def test_dias_para_vencer(base):
    dias = [(a["end_date"] - HOY).days for a in _vivos(base[1]["agreement"]) if _en_vigor(a) and a["end_date"] >= HOY]
    assert _consultar(base, "dias_para_vencer") == pytest.approx(statistics.mean(dias))
