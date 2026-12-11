"""Datos sintéticos de la base real del CIUMB (esquema v3.9 reducido) para probar y mostrar el modo directo.

Semilla fija: siempre genera lo mismo. Uno de cada doce registros está borrado (`deleted_at`) y los campos sensibles
llevan la marca `MARCA_PII`, para comprobar que nunca aparecen en un informe.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import Engine, MetaData, Table, insert, text

DDL = Path(__file__).with_name("ciumb_v39.sql")
SEMILLA = 20261120
MARCA_PII = "DATO-PERSONAL"
BORRADO = datetime(2026, 6, 1)

PROGRAMAS = (
    ("Ingeniería de Software", "Pregrado"), ("Enfermería", "Pregrado"), ("Fisioterapia", "Pregrado"),
    ("Derecho", "Pregrado"), ("Psicología", "Pregrado"), ("Gerencia de Proyectos", "Especialización"),
)  # fmt: skip
SECTORES = ("Salud", "Tecnología", "Educación", "Industria")
CIUDADES = ("Bogotá", "Bucaramanga", "Cajicá")
TIPOS_MACRO = (
    "Investigación y desarrollo", "Investigación, desarrollo e innovación", "Extensión y responsabilidad social",
    "Investigación creación",
)  # fmt: skip
GRUPOS = ("Desarrollo de Software Empresarial", "Salud Pública", "Estudios Jurídicos")
ESTADOS_PROYECTO = ("Activo", "Finalizado", "En prórroga", "Inactivo")
ESTADOS_CONVENIO = ("Vigente", "Por vencer", "Vencido", "Terminado", "Suspendido")


def generar() -> dict[str, list[dict]]:
    """Filas de cada tabla."""
    rng = random.Random(SEMILLA)

    def borrado():
        return BORRADO if rng.random() < 1 / 12 else None

    def fecha(desde: int, hasta: int) -> date:
        return date(desde, 1, 1) + timedelta(days=rng.randrange((hasta - desde + 1) * 365))

    usuarios = [
        {"id": i, "actor": actor, "full_name": MARCA_PII, "institutional_email": MARCA_PII, "deleted_at": borrado()}
        for i, actor in enumerate(["Estudiante"] * 700 + ["Docente"] * 40 + ["Investigador"] * 20, start=1)
    ]
    docentes = range(701, 761)
    empresas = [
        {
            "id": i, "nit": MARCA_PII, "name": MARCA_PII, "email": MARCA_PII, "city": rng.choice(CIUDADES),
            "id_sector": rng.choice([1, 2, 3, 4, None]), "size": rng.choice(("Micro", "Pequeña", "Mediana", "Grande")),
            "type": rng.choice(("Pública", "Privada", "Mixta")), "deleted_at": borrado(),
        }
        for i in range(1, 31)
    ]  # fmt: skip
    macros = [
        {
            "id": i, "project_type": rng.choice(TIPOS_MACRO), "title": MARCA_PII, "start_date": fecha(2022, 2026),
            "funding_type": rng.choice(("Financiado", "Solidario")),
            "funding_source": rng.choice(("Interna", "Externa")),
            "project_value": rng.choice([None, *range(20_000_001, 300_000_000, 10_345_677)]), "deleted_at": borrado(),
        }
        for i in range(1, 81)
    ]  # fmt: skip
    proyectos, participantes, practicas = [], [], []
    siguiente_estudiante = 0
    for anio in range(2019, 2027):
        for cohorte in ("I", "II"):
            for n in range(40):
                id_ = len(proyectos) + 1
                es_practica = n < 26
                proyectos.append(
                    {
                        "id": id_, "id_macroproject": rng.choice([None, None, rng.randint(1, 80)]),
                        "project_kind": "Práctica empresarial" if es_practica else "Trabajo de grado",
                        "id_academic_program": rng.choice([1, 1, 2, 3, 4, 5, 6]), "title": MARCA_PII,
                        "course_year": anio, "cohort": f"{anio}-{cohorte}",
                        "modality": rng.choice(("Presencial", "Presencial", "Virtual", None)),
                        "status": rng.choice(ESTADOS_PROYECTO[:3] if anio == 2026 else ESTADOS_PROYECTO[1:]),
                        "deleted_at": borrado(),
                    }
                )  # fmt: skip
                siguiente_estudiante = siguiente_estudiante % 700 + 1
                for persona in {siguiente_estudiante, rng.choice(docentes)}:
                    participantes.append({"id": len(participantes) + 1, "id_project": id_, "id_user": persona})
                if es_practica:
                    practicas.append(
                        {
                            "id": len(practicas) + 1, "id_project": id_, "id_company": min(rng.randint(1, 30), 30),
                            "external_tutor_name": MARCA_PII, "deleted_at": None,
                        }
                    )  # fmt: skip
    convenios = [
        {
            "id": i, "id_company": rng.randint(1, 30), "campus": rng.choice((*CIUDADES, None)),
            "practices_contact_name": MARCA_PII, "signing_date": (firma := fecha(2022, 2026)),
            "end_date": firma + timedelta(days=rng.choice((365, 730, 1460))), "auto_renewal": rng.choice((0, 0, 1)),
            "agreement_type": rng.choice(("docente-servicio", "cooperación", "investigación")),
            "status": rng.choice(ESTADOS_CONVENIO), "deleted_at": borrado(),
        }
        for i in range(1, 91)
    ]  # fmt: skip
    # Casos de borde de la ventana de vencimiento respecto al 2026-11-05 (hoy, +30 días, +31 días y ayer).
    for i, fin in enumerate((date(2026, 11, 5), date(2026, 12, 5), date(2026, 12, 6), date(2026, 11, 4))):
        convenios[i] |= {"status": "Vigente", "auto_renewal": 0, "end_date": fin, "deleted_at": None}
    vinculos = [(a, p) for a in range(1, 91) for p in sorted(rng.sample(range(1, 7), rng.choice((0, 1, 1, 2))))]
    consultorias = [
        {
            "id": i, "id_company": rng.randint(1, 30), "id_research_group": rng.randint(1, 3), "title": MARCA_PII,
            "signatory_email": MARCA_PII, "start_date": (inicio := fecha(2023, 2026)),
            "end_date": inicio + timedelta(days=rng.randint(60, 300)), "status": rng.choice(("Iniciada", "Finalizada")),
            "quality_validated": rng.choice((0, 1)), "deleted_at": borrado(),
        }
        for i in range(1, 91)
    ]  # fmt: skip
    equipo = [(c, u) for c in range(1, 91) for u in sorted(rng.sample(range(690, 761), rng.randint(0, 5)))]
    return {
        "user": usuarios,
        "sector": [{"id": i, "name": s} for i, s in enumerate(SECTORES, start=1)],
        "company": empresas,
        "macroproject": macros,
        "macroproject_company": [
            {"id": i, "id_macroproject": rng.randint(1, 80), "id_company": rng.randint(1, 30)} for i in range(1, 41)
        ],
        "academic_program": [
            {"id": i, "name": n, "level": nivel, "deleted_at": BORRADO if i == 6 else None}
            for i, (n, nivel) in enumerate(PROGRAMAS, start=1)
        ],
        "project": proyectos,
        "project_user": participantes,
        "project_internship_company": practicas,
        "agreement": convenios,
        "agreement_academic_program": [
            {"id": i, "id_agreement": a, "id_academic_program": p} for i, (a, p) in enumerate(vinculos, start=1)
        ],
        "research_group": [{"id": i, "name": g, "deleted_at": None} for i, g in enumerate(GRUPOS, start=1)],
        "consultancy": consultorias,
        "consultancy_user": [
            {"id": i, "id_consultancy": c, "id_user": u} for i, (c, u) in enumerate(equipo, start=1)
        ],
    }  # fmt: skip


def poblar(motor: Engine) -> dict[str, list[dict]]:
    """Crea las tablas en una base vacía y las llena. Devuelve las filas, para contrastar los cálculos."""
    datos = generar()
    with motor.begin() as con:
        for sentencia in DDL.read_text(encoding="utf-8").split(";"):
            if sentencia.strip():
                con.execute(text(sentencia))
        for nombre, filas in datos.items():
            con.execute(insert(Table(nombre, MetaData(), autoload_with=con)), filas)
    return datos
