"""Equivalencia entre el actor del backend (`user.actor`, enum `UserActor`) y el rol del motor (D-33).

Único lugar donde se define. Un actor que no está en la tabla no puede pedir informes: el acceso se concede de
forma explícita.

| Actor del backend | Rol del motor   | Por qué                                                            |
|-------------------|-----------------|--------------------------------------------------------------------|
| Administrador     | administrador   | Igual que `/api/analytics` en el backend (ROLE_ADMIN).              |
| Investigador      | directivo       | Decisión del proyecto: ve los agregados de todo el centro.             |
| Docente           | sin acceso      | El backend no le da analítica.                                      |
| Estudiante        | sin acceso      | El backend no le da analítica.                                      |
"""

from __future__ import annotations

from ciumb_analitica.spec.modelos import Rol

ROL_POR_ACTOR: dict[str, Rol] = {
    "Administrador": Rol.ADMINISTRADOR,
    "Investigador": Rol.DIRECTIVO,
}


class ActorSinAcceso(Exception):  # noqa: N818 - nombre de dominio en español
    pass


def rol_de(actor: str) -> Rol:
    """Rol del motor para un actor del backend. Lanza `ActorSinAcceso` si no tiene uno."""
    try:
        return ROL_POR_ACTOR[actor]
    except KeyError:
        raise ActorSinAcceso(f"el actor «{actor}» no puede pedir informes") from None
