"""Equivalencia entre actores del backend y roles del motor (D-33)."""

from __future__ import annotations

import pytest

from ciumb_analitica.directo.roles import ActorSinAcceso, rol_de
from ciumb_analitica.spec.modelos import Rol


def test_actores_con_acceso():
    assert rol_de("Administrador") is Rol.ADMINISTRADOR
    assert rol_de("Investigador") is Rol.DIRECTIVO


@pytest.mark.parametrize("actor", ["Docente", "Estudiante", "administrador", "", "Rector"])
def test_lo_que_no_esta_en_la_tabla_no_entra(actor):
    with pytest.raises(ActorSinAcceso):
        rol_de(actor)
