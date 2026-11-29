# Cronograma del cierre (Fase 6 · implementación del informe)

Proyecto Costa Gas Trujillo · mantiene: Coordinación.

**Fuente del estado:** las casillas de la Fase 6 de [`PLAN.md`](../../PLAN.md). Aquí no se marca nada como hecho: el estado se copia de `PLAN.md`, donde cada `[x]` enlaza el commit fusionado en `main` que lo cumple. «Observación» copia lo que `PLAN.md` dice después del asunto: la verificación, quién lo hizo o qué lo bloquea.

**Corte:** 28/11/2026, después de los PR #45 y #46 (`main` en `d9c9442`) · **avance:** 36 de 96 commits marcados `[x]` en `PLAN.md`.

**Fechas objetivo:** por fase, dentro de la Semana 14 del informe (23/11 - 27/11/2026, hito final y sustentación). Una fase empieza cuando su fase previa entregó lo que la siguiente necesita.

| Fase | Wilson | Frank | Anghelo | Bruno | Fecha objetivo | Estado |
|---|---|---|---|---|---|---|
| 1 · Base | W01-W03 | F01-F04 | A01-A09 | B01-B02 | 26/11/2026 | 10 de 18 |
| 2 · Gold y demostración | W04-W11 | F05-F07 | A10-A13 | B03-B09 | 27/11/2026 | 10 de 22 |
| 3 · Aprendizaje automático | W12-W15 | F08-F17 | A14-A19 | - | 27/11/2026 | 6 de 20 |
| 4 · Controles y operación | W16-W19 | F18 | - | B10-B17 | 27/11/2026 | 5 de 13 |
| 5 · Externos, portal y CD | W20-W23 | - | A20-A22 | B18-B21 | 27/11/2026 | 4 de 11 |
| 6 · Resultados y cierre | W24 | F19-F24 | A23-A24 | B22-B24 | 27/11/2026 | 1 de 12 |

## Detalle por commit

Estado: `hecho` = `[x]` en `PLAN.md`; `abierto` = casilla sin marcar.

### Fase 1 · Base

| Commit | Responsable | Asunto | Fecha objetivo | Estado | Observación |
|---|---|---|---|---|---|
| W01 | Wilson | crear_tablas solo con los DDL vigentes | 26/11/2026 | abierto |  |
| W02 | Wilson | Lambda de ingesta de landing a Bronze | 26/11/2026 | abierto |  |
| W03 | Wilson | funcion de ingesta en el stack | 26/11/2026 | abierto |  |
| F01 | Frank | — | 26/11/2026 | abierto |  |
| F02 | Frank | — | 26/11/2026 | abierto |  |
| F03 | Frank | — | 26/11/2026 | abierto |  |
| F04 | Frank | — | 26/11/2026 | abierto |  |
| A01 | Anghelo | docs: README alineado con el informe v16 | 26/11/2026 | hecho |  |
| A02 | Anghelo | docs: PLAN con us-east-2, Grafana y la fase de implementacion del v16 | 26/11/2026 | hecho |  |
| A03 | Anghelo | docs(adr): 0015 YouTube Data API y 0016 Grafana Cloud | 26/11/2026 | hecho |  |
| A04 | Anghelo | docs(adr): 0017 cola de corridas y 0018 lago op/ | 26/11/2026 | hecho |  |
| A05 | Anghelo | docs(adr): 0019 revisiones, 0020 regla de Gold y 0021 memoria de Lambda | 26/11/2026 | hecho |  |
| A06 | Anghelo | feat(contratos): contrato de gastos con conductor seudonimizado | 26/11/2026 | hecho |  |
| A07 | Anghelo | feat(contratos): contrato de tesoreria con fecha de pago y vencimiento | 26/11/2026 | hecho |  |
| A08 | Anghelo | feat(contratos): produccion diaria, distribuidores y clientes | 26/11/2026 | hecho |  |
| A09 | Anghelo | feat(contratos): BCRP, Facilito y YouTube hacia silver/entorno | 26/11/2026 | abierto | no se hace: lo cubre el W21 de ingenieria de datos, y duplicarlo mantendria dos esquemas de la misma tabla |
| B01 | Bruno | chore(equipo): CODEOWNERS por area, plantilla de PR y flujo de Git | 26/11/2026 | hecho | [`ace192a`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/ace192a) |
| B02 | Bruno | feat(tablero): base del tablero en Grafana con variables comunes | 26/11/2026 | hecho | [`74aa582`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/74aa582) y [`1edbe88`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/1edbe88); las variables las comprueba `tests/test_tablero_paginas.py` |

### Fase 2 · Gold y demostración

