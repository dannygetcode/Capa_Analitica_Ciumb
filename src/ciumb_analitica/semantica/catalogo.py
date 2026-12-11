"""Lista blanca de tablas que puede nombrar la capa semántica: las de `ana_` y las virtuales del modo directo.

Los nombres no se repiten entre las dos (las virtuales llevan el prefijo `dir_`), así que un nombre basta para saber
de dónde se lee.
"""

from __future__ import annotations

from sqlalchemy import Table

from ciumb_analitica.directo.esquema import metadatos_directo
from ciumb_analitica.dw import esquema as dw


def tabla(nombre: str) -> Table:
    """Tabla `nombre`. Lanza KeyError si no está en la lista blanca."""
    virtual = metadatos_directo.tables.get(nombre)
    return virtual if virtual is not None else dw.tabla(nombre)
