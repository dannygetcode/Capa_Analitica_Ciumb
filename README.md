# Motor de informes CIUMB

Servicio en Python que convierte una pregunta sobre el Centro de Investigaciones (CIUMB) en un **informe con
cifras verificadas**. Recibe una solicitud en JSON, consulta la base de datos, calcula, dibuja el gráfico y
entrega el informe en HTML, PDF, DOCX, XLSX o CSV.

> **La idea central:** la IA entiende la pregunta y redacta, pero **nunca produce una cifra ni escribe SQL**.
> Si la IA no está disponible, el informe sale igual con un texto de plantilla.

Práctica Empresarial II, Ingeniería de Software, Universidad Manuela Beltrán. Autor: Daniel Barragán.
Supervisor: Ing. Héctor Vargas.

**Contenido:** [Probarlo](#probarlo-en-dos-minutos) · [Cómo funciona](#cómo-funciona) ·
[Modos de datos](#dos-modos-de-datos) · [Arquitectura](#arquitectura) · [API](#usar-la-api) ·
[Seguridad](#seguridad-y-privacidad) · [Límites](#estado-y-límites-conocidos) · [Desarrollo](#desarrollo)

---

## Probarlo en dos minutos

Solo hace falta Python 3.12 y [uv](https://docs.astral.sh/uv/). Sin Docker, sin base de datos y sin credenciales:

```bash
uv sync
uv run python herramientas/demo_directo.py
```

Crea en memoria una base **sintética** con el esquema real del CIUMB, pide siete informes y abre el primero en el
navegador. Los demás quedan en `informes_demo/`.

## Cómo funciona

Alguien pregunta: *«¿Cuántos convenios vigentes tenemos por sector de la empresa?»*. La capa de IA lo traduce a
una **especificación** (`spec`), que solo nombra cosas que el motor conoce:

```json
{
  "esquema": "ciumb.spec/1.0",
  "origen": "prompt",
  "metricas": [{ "id": "convenios_vigentes" }],
  "dimensiones": [{ "id": "sector" }],
  "analisis": { "metodo": "frecuencias" }
}
```

El motor hace el resto:

| Paso | Qué hace | Paquete |
|---|---|---|
| 1. Validar | ¿Existen la métrica y la dimensión? ¿Son compatibles? ¿Identifica personas? | `spec`, `semantica` |
| 2. Consultar | Arma el SQL parametrizado y lo ejecuta en solo lectura | `compilador` |
| 3. Calcular | Suprime grupos de menos de 5 personas, calcula y dibuja | `motor`, `ml`, `graficos` |
| 4. Verificar | Compara cada número del texto de la IA con lo calculado | `contrato`, `validador_cifras` |
| 5. Entregar | Genera los archivos y registra la solicitud | `exportacion`, `trazabilidad` |

Si algo de la solicitud no se puede atender, no adivina: responde con la lista de problemas para repreguntar.

### Cómo lo ve el usuario

El asistente es una **burbuja en la esquina inferior derecha**, disponible en todas las pantallas del sistema. Al
pulsarla se abre el chat sin salir de la página. Es un prototipo en escala de grises: la pantalla y sus
colores los define el equipo de integración, y los datos son sintéticos.

![Asistente abierto sobre el sistema CIUMB](docs/diagramas/05-asistente-abierto.svg)

1. Burbuja que abre y cierra el chat.
2. Pregunta con palabras propias.
3. Cómo se entendió la solicitud, para detectar un error de interpretación de un vistazo.
4. Respuesta: gráfico, cifra principal y advertencias.
5. Origen de las cifras.
6. Descarga del informe completo.

<details>
<summary>Ver la burbuja cerrada</summary>

![Burbuja cerrada](docs/diagramas/04-asistente-cerrado.svg)
</details>

## Dos modos de datos

Se elige con la variable `MODO_DATOS`. Todo lo demás es igual en los dos.

| | `datawarehouse` (por defecto) | `directo` |
|---|---|---|
| De dónde lee | PostgreSQL propio del motor, esquema `ana_` | Base MariaDB del CIUMB (esquema v3.9) |
| Qué necesita correr | PostgreSQL y un ETL nocturno | Solo el motor. **Sin PostgreSQL** |
| Configuración | `.env.example` | `.env.directo.example` |
| Frescura | Del último ETL | Al momento |
| Modelo de datos | El inferido en el diseño | El real |
| Historia | Cortes mensuales | La que guarde el sistema |
| Para qué sirve | Diseño aprobado y sustentación | Operar con el sistema real a bajo costo |

> **¿Por qué aparece PostgreSQL si el CIUMB usa MariaDB?** El sistema del CIUMB usa solo MariaDB. El PostgreSQL es
> una base aparte, propia del motor, que viene del diseño original: guarda una copia preparada para análisis. Para
> conectarse al sistema real se usa el modo `directo`, que no lo necesita.

### Cómo funciona el modo directo

Las tablas reales no tienen la forma que espera el compilador. En vez de copiarlas, cada consulta lleva delante
una cláusula `WITH` que las presenta con esa forma. No se crea nada en la base del CIUMB.

![Tablas reales, tablas virtuales y consulta](docs/diagramas/03-tablas-virtuales.svg)

Qué se puede pedir en este modo, qué quedó sin fuente y cómo conectarlo:
**[docs/integracion_modo_directo.md](docs/integracion_modo_directo.md)**.

## Arquitectura

`api.flujo.procesar` coordina y los demás componentes no se conocen entre sí, salvo el compilador, que depende de
las tablas del modo elegido.

![Componentes del motor](docs/diagramas/01-componentes.svg)

### Recorrido de una solicitud en modo directo

El mensaje 4 decide quién puede pedir qué. Los mensajes 12 a 14 son opcionales: hoy el motor expone el punto de
conexión (`api.flujo.Redactor`), pero el cliente de la capa de IA aún no está conectado.

![Secuencia de una solicitud](docs/diagramas/02-secuencia.svg)

El extracto técnico del diseño, con sus figuras, está en [docs/diseno/00_indice.md](docs/diseno/00_indice.md).

### Decisiones principales

| Decisión | Por qué | Qué cuesta |
|---|---|---|
| La IA produce una `spec`, no SQL | Elimina la inyección y las cifras inventadas | Solo se responde lo que está en la capa semántica |
| Tablas virtuales con `WITH` | El compilador, el motor y el contrato sirven para los dos modos | Cada consulta recalcula; con mucho volumen convendría el datawarehouse |
| Lista blanca de columnas | Una columna sensible no se puede leer ni por error | Una columna nueva exige declararla |
| `rpt_` fuera de la base del CIUMB | El motor nunca necesita permiso de escritura allí | Un archivo SQLite que hay que respaldar |

Todas las decisiones y sus motivos: [docs/decisiones.md](docs/decisiones.md).

## Usar la API

```bash
cp .env.directo.example .env     # con la base MariaDB del CIUMB; completar las variables
uv run --env-file .env uvicorn ciumb_analitica.api.app:app
```

Documentación interactiva en `http://localhost:8000/docs`.

| Ruta | Para qué |
|---|---|
| `GET /salud` | Vida del servicio (sin token) |
| `GET /semantica` | Métricas y dimensiones que se pueden pedir |
| `GET /informes/catalogo` | Plantillas disponibles |
| `POST /informes/personalizado` | Informe desde una especificación |
| `POST /informes` | Informe de una plantilla |
| `GET /informes/{id}/descargar?formato=` | Archivo del informe |

```bash
curl -X POST http://localhost:8000/informes/personalizado \
  -H "Authorization: Bearer $SERVICIO_TOKEN" -H "Content-Type: application/json" \
  -d '{"actor": "Administrador",
       "spec": {"esquema": "ciumb.spec/1.0", "origen": "prompt",
                "metricas": [{"id": "convenios_vigentes"}], "dimensiones": [{"id": "sector"}],
                "analisis": {"metodo": "frecuencias"}}}'
```

### El gráfico en la respuesta

Con `"incluir_grafico": true`, la respuesta trae además la imagen lista para mostrar:

```json
"graficos": [{
  "tipo": "barras",
  "titulo": "Convenios vigentes por sector de la empresa",
  "fuente": "Fuente: sistema del CIUMB, consulta directa.",
  "notas": [],
  "imagen": "data:image/png;base64,iVBORw0KGgo..."
}]
```

`imagen` se usa tal cual: `<img :src="grafico.imagen" :alt="grafico.titulo">`. Esta es la imagen real que devuelve el
motor con datos sintéticos:

<img src="docs/diagramas/06-grafico-api.png" alt="Gráfico devuelto por la API" width="600">

Es opcional porque la imagen es para el usuario: a la capa de IA solo le llega el contrato de datos.

### Respuestas

`actor` solo se usa en modo directo. En modo `datawarehouse` la spec lleva `alcance`.

| Respuesta | Significa |
|---|---|
| `200` con `estado: valida` | El informe, sus cifras y los enlaces de descarga |
| `200` con `estado: corregible` o `fuera_de_alcance` | No se puede atender así; `problemas` dice por qué |
| `401` / `403` | Token inválido / el actor no puede pedir informes |
| `404` | Plantilla o informe inexistente, o sin datos de origen |
| `422` | Falta un campo (por ejemplo, `actor`) |
| `503` | Servicio sin configurar, o PDF no disponible en esta máquina |

## Seguridad y privacidad

1. **Solo lectura.** Cada conexión al MariaDB se abre en `READ ONLY`, con límite de filas y de tiempo. Además se
   pide un usuario que solo tenga permiso `SELECT`.
2. **Sin inyección.** Los identificadores salen de una lista blanca y los valores van parametrizados.
3. **Mínimo de datos.** Nombres, correos, documentos, teléfonos, contraseñas y NIT no se leen.
4. **Solo agregados hacia la IA.** Los grupos de menos de 5 personas se suprimen y un filtro bloquea patrones de
   datos personales.
5. **Acceso explícito.** En modo directo entran Administrador e Investigador; cualquier otro actor recibe 403.
6. **Reproducible.** La misma solicitud sobre el mismo día genera el mismo SQL y la misma huella.

**El motor confía en el `actor` que recibe**, porque no conoce las sesiones del sistema. El token debe quedarse en
el servidor y nunca llegar al navegador.

## Estado y límites conocidos

| Verificación | Resultado |
|---|---|
| Pruebas automáticas | 805 pasan en Linux; en Windows se omite la del PDF (requiere Linux o Docker) |
| Modo directo en MariaDB 10.11 | 89 pruebas pasan (antes de agregar la imagen del gráfico, que no cambia las consultas) |
| Contenedor en modo directo | Informe y PDF por HTTP, con un usuario de solo `SELECT` |
| Consultas sobre el esquema v3.9 original | 265 de 265 se ejecutan (esquema sin datos) |
| Modo datawarehouse | Genera el mismo SQL que antes del modo directo |

Lo que conviene saber antes de usarlo:

- **No se ha probado con los datos reales del CIUMB**, solo con su esquema y datos sintéticos.
- El sistema real **no guarda** facturación, hitos, presupuesto, satisfacción ni facultades: esos informes no
  existen en modo directo. De los diez prompts del diseño, tres tienen fuente (P2, P7 y P8).
- Los convenios se ven **como están hoy**; el sistema no guarda su historia, y el informe lo avisa.
- Con pocos registros, la supresión de grupos pequeños puede dejar informes casi vacíos. Es intencional.
- La capa de IA aún no está conectada, así que el texto sale de una plantilla.

## Desarrollo

```bash
uv run python -m pytest       # todas las pruebas
uv run ruff check .           # estilo
```

<details>
<summary>Pruebas del modo directo contra MariaDB</summary>

```bash
docker run -d --rm --name mariadb_prueba -e MARIADB_ROOT_PASSWORD=prueba -e MARIADB_DATABASE=prueba \
  -p 127.0.0.1:33306:3306 mariadb:10.11
MARIADB_URL_PRUEBA=mariadb+pymysql://root:prueba@127.0.0.1:33306/prueba uv run python -m pytest tests/directo
docker stop mariadb_prueba
```
</details>

<details>
<summary>Modo datawarehouse: base propia del motor en PostgreSQL (opcional)</summary>

```bash
cp .env.example .env                       # completar las variables
docker compose up -d --wait db             # PostgreSQL de desarrollo
uv run python -m datos_sinteticos.generar  # datos sintéticos del modelo inferido
uv run --env-file .env python -m ciumb_analitica.etl --historico 2019-01
uv run --env-file .env python herramientas/demo.py    # los 10 prompts, con el servicio arriba
```

Una sola vez hay que sembrar la capa semántica y habilitar el usuario de lectura: ver
[docs/desarrollo.md](docs/desarrollo.md).
</details>

<details>
<summary>Contenedor (necesario para el PDF)</summary>

```bash
docker build -t ciumb-analitica:dev .
docker run -d -p 8000:8000 --env-file .env ciumb-analitica:dev
```

Dentro del contenedor, `localhost` es el propio contenedor: use `host.docker.internal` en las URL.
</details>

### Dónde tocar

| Para | Archivo |
|---|---|
| Agregar una métrica o dimensión al modo directo | `directo/semilla.py` |
| Leer una columna real nueva o cambiar una regla de negocio | `directo/vistas.py` |
| Cambiar quién puede pedir informes | `directo/roles.py` |
| Cambiar el orden del flujo | `api/flujo.py` |

Todos dentro de `src/ciumb_analitica/`. `tests/` tiene la misma estructura.

### Reparto del trabajo

| Parte | Responsable | Documento de referencia |
|---|---|---|
| Motor de informes (este repositorio) | Daniel Barragán, capa analítica | [docs/desarrollo.md](docs/desarrollo.md) |
| Capa de IA | Práctica de la capa de IA | [docs/interfaz_capa_ia.md](docs/interfaz_capa_ia.md) |
| Integración con el sistema CIUMB | Equipo de mantenimiento del sistema | [docs/integracion_modo_directo.md](docs/integracion_modo_directo.md) |