| Commit | Responsable | Asunto | Fecha objetivo | Estado | Observación |
|---|---|---|---|---|---|
| W04 | Wilson | esqueleto del job de Gold con MERGE en Iceberg | 27/11/2026 | abierto |  |
| W05 | Wilson | patron MapReduce en Spark SQL hacia gold/mr | 27/11/2026 | abierto |  |
| W06 | Wilson | — | 27/11/2026 | abierto |  |
| W07 | Wilson | — | 27/11/2026 | abierto |  |
| W08 | Wilson | dimensiones del modelo estrella | 27/11/2026 | abierto |  |
| W09 | Wilson | — | 27/11/2026 | abierto |  |
| W10 | Wilson | — | 27/11/2026 | abierto |  |
| W11 | Wilson | — | 27/11/2026 | abierto |  |
| F05 | Frank | — | 27/11/2026 | abierto |  |
| F06 | Frank | — | 27/11/2026 | abierto |  |
| F07 | Frank | — | 27/11/2026 | abierto |  |
| A10 | Anghelo | feat(calidad): tabla calidad_silver desde silver/_control | 27/11/2026 | hecho |  |
| A11 | Anghelo | ci: pytest con PySpark local, cfn-lint y validacion de contratos | 27/11/2026 | hecho |  |
| A12 | Anghelo | test(privacidad): sin nombres, DNI ni RUC de persona natural | 27/11/2026 | hecho |  |
| A13 | Anghelo | test(gold): integridad referencial de hechos contra dimensiones | 27/11/2026 | hecho |  |
| B03 | Bruno | feat(tablero): pagina Resumen con 5 KPI, semaforo y calidad | 27/11/2026 | hecho | [`8190855`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/8190855) y etiquetas del KPI 1 en [`982df11`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/982df11); `resumen.sql` SUCCEEDED en Athena el 28/11 (`c419dcab-540b-46b6-a34e-903ade76cab5`, 7 244 B) ([consultas_tablero_medidas.md](../../docs/evidencias/consultas_tablero_medidas.md), segunda medición) |
| B04 | Bruno | feat(tablero): pagina Balance y unidades | 27/11/2026 | hecho | hecha por Anghelo en [`5ce5981`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/5ce5981); `balance_unidades.sql` SUCCEEDED en Athena el 28/11 ([consultas_tablero_medidas.md](../../docs/evidencias/consultas_tablero_medidas.md)) |
| B05 | Bruno | feat(tablero): pagina Bandeja de alertas | 27/11/2026 | hecho | hecha por Anghelo en [`5ce5981`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/5ce5981); `bandeja.sql` SUCCEEDED en Athena el 28/11 |
| B06 | Bruno | feat(tablero): pagina Mercado | 27/11/2026 | abierto | hecha por Wilson en [`41ec2a9`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/41ec2a9); sin `[x]`: `mercado.sql` no figura entre las consultas medidas |
| B07 | Bruno | feat(tablero): pagina Semaforo de unidades | 27/11/2026 | hecho | hecha por Anghelo en [`5ce5981`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/5ce5981); `semaforo.sql` SUCCEEDED en Athena el 28/11 |
| B08 | Bruno | feat(athena): vista de revision ciega sin puntaje ni probabilidad | 27/11/2026 | hecho | [`dca5324`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/dca5324); desplegada con `crear_tablas --solo vistas` el 28/11 (`5239e226-da01-4983-a4f6-4b58af8c0c03`) ([consultas_tablero_medidas.md](../../docs/evidencias/consultas_tablero_medidas.md), segunda medición) |
| B09 | Bruno | feat(tablero): pagina Revision ciega | 27/11/2026 | hecho | creada por Wilson en [`41ec2a9`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/41ec2a9); sobre `v_revision_ciega` en [`af3d775`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/af3d775); `revision_ciega.sql` SUCCEEDED en Athena el 28/11 (`69b98327-fea8-4c3a-b880-9eb43f34d72e`, 1 295 B) y sin `puntaje`, `probabilidad` ni `grado_evidencia` ([consultas_tablero_medidas.md](../../docs/evidencias/consultas_tablero_medidas.md), segunda medición) |

### Fase 3 · Aprendizaje automático

