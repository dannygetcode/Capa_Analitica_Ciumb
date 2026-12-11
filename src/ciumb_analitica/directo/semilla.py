"""Capa semántica y plantillas del modo directo: solo lo que el esquema real del CIUMB puede responder (D-33).

Lo que no tiene fuente (facturación, satisfacción, hitos, presupuesto ejecutado, facultad, accesos...) no se
publica en `GET /semantica`, así que la capa de IA nunca lo propone. El inventario completo, métrica por métrica,
está en `docs/integracion_modo_directo.md`.
"""

from __future__ import annotations

from ciumb_analitica.semantica.modelos import CapaSemantica
from ciumb_analitica.semantica.semilla import (
    _CAT,
    _PROMEDIABLE,
    _TMP,
    PLANTILLAS,
    _conteo,
    _dim,
    _medida,
    _razon,
    derivar_compatibilidad,
)
from ciumb_analitica.spec.modelos import Agregacion

_SUMA = (Agregacion.SUMA,)
_SUMA_Y_PROMEDIO = (Agregacion.SUMA, Agregacion.PROMEDIO, Agregacion.MEDIANA)
_PROMEDIO_PRIMERO = (Agregacion.PROMEDIO, Agregacion.MEDIANA, Agregacion.SUMA)
_ESTUDIANTE = "id_estudiante"
_ACTUAL = " Foto del día: el periodo no lo filtra."

