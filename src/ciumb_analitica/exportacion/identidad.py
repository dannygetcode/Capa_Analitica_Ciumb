"""Identidad visual UMB compartida por gráficos y exportación (RF-15, RF-16; diseño 4.5).

Regla del diseño (4.5): el rojo institucional se usa para la marca (encabezados, navegación) y un azul oscuro
para los datos, de modo que los semáforos rojos no se confundan con la marca. Los valores hexadecimales son
PROVISIONALES hasta recibir el manual de marca de la UMB (D-27); cambiarlos aquí los cambia en todo el informe.
"""

from __future__ import annotations

ROJO_UMB = "#B0131E"
AZUL_DATOS = "#1F3864"
GRIS_TEXTO = "#1A1A1A"
GRIS_SUAVE = "#8C8C8C"
FONDO_TABLA = "#F2F2F2"

PALETA_DATOS: tuple[str, ...] = (
    AZUL_DATOS,
    "#8FAADC",
    "#1A1A1A",
    "#2E75B6",
    "#A6A6A6",
    "#5B7DB8",
    "#C9D3E6",
    "#595959",
)
"""Colores de las series, en orden. El primero es el azul de datos; solo azules, negro y grises, como el
prototipo del asistente (D-34); ninguno es el rojo de la marca."""

ESCALA_CALOR = "Blues"
"""Mapa de color secuencial (Matplotlib y Plotly) para los mapas de calor."""

FUENTE = "DejaVu Sans"
"""Tipografía de los gráficos: viene con Matplotlib, así el PNG es igual en cualquier máquina."""

FUENTE_DOCUMENTO = "Arial"
"""Tipografía de DOCX, HTML y PDF (con respaldo sans-serif)."""

INSTITUCION = "Universidad Manuela Beltrán"
UNIDAD = "Centro de Investigaciones de la Universidad Manuela Beltrán (CIUMB)"