| Commit | Responsable | Asunto | Fecha objetivo | Estado | Observación |
|---|---|---|---|---|---|
| W12 | Wilson | — | 27/11/2026 | abierto |  |
| W13 | Wilson | registro de modelos S12 con vigente.json | 27/11/2026 | abierto |  |
| W14 | Wilson | — | 27/11/2026 | abierto |  |
| W15 | Wilson | — | 27/11/2026 | abierto |  |
| F08 | Frank | — | 27/11/2026 | abierto |  |
| F09 | Frank | — | 27/11/2026 | abierto |  |
| F10 | Frank | — | 27/11/2026 | abierto |  |
| F11 | Frank | — | 27/11/2026 | abierto |  |
| F12 | Frank | — | 27/11/2026 | abierto |  |
| F13 | Frank | — | 27/11/2026 | abierto |  |
| F14 | Frank | — | 27/11/2026 | abierto |  |
| F15 | Frank | — | 27/11/2026 | abierto |  |
| F16 | Frank | — | 27/11/2026 | abierto |  |
| F17 | Frank | — | 27/11/2026 | abierto |  |
| A14 | Anghelo | feat(calidad): compensacion de pares redigitados para el detector | 27/11/2026 | hecho |  |
| A15 | Anghelo | feat(deriva): PSI con deciles del entrenamiento y minimo de 100 | 27/11/2026 | hecho |  |
| A16 | Anghelo | feat(sim): escenario A calibrado con agregados de 2020 | 27/11/2026 | hecho |  |
| A17 | Anghelo | feat(sim): inyeccion ciega del escenario B con especificacion sellada | 27/11/2026 | hecho |  |
| A18 | Anghelo | feat(sim): validacion del detector con escenarios A y B en lotes | 27/11/2026 | hecho |  |
| A19 | Anghelo | docs(modelos): ficha automatica de cada version del modelo | 27/11/2026 | hecho |  |

### Fase 4 · Controles y operación

| Commit | Responsable | Asunto | Fecha objetivo | Estado | Observación |
|---|---|---|---|---|---|
| W16 | Wilson | — | 27/11/2026 | abierto |  |
| W17 | Wilson | — | 27/11/2026 | abierto |  |
| W18 | Wilson | — | 27/11/2026 | abierto |  |
| W19 | Wilson | — | 27/11/2026 | abierto |  |
| F18 | Frank | — | 27/11/2026 | abierto |  |
| B10 | Bruno | feat(portal): estructura y estilos de la pagina del portal | 27/11/2026 | hecho | [`6822599`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/6822599); la página publicada en CloudFront sirve sus archivos con 200 ([portal_403_url_de_funcion.md](../../docs/evidencias/portal_403_url_de_funcion.md)) |
| B11 | Bruno | feat(portal): inicio de sesion SRP con Cognito | 27/11/2026 | hecho | [`e7a8a52`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/e7a8a52); inicio de sesión y cambio de contraseña obligatorio comprobados en el portal publicado el 28/11 ([portal_403_url_de_funcion.md](../../docs/evidencias/portal_403_url_de_funcion.md)) |
| B12 | Bruno | feat(portal): subida con URL prefirmada y estado por capa | 27/11/2026 | abierto | hecha por Anghelo en [`757a7f2`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/757a7f2); sin `[x]`: las funciones del portal publicado responden 403 y la corrección (ADR 0032) no está desplegada |
| B13 | Bruno | feat(portal): resumen de KPI y formulario de revision | 27/11/2026 | abierto | KPI de Anghelo en [`757a7f2`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/757a7f2); formulario en [`7c9d6de`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/7c9d6de) (`tests/test_portal_revision.py`); sin `[x]`: las funciones del portal publicado responden 403 y la corrección (ADR 0032) no está desplegada |
| B14 | Bruno | docs(guias): guia de uso del portal y del tablero | 27/11/2026 | hecho | [`aaf6d9e`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/aaf6d9e); cada KPI con su responsable de la Tabla 4.10 (`docs/guias/guia_usuario.md`) |
| B15 | Bruno | docs(validacion): protocolo de la validacion documental ciega | 27/11/2026 | hecho | [`9e7982f`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/9e7982f); niveles 1 a 3 alineados con `revision.py` por Frank en [`754ac94`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/754ac94) |
| B16 | Bruno | feat(reportes): seguimiento semanal del KPI 5 | 27/11/2026 | abierto | [`fdfc22a`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/fdfc22a) (`tests/test_kpi5.py`); sin `[x]`: no se corrió en Athena, porque el perfil de gobierno espera la política corregida (`pedido_al_titular.md`, punto 1) |
| B17 | Bruno | feat(controles): plantilla del correo del semaforo diario | 27/11/2026 | hecho | [`2715086`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/2715086); `tests/test_plantilla_semaforo.py` pasa |

### Fase 5 · Externos, portal y CD

