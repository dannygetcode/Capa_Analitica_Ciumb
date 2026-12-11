# Conectar el motor a la base real del CIUMB (modo directo)

Para el equipo de integración. El motor no cambia nada en `ciumb-backend` ni en `ciumb-frontend`.

**Solo interviene MariaDB.** Este modo no usa PostgreSQL. Las menciones a PostgreSQL en otros documentos se refieren
a la base propia del motor en el modo `datawarehouse`, que integración no tiene que instalar.

## 1. Qué necesita el motor

| Qué | Quién lo entrega |
|---|---|
| Un usuario de MariaDB con permiso `SELECT` y nada más | Integración |
| Un lugar donde ejecutarse (sección 5) | Integración |
| Un token compartido entre el sistema y el motor | Integración y área analítica |
| Que quien llame al motor envíe el `actor` del usuario que inició sesión | Integración y capa de IA |

Permisos mínimos: el motor solo lee estas 14 tablas.

```sql
CREATE USER 'motor_informes'@'<ip del motor>' IDENTIFIED BY '<clave>';
-- Repetir para cada tabla:
GRANT SELECT ON <base>.project TO 'motor_informes'@'<ip del motor>';
```

`academic_program`, `agreement`, `agreement_academic_program`, `company`, `consultancy`, `consultancy_user`,
`macroproject`, `macroproject_company`, `project`, `project_internship_company`, `project_user`, `research_group`,
`sector`, `user`.

### Variables de entorno

La plantilla es `.env.directo.example`.

| Variable | Valor |
|---|---|
| `MODO_DATOS` | `directo` |
| `DATABASE_URL_FUENTE` | `mariadb+pymysql://USUARIO:CLAVE@SERVIDOR:3306/BASE?charset=utf8mb4` |
| `SERVICIO_TOKEN` | Cadena larga y aleatoria |
| `SAL_SEUDONIMIZACION` | Secreto de 16 caracteres o más; no cambiarlo después |
| `DATABASE_URL_RPT` | Opcional. Por defecto `sqlite:///rpt_motor.db`; debe quedar en un disco persistente |

Instalación del controlador: `uv sync --extra mariadb` (la imagen de Docker ya lo trae).

En contenedor, el archivo de trazabilidad va en un volumen para no perderlo al reiniciar:

```bash
docker run -d -p 8000:8000 --env-file .env -v motor_datos:/app/datos   -e DATABASE_URL_RPT=sqlite:////app/datos/rpt_motor.db ciumb-analitica:dev
```

### Cómo se llama

```http
POST /informes/personalizado
Authorization: Bearer <SERVICIO_TOKEN>
Content-Type: application/json

{ "actor": "Administrador", "spec": { ... }, "formatos": ["html", "pdf"] }
```

`actor` es el valor de `user.actor`, tomado **de la sesión en el servidor**. El motor no puede comprobarlo: si el
navegador pudiera escribirlo, cualquiera sería administrador. Por la misma razón el token no debe salir del servidor.

Las descargas (`GET /informes/{id}/descargar`) solo piden el token. El sistema debe comprobar que el informe es de
quien lo pide antes de entregarlo.

### El asistente en la pantalla

Prototipo en `docs/diagramas/04-asistente-cerrado.svg` y `05-asistente-abierto.svg`: un componente flotante en la
esquina inferior derecha, montado una sola vez en la plantilla general del front. El prototipo va en escala de
grises a propósito: el componente debe usar los colores del sistema.

| Punto | Qué tener en cuenta |
|---|---|
| A quién mostrarlo | Solo a Administrador e Investigador. Ocultarlo no reemplaza el control del servidor |
| A quién llama | El navegador llama al backend, y el backend al motor. El motor no habilita CORS, así que el navegador bloquea la llamada directa |
| Descargas | Los enlaces de `descargas` exigen el token, así que el navegador no los puede abrir. El backend guarda `id_solicitud`, pide `GET /informes/{id}/descargar` y entrega el archivo |
| Gráfico | Pedirlo con `"incluir_grafico": true`. Llega en `graficos[0].imagen`, listo para un `<img>`. La lista viene vacía si no se pudo dibujar. Lo pide el backend y **no se reenvía a la IA**: un gráfico de dispersión muestra registros individuales |
| Espera | El informe se genera durante la petición: hay que mostrar «Calculando» y confirmar el tiempo máximo del hosting |
| Preguntas sin respuesta | Con `corregible` o `fuera_de_alcance`, mostrar `problemas[].mensaje` como respuesta del chat |

## 2. Quién puede pedir informes

| Actor en el sistema | Acceso | Rol en el motor |
|---|---|---|
| Administrador | Sí | `administrador` |
| Investigador | Sí | `directivo` |
| Docente | No (403) | |
| Estudiante | No (403) | |

**Diferencia con el backend:** allá `/api/analytics` es solo para administradores. Aquí el Investigador también ve
los agregados de todo el centro. Se cambia en `src/ciumb_analitica/directo/roles.py`.

