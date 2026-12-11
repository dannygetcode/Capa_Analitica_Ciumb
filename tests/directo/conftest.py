"""Base real simulada (esquema v3.9 reducido) y servicio en modo directo.

Por defecto es SQLite en memoria. Con `MARIADB_URL_PRUEBA` apuntando a una base MariaDB vacía y desechable, las
mismas pruebas corren contra MariaDB:

    MARIADB_URL_PRUEBA=mariadb+pymysql://root:clave@localhost:33306/prueba uv run python -m pytest tests/directo
"""

from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from ciumb_analitica.api.servicio import ModoDatos, Servicio
from ciumb_analitica.directo.conexion import motor_fuente, preparar_rpt
from datos_sinteticos import ciumb_v39
from tests.api.conftest import HOY, SAL

TOKEN = "token-de-prueba-del-backend"  # noqa: S105 - token ficticio de pruebas


def _sqlite(**opciones):
    motor = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    return motor.execution_options(**opciones)


@pytest.fixture(scope="session")
def base():
    """(motor de la base simulada, filas que contiene)."""
    url = os.environ.get("MARIADB_URL_PRUEBA")
    if not url:
        motor = _sqlite()
        return motor, ciumb_v39.poblar(motor)
    carga = create_engine(url)
    datos = ciumb_v39.poblar(carga)
    carga.dispose()
    return motor_fuente(url), datos


@pytest.fixture(scope="session")
def servicio(base) -> Servicio:
    return Servicio(
        motor_lectura=base[0],
        motor_rpt=preparar_rpt(_sqlite(schema_translate_map={"rpt_": None})),
        sal=SAL,
        token=TOKEN,
        hoy=lambda: HOY,
        modo=ModoDatos.DIRECTO,
    )