| Commit | Responsable | Asunto | Fecha objetivo | Estado | Observación |
|---|---|---|---|---|---|
| W20 | Wilson | — | 27/11/2026 | abierto |  |
| W21 | Wilson | — | 27/11/2026 | abierto |  |
| W22 | Wilson | portal y tablero | 27/11/2026 | abierto | dos paginas: `portal/index.html` carga datos y ve el estado por capa, `portal/tablero.html` muestra los nueve paneles con filtros de anio, mes y rol y refresco automatico, leyendo Gold por la funcion `kpis` (lista cerrada de vistas). Las funciones pasan a servirse por CloudFront con OAC ([ADR 0032](../../docs/adr/0032-funciones-del-portal-por-cloudfront-con-oac.md)), que es la correccion propuesta al 403 medido en [portal_403_url_de_funcion.md](../../docs/evidencias/portal_403_url_de_funcion.md). **Falta desplegar y medirlo**: probado en local con respuestas simuladas ([tablero_web_prueba_local.md](../../docs/evidencias/tablero_web_prueba_local.md)), no en AWS. |
| W23 | Wilson | despliegue continuo con OIDC y aprobacion | 27/11/2026 | abierto | `cd.yml` crea el change set, espera la aprobacion del environment `produccion` y luego **publica las tres cosas**: el zip del codigo, el codigo de las doce funciones y el portal, con los mismos scripts que `deploy.sh` (`infra/scripts/empaquetar_codigo.sh` y `publicar_portal.sh`). **Falta** que el titular cargue `AWS_ROL_DESPLIEGUE`, `COSTAGAS_CORREO1`, la variable `PROYECTO_SUFIJO` y cree el environment ([pedido_al_titular.md](../../docs/coordinacion/pedido_al_titular.md) §4); hasta entonces el flujo corre pruebas y cfn-lint y se detiene sin desplegar. |
| A20 | Anghelo | docs: tecnicas de ingenieria con archivo y linea | 27/11/2026 | hecho |  |
| A21 | Anghelo | docs(evidencias): plan de pruebas del sistema ejecutado | 27/11/2026 | abierto | espera la carga inicial a S3 (W09); el estado de los contratos con sus filas efectivas ya esta en contracts/README.md, medido en local |
| A22 | Anghelo | docs: diccionario de datos de Gold | 27/11/2026 | hecho |  |
| B18 | Bruno | docs(coordinacion): acuerdo de los tres puntos de control con gerencia | 27/11/2026 | hecho | [`efb4614`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/efb4614); la conformidad de la gerencia no está registrada en el documento |
| B19 | Bruno | docs(coordinacion): actas y cronograma del cierre | 27/11/2026 | hecho | [`25a697b`](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/commit/25a697b) |
| B20 | Bruno | test(portal): pruebas del portal publicado | 27/11/2026 | abierto | espera el despliegue de la corrección del 403 (W22) y B13 |
| B21 | Bruno | docs(evidencias): capturas del tablero | 27/11/2026 | abierto | espera B08 y B09 y la conexión de Grafana con Athena |

### Fase 6 · Resultados y cierre

| Commit | Responsable | Asunto | Fecha objetivo | Estado | Observación |
|---|---|---|---|---|---|
| W24 | Wilson | — | 27/11/2026 | abierto |  |
| F19 | Frank | — | 27/11/2026 | abierto |  |
| F20 | Frank | — | 27/11/2026 | abierto |  |
| F21 | Frank | — | 27/11/2026 | abierto |  |
| F22 | Frank | — | 27/11/2026 | abierto |  |
| F23 | Frank | — | 27/11/2026 | abierto |  |
| F24 | Frank | — | 27/11/2026 | abierto |  |
| A23 | Anghelo | docs: bitacora de decisiones y riesgos al cierre | 27/11/2026 | hecho |  |
| A24 | Anghelo | docs(resultados): insumos y cierre de hipotesis para el informe v17 | 27/11/2026 | abierto | espera F24, W21 y el A21 |
| B22 | Bruno | docs(sustentacion): guion de la demostracion | 27/11/2026 | abierto | espera B20 y B21 |
| B23 | Bruno | docs(sustentacion): estructura de la presentacion | 27/11/2026 | abierto | espera F24 y A24 |
| B24 | Bruno | chore(entrega): revision final del repositorio | 27/11/2026 | abierto | espera todo lo anterior |

## Integración

| Rama | Pull request hacia `main` | Revisa |
|---|---|---|
| `dev-bruno` | al cerrar cada bloque de 6 commits | otro integrante |
| `dev-wilson`, `dev-frank`, `dev-anghelo` | al cerrar cada bloque de 6 commits | otro integrante |

Ver [`docs/flujo_git.md`](../flujo_git.md).
