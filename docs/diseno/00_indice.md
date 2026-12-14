# Diseño de referencia

Extracto del documento de ingeniería con lo necesario para desarrollar sobre el motor: objetivos medibles,
criterios de validación, técnicas estadísticas y el capítulo 4 completo (datos, arquitectura, especificación,
contrato y pantallas). El marco teórico, la introducción y la bibliografía no forman parte del repositorio.

Los archivos conservan la numeración del documento original, porque el código, las pruebas y
`docs/decisiones.md` citan sus secciones, tablas y figuras (p. ej. «4.4.2», «Tabla 20», «Figura 12»). No se
editan para reflejar cambios posteriores: lo que se decidió después está en `docs/decisiones.md`, y lo que vale
para el modo directo está en `docs/integracion_modo_directo.md`.

## Qué leer según la tarea

| Tarea | Archivo | Contenido clave |
|---|---|---|
| Ubicar un componente | `4.1_diagrama_bloques_desarrollo_proyecto.md` | Figura 2: un bloque por paquete de `src/ciumb_analitica/` |
| Tocar `fuentes/`, `datos_sinteticos/` o `trazabilidad/` | `4.2_modelo_datos_fuentes.md`, `4.2.1_diagrama_modelo_cada_fuente.md` | Figuras 3 a 6: modelo inferido de la fuente y esquema `rpt_` |
| Tocar `etl/` o datos personales | `4.2.2_descripcion_modelo.md`, `1.5.5_consideraciones_eticas_legales.md` | Tablas 10 a 13: entidades, campos sensibles y su tratamiento; reglas de calidad; Ley 1581 de 2012 |
| Tocar `dw/` o la compatibilidad de la capa semántica | `4.3.1_diagrama_datawarehouse.md`, `4.3.2_descripcion_datawarehouse.md` | Figuras 7 y 8; Tablas 14 a 17: matriz de bus, dimensiones, grano de los hechos, carga nocturna |
| Agregar una dependencia o una ruta | `4.4_diagrama_arquitectura_general.md`, `4.4.1_componentes_decisiones_arquitectura.md` | Figura 9 (despliegue); Tabla 18 (DA-01 a DA-09); Tabla 19 (tecnologías permitidas) |
| Tocar `spec/`, `semantica/`, `compilador/` o `graficos/` | `4.4.2_especificacion_abierta_informes.md` | Figura 10; Tabla 20 (campos de `ciumb.spec/1.0`); validador de 7 pasos; Tabla 21 (gráficos); plantillas base |
| Tocar `contrato/`, `validador_cifras/` o `api/` | `4.4.3_flujo_solicitud_contrato_datos_validador.md` | Figura 11 (secuencia); Figura 12 (contrato 2.0.0); validador de cifras de 6 pasos; seguridad |
| Escribir pruebas de aceptación | `4.4.4_prompts_ejemplo.md`, `1.5.4_criterios_validacion.md` | Tabla 22 (P1 a P10) y Figuras 13 a 15; cómo se contrasta cada cálculo |
| Tocar `motor/` o `ml/` | `3.1_mineria_datos.md` | Tabla 8: técnicas, supuestos y librería de cada método |
| Medir los resultados | `1.4_objetivos_especificos.md` | Tabla 2: indicadores y metas por objetivo |
| Definir qué devuelve la API a la interfaz | `4.5_diseno_dashboard.md` | Tabla 23 y Figuras 16 a 20 (pantallas). La burbuja vigente está en D-34 |

`4_analisis_diseno_estructuras_datos.md` es la introducción del capítulo 4.

## Figuras

`figuras/figura_NN.png`, de la 2 a la 20, con la misma numeración del documento.
