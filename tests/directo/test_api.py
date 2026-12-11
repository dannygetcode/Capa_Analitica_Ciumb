"""`POST /informes` y `POST /informes/personalizado` en modo directo, de punta a punta y sin ETL (D-33)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ciumb_analitica.api.app import app
from ciumb_analitica.api.servicio import ModoDatos, ServicioNoConfigurado, servicio_del_entorno
from ciumb_analitica.contrato.pii import buscar_pii
from ciumb_analitica.directo.semilla import PLANTILLAS_ACTIVAS, PLANTILLAS_SIN_FUENTE
from ciumb_analitica.semantica.semilla import PLANTILLAS
from datos_sinteticos import ciumb_v39
from tests.conftest import RAIZ, fixture_prompt
from tests.directo.conftest import TOKEN

PROMPTS = json.loads((Path(RAIZ) / "datos_sinteticos" / "prompts_directo.json").read_text(encoding="utf-8"))
CON_FUENTE = ("p02", "p07", "p08")
SIN_FUENTE = ("p01", "p03", "p04", "p05", "p06", "p09")


@pytest.fixture
def cliente(servicio):
    app.state.servicio = servicio
    yield TestClient(app, headers={"Authorization": f"Bearer {TOKEN}"})
    app.state.servicio = None


def _pedir(cliente, spec, **peticion):
    cuerpo = {"spec": spec, "actor": "Administrador", "formatos": ["html", "csv"]} | peticion
    return cliente.post("/informes/personalizado", json=cuerpo)


@pytest.mark.parametrize("spec", [p["spec"] for p in PROMPTS], ids=[p["id"] for p in PROMPTS])
def test_los_prompts_sobre_datos_reales_generan_informe(cliente, spec):
    respuesta = _pedir(cliente, spec)
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "valida", cuerpo["problemas"]
    ids = {i["id"] for s in cuerpo["contrato"]["secciones"] for i in s["indicadores"]}
    assert ids - {"sin_datos"}
    assert buscar_pii(cuerpo["contrato"]) == []
    html = cliente.get(f"/informes/{cuerpo['id_solicitud']}/descargar", params={"formato": "html"})
    assert html.status_code == 200 and ciumb_v39.MARCA_PII not in html.text + respuesta.text


@pytest.mark.parametrize("nombre", CON_FUENTE)
def test_prompts_de_la_tabla_22_con_fuente(cliente, nombre):
    assert _pedir(cliente, fixture_prompt(nombre)["spec"]).json()["estado"] == "valida"


@pytest.mark.parametrize("nombre", SIN_FUENTE)
def test_prompts_de_la_tabla_22_sin_fuente_se_rechazan_con_un_problema_claro(cliente, nombre):
    respuesta = _pedir(cliente, fixture_prompt(nombre)["spec"])
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "fuera_de_alcance"
    assert all(p["mensaje"] for p in respuesta.json()["problemas"])


def test_p10_se_rechaza_por_pedir_datos_de_personas(cliente):
    problemas = _pedir(cliente, fixture_prompt("p10")["spec"]).json()["problemas"]
    assert [p["codigo"] for p in problemas] == ["DIMENSION_IDENTIFICA_PERSONAS"]


def test_el_informe_avisa_que_los_convenios_son_una_foto(cliente):
    cuerpo = _pedir(cliente, next(p["spec"] for p in PROMPTS if p["id"] == "D3")).json()
    assert "ESTADO_ACTUAL" in {a["codigo"] for a in cuerpo["avisos"]}


def test_una_dimension_vacia_se_muestra_como_sin_dato(cliente):
    cuerpo = _pedir(cliente, next(p["spec"] for p in PROMPTS if p["id"] == "D3")).json()
    grupos = {i["grupo"]["sector"] for s in cuerpo["contrato"]["secciones"] for i in s["indicadores"] if "grupo" in i}
    assert "Sin dato" in grupos and "nan" not in grupos


def test_un_resultado_sin_grupos_publicables_no_falla(cliente):
    """Con pocos datos, todos los grupos tienen menos de cinco personas y se suprimen (invariante 4)."""
    spec = {
        "esquema": "ciumb.spec/1.0", "origen": "prompt", "metricas": [{"id": "practicas"}],
        "dimensiones": [{"id": "cohorte"}, {"id": "programa"}, {"id": "estado"}],
        "filtros": [{"campo": "modalidad", "op": "=", "valor": "Virtual"}], "analisis": {"metodo": "frecuencias"},
    }  # fmt: skip
    cuerpo = _pedir(cliente, spec).json()
    assert cuerpo["estado"] == "valida"
    assert "GRUPOS_SUPRIMIDOS" in {a["codigo"] for a in cuerpo["avisos"]}


# --- Roles -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("actor", "estado"),
    [("Administrador", 200), ("Investigador", 200), ("Docente", 403), ("Estudiante", 403), ("Otro", 403), (None, 422)],
)
def test_acceso_segun_el_actor_del_backend(cliente, actor, estado):
    assert _pedir(cliente, PROMPTS[0]["spec"], actor=actor).status_code == estado
    plantilla = {"codigo": "INF-TRA-05", "actor": actor}
    assert cliente.post("/informes", json=plantilla).status_code == estado


def test_el_alcance_de_la_spec_no_sirve_para_ganar_acceso(cliente):
    spec = PROMPTS[0]["spec"] | {"alcance": {"rol": "administrador"}}
    assert _pedir(cliente, spec, actor="Estudiante").status_code == 403


# --- Plantillas, capa semántica y configuración -----------------------------------------------------------------------


def test_catalogo_solo_con_plantillas_que_tienen_fuente(cliente):
    assert {p["codigo_informe"] for p in cliente.get("/informes/catalogo").json()} == set(PLANTILLAS_ACTIVAS)
    assert {p["codigo_informe"] for p in PLANTILLAS} == set(PLANTILLAS_ACTIVAS) | set(PLANTILLAS_SIN_FUENTE)


@pytest.mark.parametrize("codigo", PLANTILLAS_ACTIVAS)
def test_plantillas_activas_generan_informe(cliente, codigo):
    respuesta = cliente.post("/informes", json={"codigo": codigo, "actor": "Administrador"})
    assert respuesta.json()["estado"] == "valida"


def test_una_plantilla_sin_fuente_explica_por_que(cliente):
    respuesta = cliente.post("/informes", json={"codigo": "INF-COS-02", "actor": "Administrador"})
    assert respuesta.status_code == 404 and "facturación" in respuesta.json()["detail"]


def test_la_capa_semantica_no_publica_lo_que_no_tiene_fuente_ni_nombres_de_tablas(cliente):
    cuerpo = cliente.get("/semantica").json()
    codigos = {m["codigo"] for m in cuerpo["metricas"]} | {d["codigo"] for d in cuerpo["dimensiones"]}
    assert not codigos & {"facturacion", "satisfaccion", "hitos", "presupuesto_ejecutado", "facultad", "accesos"}
    assert "dir_" not in str(cuerpo)


@pytest.fixture
def entorno_directo(monkeypatch, tmp_path):
    for variable in ("DATABASE_URL_LECTURA", "DATABASE_URL_RPT", "DATABASE_URL_FUENTE"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("MODO_DATOS", "directo")
    monkeypatch.setenv("SAL_SEUDONIMIZACION", "sal-de-prueba-1234567890")
    monkeypatch.chdir(tmp_path)
    return monkeypatch


def test_configuracion_del_modo_directo(entorno_directo, tmp_path):
    entorno_directo.setenv("DATABASE_URL_FUENTE", "mariadb+pymysql://lector:x@localhost/ciumb")
    servicio = servicio_del_entorno()
    assert servicio.modo is ModoDatos.DIRECTO
    assert "practicas" in servicio.capa().metricas  # la trazabilidad local queda lista para usar
    assert (tmp_path / "rpt_motor.db").is_file()
    servicio.motor_rpt.dispose()


@pytest.mark.parametrize(
    "variables",
    [
        {},
        {"DATABASE_URL_FUENTE": "sqlite://", "DATABASE_URL_RPT": "mariadb+pymysql://u:x@localhost/ciumb"},
        {"MODO_DATOS": "otro"},
    ],
    ids=["sin fuente", "rpt en la base del CIUMB", "modo desconocido"],
)
def test_configuracion_invalida(entorno_directo, variables):
    for nombre, valor in variables.items():
        entorno_directo.setenv(nombre, valor)
    with pytest.raises(ServicioNoConfigurado):
        servicio_del_entorno()