METRICAS_DIRECTAS = (
    # --- Prácticas empresariales ------------------------------------------------------------------------------
    _conteo("practicas", "Prácticas", "Número de prácticas empresariales, por semestre académico.", "dir_practica",
            ("prácticas empresariales", "practicantes", "cuántas prácticas"), unidad="practicas",
            columna_personas=_ESTUDIANTE),
    _medida("practicas_activas", "Prácticas activas", "Prácticas en estado Activo o En prórroga.", "dir_practica",
            "activo", ("prácticas en curso", "prácticas vigentes"), agregaciones=_SUMA, unidad="practicas",
            columna_personas=_ESTUDIANTE),
    _medida("practicas_en_prorroga", "Prácticas en prórroga", "Prácticas en estado En prórroga.", "dir_practica",
            "en_prorroga", ("prórrogas de práctica",), agregaciones=_SUMA, unidad="practicas",
            columna_personas=_ESTUDIANTE),
    _razon("pct_practicas_finalizadas", "Porcentaje de prácticas finalizadas", "Prácticas finalizadas sobre el total.",
           "dir_practica", "100 * finalizado / *", ("tasa de finalización", "prácticas terminadas"),
           columna_personas=_ESTUDIANTE),
    # --- Trabajos de grado --------------------------------------------------------------------------------------
    _conteo("trabajos_grado", "Trabajos de grado", "Número de trabajos de grado, por semestre académico.",
            "dir_trabajo_grado", ("tesis", "proyectos de grado", "proyectos de investigación de estudiantes"),
            unidad="trabajos de grado", columna_personas=_ESTUDIANTE),
    _medida("trabajos_grado_activos", "Trabajos de grado activos", "Trabajos de grado en estado Activo o En prórroga.",
            "dir_trabajo_grado", "activo", ("tesis en curso",), agregaciones=_SUMA, unidad="trabajos de grado",
            columna_personas=_ESTUDIANTE),
    _medida("trabajos_grado_en_prorroga", "Trabajos de grado en prórroga", "Trabajos de grado en estado En prórroga.",
            "dir_trabajo_grado", "en_prorroga", ("tesis en prórroga",), agregaciones=_SUMA,
            unidad="trabajos de grado", columna_personas=_ESTUDIANTE),
    _razon("pct_trabajos_con_macroproyecto", "Trabajos de grado vinculados a un macroproyecto",
           "Trabajos de grado vinculados a un macroproyecto sobre el total.", "dir_trabajo_grado",
           "100 * con_macroproyecto / *", ("tesis asociadas a macroproyectos",), columna_personas=_ESTUDIANTE),
    # --- Macroproyectos -----------------------------------------------------------------------------------------
    _conteo("macroproyectos", "Macroproyectos", "Número de macroproyectos, por fecha de inicio.", "dir_macroproyecto",
            ("macro proyectos", "cuántos macroproyectos"), unidad="macroproyectos"),
    _medida("valor_macroproyectos", "Valor de los macroproyectos",
            "Valor registrado de los macroproyectos. El promedio excluye los que no lo tienen.", "dir_macroproyecto",
            "valor", ("inversión en macroproyectos", "presupuesto de macroproyectos"), agregaciones=_SUMA_Y_PROMEDIO,
            unidad="COP"),
    _razon("pct_macroproyectos_con_proyectos", "Macroproyectos con proyectos",
           "Macroproyectos con al menos un proyecto vinculado sobre el total.", "dir_macroproyecto",
           "100 * con_proyectos / *", ("cobertura de macroproyectos",)),
    _razon("pct_macroproyectos_con_empresas", "Macroproyectos con empresas",
           "Macroproyectos con al menos una empresa vinculada sobre el total.", "dir_macroproyecto",
           "100 * con_empresas / *", ("macroproyectos con aliados",)),
    # --- Convenios ------------------------------------------------------------------------------------------------
    _conteo("convenios", "Convenios", "Número de convenios registrados." + _ACTUAL, "dir_convenio",
            ("acuerdos", "cuántos convenios"), unidad="convenios"),
    _medida("convenios_vigentes", "Convenios vigentes", "Convenios en vigor que no han llegado a su fecha de fin."
            + _ACTUAL, "dir_convenio", "vigente", ("convenios activos",), agregaciones=_SUMA, unidad="convenios"),
    _medida("convenios_vencidos", "Convenios vencidos", "Convenios que ya pasaron su fecha de fin." + _ACTUAL,
            "dir_convenio", "vencido", ("convenios expirados",), agregaciones=_SUMA, unidad="convenios"),
    _medida("convenios_por_vencer", "Convenios por vencer",
            "Convenios vigentes sin renovación automática que vencen en los próximos 30 días." + _ACTUAL,
            "dir_convenio", "por_vencer", ("convenios próximos a vencer",), agregaciones=_SUMA, unidad="convenios"),
    _medida("dias_para_vencer", "Días para vencer", "Días que le faltan a cada convenio vigente para vencer." + _ACTUAL,
            "dir_convenio", "dias_para_vencer", ("vencimiento de convenios",), agregaciones=_PROMEDIABLE,
            unidad="dias"),
    _razon("pct_renovacion_automatica", "Convenios con renovación automática",
           "Convenios con renovación automática sobre el total." + _ACTUAL, "dir_convenio",
           "100 * renovacion_automatica / *", ("renovación de convenios",)),
    _conteo("convenios_programa", "Convenios por programa",
            "Vínculos entre convenios y programas: un convenio cuenta en cada programa al que sirve." + _ACTUAL,
            "dir_convenio_programa", ("convenios de cada programa",), unidad="convenios"),
    _conteo("convenios_firmados", "Convenios firmados", "Número de convenios según su fecha de firma.",
            "dir_convenio_firma", ("firma de convenios", "convenios nuevos"), unidad="convenios"),
    # --- Consultorías --------------------------------------------------------------------------------------------
    _conteo("consultorias", "Consultorías", "Número de consultorías, por fecha de inicio.", "dir_consultoria",
            ("asesorías", "cuántas consultorías"), unidad="consultorias"),
    _medida("duracion_consultoria", "Duración de las consultorías",
            "Días entre el inicio y el fin de cada consultoría finalizada.", "dir_consultoria", "duracion_dias",
            ("tiempo de consultoría",), agregaciones=_PROMEDIABLE, unidad="dias"),
    _medida("n_participantes", "Participantes por consultoría", "Número de personas vinculadas a cada consultoría.",
            "dir_consultoria", "n_participantes", ("equipo consultor", "consultores"), agregaciones=_PROMEDIO_PRIMERO,
            unidad="personas"),
    _medida("consultorias_sin_validar", "Consultorías sin validar calidad",
            "Consultorías finalizadas cuya calidad no se ha validado.", "dir_consultoria", "calidad_pendiente",
            ("pendientes de calidad",), agregaciones=_SUMA, unidad="consultorias"),
    # --- Empresas ---------------------------------------------------------------------------------------------------
    _conteo("empresas", "Empresas", "Número de empresas registradas y no eliminadas." + _ACTUAL, "dir_empresa_activa",
            ("organizaciones", "aliados", "cuántas empresas"), unidad="empresas"),
)  # fmt: skip