## 3. Qué se puede pedir

Las definiciones siguen `docs/api/analitica.md` y `src/Repository/Analytics` del backend, e ignoran lo borrado
(`deleted_at`).

| Métrica | Sale de |
|---|---|
| `practicas`, `practicas_activas`, `practicas_en_prorroga`, `pct_practicas_finalizadas` | `project` de tipo práctica empresarial, por `status` |
| `trabajos_grado`, `trabajos_grado_activos`, `trabajos_grado_en_prorroga` | `project` de tipo trabajo de grado, por `status` |
| `pct_trabajos_con_macroproyecto` | `project.id_macroproject` |
| `macroproyectos`, `valor_macroproyectos` | `macroproject`, `project_value` |
| `pct_macroproyectos_con_proyectos`, `pct_macroproyectos_con_empresas` | `project`, `macroproject_company` |
| `convenios`, `pct_renovacion_automatica` | `agreement`, `auto_renewal` |
| `convenios_vigentes`, `convenios_vencidos`, `dias_para_vencer` | `agreement.status` y `end_date` frente a hoy |
| `convenios_por_vencer` | Vencen en 30 días o menos y no se renuevan solos |
| `convenios_programa` | `agreement_academic_program` |
| `convenios_firmados` | `agreement.signing_date` |
| `consultorias`, `consultorias_sin_validar` | `consultancy.status`, `quality_validated` |
| `duracion_consultoria` | Días entre inicio y fin; solo finalizadas |
| `n_participantes` | `consultancy_user` con usuarios no borrados |
| `empresas` | `company` |

Se agrupan por tiempo, programa, nivel, estado, modalidad, cohorte, empresa, sector, ciudad, tipo o tamaño de
empresa, sede, tipo de convenio o macroproyecto, financiación y grupo de investigación, según la métrica. La lista
exacta está en `GET /semantica`.

### Qué quedó sin fuente

| Del diseño | Por qué no está |
|---|---|
| Facturación | No hay facturas |
| Presupuesto y ejecución | `macroproject` guarda un valor, no lo asignado ni lo ejecutado |
| Hitos y atrasos | No hay hitos |
| Satisfacción | No hay encuestas ni notas |
| Facultad y línea de investigación | No existen como datos |
| Documentos completos de un convenio | El v3.9 no lo registra. El backend ya tiene migraciones posteriores que lo tocan |

Plantillas base: funcionan `INF-EMP-03` e `INF-TRA-05`. Las otras seis responden 404 con el motivo. De los prompts
de la Tabla 22 funcionan P2, P7 y P8; los demás se rechazan con una explicación. `datos_sinteticos/prompts_directo.json`
trae siete prompts nuevos (D1 a D7) sobre lo que sí existe.

## 4. Límites

1. **Los convenios y las empresas son una foto de hoy.** El sistema no guarda cuándo cambió un estado, así que el
   periodo no los filtra. El informe lo avisa.
2. **La fecha de una práctica o trabajo de grado es su semestre**, tomado de `course_year` y del sufijo `-II` de la
   cohorte. Sin sufijo, cuenta en el primer semestre.
3. **Los grupos de menos de 5 personas no se muestran.** Con pocos registros, un informe puede salir casi vacío.
4. **Reproducir un informe viejo usa los datos de ahora.** El SQL y la fecha son los mismos; los datos pueden haber
   cambiado.
5. **Está probado con el esquema v3.9**, no con datos reales. Si una migración renombra una columna de la lista
   blanca, el único archivo por ajustar es `directo/vistas.py`.

## 5. Dónde ejecutarlo

La decisión es del equipo de integración. Lo que se sabe del hosting actual: compartido con cPanel, sin Docker, sin
SSH, sin procesos permanentes y con MariaDB cerrado a conexiones externas. Los costos son **estimaciones sin cotizar**.

| | a) App Python en cPanel | b) Contenedor que se apaga sin uso | c) El backend entrega los datos |
|---|---|---|---|
| Cómo | El motor corre en el mismo hosting | El motor corre fuera y entra a MariaDB por IP autorizada | El motor pide los datos por HTTPS |
| Costo mensual estimado | Cero, si el plan lo incluye | Cero a pocos dólares | Cero en el hosting, más desarrollo |
| A favor | La base queda local y cerrada | PDF funciona; el `Dockerfile` ya existe | No se abre la base |
| En contra | PDF quizá no (faltan bibliotecas de Linux); FastAPI requiere un adaptador ASGI a WSGI | Hay que abrir MariaDB a una IP fija, que suele cobrarse aparte; la primera consulta tarda | Hay que programarlo en los dos lados |
| Por confirmar | ¿Existe «Setup Python App» con Python 3.12? | ¿El hosting permite MySQL remoto? ¿IP fija de salida? | ¿Quién lo construye? |

**Recomendación:** preguntar primero por (a), que es una sola llamada al proveedor. Si no existe, (b). Con (c) el
motor tendría que cambiar, porque hoy solo sabe leer por SQL.
