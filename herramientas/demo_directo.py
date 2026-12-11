"""Demostración del modo directo sin Docker, sin ETL y sin acceso a la base real.

    uv run python herramientas/demo_directo.py          # los siete prompts
    uv run python herramientas/demo_directo.py D3 D4    # solo algunos

Crea en memoria una base sintética con el esquema real del CIUMB (v3.9), levanta la API en el mismo proceso, pide los
informes de `datos_sinteticos/prompts_directo.json` y los guarda en `informes_demo/`. Abre el primero en el navegador.
"""

from __future__ import annotations

import json
import logging
import sys
import webbrowser
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from ciumb_analitica.api.app import app  # noqa: E402
from ciumb_analitica.api.servicio import ModoDatos, Servicio  # noqa: E402
from ciumb_analitica.directo.conexion import preparar_rpt  # noqa: E402
from datos_sinteticos import ciumb_v39  # noqa: E402

SALIDA = RAIZ / "informes_demo"


def _memoria(**opciones):
    motor = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    return motor.execution_options(**opciones)


def main(pedidos: list[str]) -> None:
    logging.disable(logging.WARNING)
    base = _memoria()
    ciumb_v39.poblar(base)
    app.state.servicio = Servicio(
        motor_lectura=base,
        motor_rpt=preparar_rpt(_memoria(schema_translate_map={"rpt_": None})),
        sal="sal-de-demostracion-sin-valor",
        token="demo",
        hoy=lambda: date(2026, 11, 5),  # fecha fija: los datos sintéticos llegan hasta octubre de 2026
        modo=ModoDatos.DIRECTO,
    )
    cliente = TestClient(app, headers={"Authorization": "Bearer demo"})
    prompts = json.loads((RAIZ / "datos_sinteticos" / "prompts_directo.json").read_text(encoding="utf-8"))
    SALIDA.mkdir(exist_ok=True)
    primero = None
    for p in prompts:
        if pedidos and p["id"] not in pedidos:
            continue
        peticion = {"spec": p["spec"], "prompt": p["prompt"], "actor": "Administrador"}
        cuerpo = cliente.post("/informes/personalizado", json=peticion).json()
        html = cliente.get(f"/informes/{cuerpo['id_solicitud']}/descargar", params={"formato": "html"})
        ruta = SALIDA / f"directo_{p['id'].lower()}.html"
        ruta.write_bytes(html.content)
        print(f"{p['id']}  {p['prompt']}\n    {cuerpo['titulo']} -> {ruta.relative_to(RAIZ)}")
        primero = primero or ruta
    if primero:
        webbrowser.open(primero.as_uri())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main([a.upper() for a in sys.argv[1:]])
