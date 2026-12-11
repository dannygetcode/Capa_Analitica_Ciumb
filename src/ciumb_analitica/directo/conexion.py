"""Conexión de solo lectura a la base del CIUMB y almacenamiento propio del motor (D-33).

La primera barrera de solo lectura es el usuario de MariaDB que entrega el equipo de integración (GRANT SELECT).
Lo de este módulo es la segunda: cada sesión se abre en READ ONLY y con tiempo máximo por consulta.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone

from sqlalchemy import Engine, create_engine, event

from ciumb_analitica.directo.semilla import capa_directa, plantillas_directas
from ciumb_analitica.semantica.almacen import sembrar
from ciumb_analitica.trazabilidad.esquema import ESQUEMA_RPT, metadatos_rpt

_COLOMBIA = timezone(timedelta(hours=-5), "America/Bogota")  # Colombia no tiene horario de verano

TIMEOUT_S_DEFECTO = 30


def hoy_colombia() -> date:
    """Fecha de negocio, igual que `BusinessClock` en el backend."""
    return datetime.now(UTC).astimezone(_COLOMBIA).date()


def motor_fuente(url: str, *, timeout_s: int = TIMEOUT_S_DEFECTO) -> Engine:
    """Motor de lectura sobre la base del CIUMB. Pocas conexiones: el hosting es compartido."""
    motor = create_engine(url, pool_pre_ping=True, pool_size=2, max_overflow=2, pool_recycle=280)
    if motor.dialect.name in ("mysql", "mariadb"):

        @event.listens_for(motor, "connect")
        def _solo_lectura(conexion, _registro):
            with conexion.cursor() as cursor:
                cursor.execute("SET SESSION TRANSACTION READ ONLY")
                cursor.execute("SET SESSION max_statement_time = %s", (timeout_s,))

    return motor


def motor_rpt_local(url: str) -> Engine:
    """Motor de `rpt_` en SQLite, el almacenamiento propio del motor. Crea las tablas y siembra la capa semántica."""
    motor = create_engine(url, connect_args={"timeout": 30})
    return preparar_rpt(motor.execution_options(schema_translate_map={ESQUEMA_RPT: None}))


def preparar_rpt(motor: Engine) -> Engine:
    metadatos_rpt.create_all(motor)
    with motor.begin() as con:
        sembrar(con, capa_directa(), plantillas_directas())
    return motor
