"""Lo que necesita la burbuja del asistente (D-34): imagen del gráfico, acceso por rol y token fuera del navegador."""

from __future__ import annotations

import base64
import io

import pandas as pd
import pytest
from matplotlib.image import imread

from ciumb_analitica.exportacion import identidad
from tests.directo.test_api import PROMPTS, _pedir, cliente  # noqa: F401

PNG = "data:image/png;base64,"


def _bytes(grafico: dict) -> bytes:
    assert grafico["imagen"].startswith(PNG)
    return base64.b64decode(grafico["imagen"].removeprefix(PNG), validate=True)


@pytest.mark.parametrize("prompt", PROMPTS, ids=[p["id"] for p in PROMPTS])
def test_el_grafico_llega_como_imagen_si_se_pide(cliente, prompt):  # noqa: F811
    cuerpo = _pedir(cliente, prompt["spec"], incluir_grafico=True).json()
    (grafico,) = cuerpo["graficos"]
    alto, ancho = imread(io.BytesIO(_bytes(grafico)), format="png").shape[:2]
    assert ancho > 400 and alto > 200
    assert grafico["titulo"] == cuerpo["titulo"]
    assert grafico["tipo"] == cuerpo["contrato"]["especificacion"]["grafico"]["tipo"]


def test_el_grafico_no_se_envia_si_no_se_pide(cliente):  # noqa: F811
    """Hacia la capa de IA solo viajan agregados: la imagen la pide el backend, de forma explícita."""
    cuerpo = _pedir(cliente, PROMPTS[0]["spec"]).json()
    assert "graficos" not in cuerpo and "base64" not in str(cuerpo)


def test_la_imagen_es_la_misma_en_cada_peticion(cliente):  # noqa: F811
    una, otra = (_pedir(cliente, PROMPTS[2]["spec"], incluir_grafico=True).json()["graficos"] for _ in range(2))
    assert una == otra


def test_las_plantillas_tambien_devuelven_la_imagen(cliente):  # noqa: F811
    peticion = {"codigo": "INF-TRA-05", "actor": "Administrador", "incluir_grafico": True}
    assert _bytes(cliente.post("/informes", json=peticion).json()["graficos"][0])


def test_una_solicitud_rechazada_no_trae_grafico(cliente):  # noqa: F811
    spec = PROMPTS[0]["spec"] | {"metricas": [{"id": "facturacion"}]}
    cuerpo = _pedir(cliente, spec, incluir_grafico=True).json()
    assert cuerpo["estado"] == "fuera_de_alcance" and "graficos" not in cuerpo


def test_la_imagen_usa_el_azul_del_prototipo(cliente):  # noqa: F811
    spec = next(p["spec"] for p in PROMPTS if p["id"] == "D3")
    imagen = imread(io.BytesIO(_bytes(_pedir(cliente, spec, incluir_grafico=True).json()["graficos"][0])), format="png")
    colores = pd.DataFrame((imagen[:, :, :3].reshape(-1, 3) * 255).round().astype(int)).value_counts()
    azul = tuple(int(identidad.AZUL_DATOS[i : i + 2], 16) for i in (1, 3, 5))
    assert colores.index[0] == (255, 255, 255) and colores.index[1] == azul


@pytest.mark.parametrize("actor", ["Docente", "Estudiante"])
def test_docentes_y_estudiantes_no_reciben_la_imagen(cliente, actor):  # noqa: F811
    assert _pedir(cliente, PROMPTS[0]["spec"], actor=actor, incluir_grafico=True).status_code == 403


def test_un_navegador_de_otro_sitio_no_puede_llamar_al_motor(cliente):  # noqa: F811
    """Sin CORS, el navegador bloquea la llamada directa: el token se queda en el backend."""
    origen = {"Origin": "https://sitio.example", "Access-Control-Request-Method": "POST"}
    respuesta = cliente.options("/informes/personalizado", headers=origen)
    assert respuesta.status_code == 405
    assert "access-control-allow-origin" not in respuesta.headers
