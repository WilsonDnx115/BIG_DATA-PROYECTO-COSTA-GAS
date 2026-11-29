# Avance de Ingeniería de datos · 28/11/2026

- **Lo entrega:** Wilson Mirano Ríos (Ingeniería de datos)
- **Para:** Frank, Anghelo y Bruno
- **Qué es:** lo hecho hoy, con su evidencia, y lo que necesito de cada uno. Las horas de AWS van
  en UTC, donde ya es el 29.
- **Cuatro niveles** (regla 8): *implementado* (el código existe), *probado* (sus pruebas pasan en
  local), *desplegado* (está en AWS) y *corrido* (se ejecutó con datos reales). Cada fila dice
  hasta cuál llega.

## 1. Lo hecho, en una tabla

| Qué | Nivel | Evidencia |
|---|---|---|
| **Seis páginas de Grafana** (Tabla 4.11), con sus seis consultas corridas y medidas en Athena | corrido (las consultas); las páginas, **sin importar** | [consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md) |
| **Tablero web** `portal/tablero.html`: nueve paneles, filtros de año, mes y rol, refresco automático y bandeja de alertas | probado en local con respuestas simuladas | [tablero_web_prueba_local.md](../evidencias/tablero_web_prueba_local.md) |
| **Portal** `portal/index.html` queda como página de carga, enlazada con el tablero | desplegado (la página estática responde 200) | [portal_403_medido_tras_el_oac.md](../evidencias/portal_403_medido_tras_el_oac.md) |
| **Las nueve vistas de Athena**, `v_revision_ciega` incluida | desplegado | id `5239e226-da01-4983-a4f6-4b58af8c0c03`, US$ 0.00 |
| **Las dos consultas que reescribió Bruno**, medidas de nuevo | corrido | 7 244 B y 1 295 B, con sus QueryExecutionId |
| **Despliegue continuo (W23)**: `cd.yml` publica el código, las doce funciones y el portal, no solo el change set | probado; **sin desplegar**, faltan los secretos | `tests/test_cd_publica.py`, 10 casos |
| **Insumo del acta del EMR** para BR15 | entregado; Bruno ya la pegó como Acta N.º 1 | [actas.md](actas.md) |

**Dos correcciones de fondo** que conviene que conozcan:

- **Las funciones del portal ya no tienen URL públicas.** Se sirven por CloudFront con OAC y
  `AuthType: AWS_IAM` ([ADR 0032](../adr/0032-funciones-del-portal-por-cloudfront-con-oac.md)). El
  portal las llama como `/api/firmar`, `/api/estado`, `/api/kpis` y `/api/revision`: mismo origen,
  sin CORS. Si tocan `portal/` o `src/portal/`, esto les afecta.
- **`cd.yml` no publicaba nada más que la plantilla.** Un despliegue por CD habría dejado las
  Lambdas con el código del commit anterior y el portal con la página vieja. Ahora usa los mismos
  scripts que `deploy.sh`: `infra/scripts/empaquetar_codigo.sh` y `publicar_portal.sh`.

## 2. El 403 del portal: ya no es un misterio, es una lista

Medido desde fuera con `curl`, con el OAC ya desplegado. **La página estática responde 200.** Las
funciones dan 403 por **dos causas distintas**, las dos corregidas y esperando despliegue en el
PR #47:

| Petición | Respuesta |
|---|---|
| sin cuerpo | «requires both the `lambda:InvokeFunctionUrl` **and** `lambda:InvokeFunction` permissions» |
| con cuerpo `{}` | `InvalidSignatureException` |
| con cuerpo **y** su `x-amz-content-sha256` | vuelve al mensaje de los dos permisos |

La tercera fila es la que separa las causas: con el hash del cuerpo **la firma pasa a ser válida**.
CloudFront firma la petición pero no calcula ese hash; lo manda el cliente. `portal/app.js` ya lo
calcula. Y el permiso que faltaba va en su propio recurso, sin `FunctionUrlAuthType`.

**Esto no está cerrado.** Se cierra cuando, ya desplegado, esa petición devuelva **401** —la
función pidiendo el token— y las cuatro tarjetas carguen con una sesión real.

## 3. Lo que necesito de cada uno

### Frank

**Abre tu PR.** Tienes **seis commits sin fusionar** en `dev-frank`, y dos me frenan:

- `ec442e3 fix(glue): guardar S12 en lake_uri del job`
- `1ec4c15 docs(evidencias): medir corrida Gold y calidad de placas`

Si ya corriste Gold, **no quiero repetir la corrida**: ya perdimos US$ 0.062 el 28/11 por correr
dos veces sin avisarnos. Dime qué modos corriste (`entrenar`, `evento`, `operacion`) y cuáles
faltan, y yo corro solo esos.

### Bruno

- Revisa el **PR #47** (las dos causas del 403) y el **#46** (vistas y mediciones), que toca una
  fila de tu guía.
- Fusiona tus tres commits pendientes de `dev-bruno`.
- **`v_revision_ciega` ya está desplegada**: BR19 queda destrabado por mi lado.
- Empuja al titular. Es coordinación y desde ingeniería no llego.

### Anghelo

El **KPI 4** sigue bloqueado: las 287 filas de `fact_unidad_mes` salieron con
`calidad_fuente_bloqueada`. Necesito saber si eso se corrige en Silver o si el KPI se declara no
publicable con su causa. Mientras tanto el panel dice «sin dato», que es lo correcto pero no luce.

### El titular (y es el cuello de botella)

Los cinco puntos de [pedido_al_titular.md](pedido_al_titular.md). Los dos que de verdad frenan:

1. **Grafana Cloud y la clave de `svc-dashboard`.** Las seis páginas están escritas y sus
   consultas medidas; sin la cuenta no hay dónde importarlas y **no hay demostración**.
2. **Los secretos del CD**: `AWS_ROL_DESPLIEGUE`, `COSTAGAS_CORREO1`, la variable
   `PROYECTO_SUFIJO` y el environment `produccion`. Sin eso W23 no cierra.

## 4. Lo que está cerrado y no es pendiente

S8, S11 y el gasto atribuible a una unidad están declarados **no cubiertos**, con la medición que
lo sostiene. Eso es un resultado, no una tarea abierta.

## 5. Costo

Todo lo de hoy sumó **menos de US$ 0.01**: las nueve vistas no escanean datos, las dos consultas
escanearon 8 539 B entre las dos y las peticiones de `curl` no llegaron a ejecutar ninguna función.
El gasto del proyecto sigue muy por debajo del tope de US$ 1; la cifra acumulada la lleva Frank en
`docs/evidencias/costos.md`.