DIMENSIONES_DIRECTAS = (
    _dim("tiempo", "Tiempo", "Fecha propia de cada registro, por mes, trimestre, semestre o año. Las prácticas y los "
         "trabajos de grado solo tienen semestre.", "dir_tiempo.fecha",
         ("fecha", "mes a mes", "mensual", "trimestral", "semestral", "anual", "evolución"), _TMP),
    _dim("periodo_academico", "Periodo académico", "Periodo académico, p. ej. 2026-2.", "dir_tiempo.periodo_academico",
         ("semestre académico", "periodo"), _TMP),
    _dim("anio", "Año", "Año calendario.", "dir_tiempo.anio", ("año", "vigencia"), _TMP),
    _dim("programa", "Programa académico", "Programa académico.", "dir_programa.programa", ("carrera", "programas")),
    _dim("nivel_programa", "Nivel del programa", "Pregrado, especialización, maestría, doctorado o tecnología.",
         "dir_programa.nivel", ("nivel académico", "pregrado o posgrado")),
    _dim("estado", "Estado", "Estado actual del registro.", "dir_estado.estado", ("estados", "situación")),
    _dim("modalidad", "Modalidad", "Presencial o virtual.", "dir_modalidad.modalidad", ("presencial", "virtual")),
    _dim("cohorte", "Cohorte", "Cohorte académica, p. ej. 2026-I.", "dir_cohorte.cohorte", ("grupo de ingreso",)),
    _dim("empresa", "Empresa", "Empresa vinculada (por clave interna, nunca por su nombre).", "dir_empresa.sk_empresa",
         ("empresas", "organización", "cliente"), viaja_a_ia=False),
    _dim("sector", "Sector de la empresa", "Sector económico de la empresa.", "dir_empresa.sector",
         ("sector económico", "industria")),
    _dim("ciudad", "Ciudad de la empresa", "Ciudad de la empresa.", "dir_empresa.ciudad", ("ciudades", "ubicación")),
    _dim("tipo_empresa", "Tipo de empresa", "Pública, privada o mixta.", "dir_empresa.tipo", ("clase de empresa",)),
    _dim("tamano_empresa", "Tamaño de la empresa", "Micro, pequeña, mediana o grande.", "dir_empresa.tamano",
         ("tamaño",)),
    _dim("tipo_convenio", "Tipo de convenio", "Tipo de convenio.", "dir_convenio.tipo", ("clase de convenio",)),
    _dim("sede", "Sede", "Sede del convenio: Bogotá, Bucaramanga o Cajicá.", "dir_convenio.sede", ("campus",)),
    _dim("tipo_macroproyecto", "Tipo de macroproyecto", "Investigación, extensión o creación.",
         "dir_macroproyecto.tipo", ("clase de macroproyecto",)),
    _dim("fuente_financiacion", "Fuente de financiación", "Interna o externa.",
         "dir_macroproyecto.fuente_financiacion", ("financiación interna o externa",)),
    _dim("tipo_financiacion", "Tipo de financiación", "Financiado o solidario.", "dir_macroproyecto.tipo_financiacion",
         ("financiado o solidario",)),
    _dim("grupo_investigacion", "Grupo de investigación", "Grupo de investigación de la consultoría.",
         "dir_grupo.grupo", ("grupos de investigación",)),
    # Identifica personas: existe para explicar el rechazo (paso 7 del validador), nunca se compila.
    _dim("estudiante", "Estudiante", "Estudiante de la práctica o del trabajo de grado.",
         "dir_practica.id_estudiante", ("estudiantes", "practicante", "alumno", "nombres", "correos", "documento"),
         _CAT, identifica_persona=True, viaja_a_ia=False),
)  # fmt: skip

PLANTILLAS_ACTIVAS = ("INF-EMP-03", "INF-TRA-05")

PLANTILLAS_SIN_FUENTE: dict[str, str] = {
    "INF-INV-01": "el sistema no registra proyectos de investigación con historia de estados",
    "INF-INV-02": "el sistema no registra presupuesto asignado ni ejecutado",
    "INF-COS-02": "el sistema no registra la facturación de las consultorías",
    "INF-TRA-04": "el sistema no registra proyectos de investigación con historia mensual",
    "INF-TRA-06": "el sistema no registra la satisfacción de las consultorías",
    "INF-TRA-07": "el sistema no registra presupuesto ejecutado",
}
"""Plantillas base desactivadas en el modo directo y el motivo que recibe quien las pide."""


def plantillas_directas() -> tuple[dict, ...]:
    return tuple(p for p in PLANTILLAS if p["codigo_informe"] in PLANTILLAS_ACTIVAS)


def capa_directa() -> CapaSemantica:
    return CapaSemantica(
        metricas={m.codigo: m for m in METRICAS_DIRECTAS},
        dimensiones={d.codigo: d for d in DIMENSIONES_DIRECTAS},
        compatibilidad=derivar_compatibilidad(METRICAS_DIRECTAS, DIMENSIONES_DIRECTAS),
    )
