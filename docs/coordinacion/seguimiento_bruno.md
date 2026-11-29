# Seguimiento de los commits de Coordinación (BR01-BR24)

Coordinación, tablero y validación ciega · rama `dev-bruno` · cada bloque de 6 commits entra a
`main` por pull request que revisa otro integrante.

**Última actualización:** 28/11/2026 · `main` en `f6a304c` · `dev-bruno` al día con `main`.

Este archivo se actualiza en el mismo cambio que cada commit. Cada estado lleva su fecha:

- **integrado:** el commit está fusionado en `main` (fecha del commit y su hash);
- **implementado en `dev-bruno`:** el cambio y sus pruebas están en la rama de trabajo, todavía
  sin commit o sin pull request (fecha de la implementación);
- **hecho por otro integrante:** lo entregó otra área en `main` (fecha y hash de su commit);
- **bloqueado:** espera la entrega que se indica, con la fecha en que se identificó el bloqueo.

Los commits de la primera versión del plan (B01-B24, 26/11/2026) quedan en el registro de cambios.
La correspondencia con `PLAN.md` está en [cronograma_cierre.md](cronograma_cierre.md).

## Resumen al 28/11/2026

| Estado | Commits |
|---|---|
| Hecho por otro integrante | BR01, BR02, BR04, BR05, BR06, BR07, BR10 |
| Implementado en `dev-bruno` el 28/11/2026 | BR03, BR08, BR09, BR11, BR13, BR14, BR16, BR20 |
| Espera datos de Coordinación | BR15 (fecha y acuerdos de la reunión con Wilson sobre el ADR 0029) |
| Bloqueado | BR12, BR17, BR18, BR19, BR21, BR22, BR23, BR24 |

## Estado por commit

| ID | Asunto | Estado | Fecha | Commit o evidencia | Prueba |
|---|---|---|---|---|---|
| BR01 | Roles de la Semana 8 | hecho por Frank | 28/11/2026 | `4ad2543` (`docs/equipo.md`) | coincide con `README.md` y `.github/CODEOWNERS` |
| BR02 | Niveles de evidencia alineados con `revision.py` | hecho por Frank | 28/11/2026 | `754ac94` | el protocolo usa 1 a 3 (Tabla 4.8f), como `revision.py` |
| BR03 | Etiquetas de referencia en el KPI 1 | implementado en `dev-bruno` | 28/11/2026 | `resumen.sql` lee `merma_es_supuesto` y `stock_es_supuesto`; paneles 11 y 12 en `01_resumen.json` | `tests/test_tablero_paginas.py` y `tests/test_vistas_sql.py` pasan; sin corrida en Athena |
| BR04 | Página Balance y unidades | hecho por Anghelo | 28/11/2026 | `5ce5981` | `balance_unidades.sql` SUCCEEDED en Athena ([consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md)) |
| BR05 | Página Bandeja de alertas | hecho por Anghelo | 28/11/2026 | `5ce5981` | `bandeja.sql` SUCCEEDED en Athena |
| BR06 | Página Mercado | hecho por Wilson | 28/11/2026 | `41ec2a9` | `mercado.sql` no figura entre las consultas medidas |
| BR07 | Página Semáforo de unidades | hecho por Anghelo | 28/11/2026 | `5ce5981` | `semaforo.sql` SUCCEEDED en Athena |
| BR08 | Vista `v_revision_ciega` | implementado en `dev-bruno` | 28/11/2026 | `sql/athena/vistas/v_revision_ciega.sql`; `VISTAS` de `tests/test_vistas_sql.py` | 3 pruebas nuevas: no expone puntaje, probabilidad, grado ni revisiones previas; solo pendientes sin S8 |
| BR09 | Página Revisión ciega sobre `v_revision_ciega` | implementado en `dev-bruno` | 28/11/2026 | `06_revision_ciega.json` y `sql/athena/tablero/revision_ciega.sql`; enlace por alerta al portal | `tests/test_tablero_paginas.py` pasa; sin importación en Grafana |
| BR10 | Subida y estado por capa | hecho por Anghelo | 28/11/2026 | `757a7f2` (`portal/panel.js`) | `tests/test_portal_pagina.py`; refresca cada 10 s |
| BR11 | KPI y formulario de revisión | implementado en `dev-bruno` | 28/11/2026 | formulario en `portal/index.html`, validación en `portal/app.js`; KPI de `757a7f2` | `tests/test_portal_revision.py`: 21 casos, ejecuta la validación en node |
| BR12 | Guía de uso | bloqueado | 28/11/2026 | espera que BR08, BR09 y BR11 entren a `main` | — |
| BR13 | Seguimiento semanal del KPI 5 | implementado en `dev-bruno` | 28/11/2026 | `src/reportes/kpi5.py` | `tests/test_kpi5.py`: 10 casos con Athena simulado; sin corrida real |
| BR14 | Consultas del tablero conciliadas con Python | implementado en `dev-bruno` | 28/11/2026 | `sql/athena/queries/tablero_resumen.sql` | `tests/test_queries_tablero.py`: SQL (SQLite) y pandas dan lo mismo; fórmulas idénticas a `resumen.sql` |
| BR15 | Acta de la decisión de EMR | espera datos de Coordinación | 28/11/2026 | el [ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md) existe; falta la reunión real que el acta registra | — |
| BR16 | Cronograma con el avance real | implementado en `dev-bruno` | 28/11/2026 | `cronograma_cierre.md` regenerado; 11 casillas B con `[x]` en `PLAN.md`, cada una con su commit | cada enlace relativo resuelve a un archivo que existe |
| BR17 | Pruebas del portal publicado | bloqueado | 28/11/2026 | espera el despliegue de la corrección del 403 (ADR 0032, W22) y BR11 en `main` | — |
| BR18 | Capturas del tablero con datos reales | bloqueado | 28/11/2026 | espera BR08 y BR09 en `main`, la conexión de Grafana con Athena (titular) y el fin del bloqueo por calidad de `fact_unidad_mes` | — |
| BR19 | Primera semana de revisión ciega | bloqueado | 28/11/2026 | espera WR11 y BR13 en `main`, y la revisión hecha por una persona distinta del autor | — |
| BR20 | Seguimiento al día | implementado en `dev-bruno` | 28/11/2026 | este archivo | cada estado lleva fecha |
| BR21 | Guion de la demostración | bloqueado | 28/11/2026 | espera BR17 y BR18 | — |
| BR22 | Estructura de la presentación | bloqueado | 28/11/2026 | espera FR24 y AR24 | — |
| BR23 | Acta de cierre | bloqueado | 28/11/2026 | espera BR21 y BR22 | — |
| BR24 | Revisión final del repositorio | bloqueado | 28/11/2026 | espera todo lo anterior | — |

## Entregas entre integrantes

| Fecha | De | Para | Entrega | Commit o evidencia |
|---|---|---|---|---|
| 28/11/2026 | Frank | Coordinación | Roles de la Semana 8 (BR01) | `4ad2543` |
| 28/11/2026 | Frank | Coordinación | Protocolo con niveles 1 a 3 (BR02) | `754ac94` |
| 28/11/2026 | Anghelo | Coordinación | Páginas Balance, Bandeja y Semáforo (BR04, BR05, BR07) | `5ce5981` |
| 28/11/2026 | Anghelo | Coordinación | Subida, estado por capa y resumen de KPI en el portal (BR10) | `757a7f2` |
| 28/11/2026 | Wilson | Coordinación | Seis páginas del tablero, incluida Mercado (BR06) | `41ec2a9` |
| 28/11/2026 | Wilson | Todo el equipo | Corrida de Gold que libera WR10 | [corrida_gold_2026-11-28.md](../evidencias/corrida_gold_2026-11-28.md) |
| 28/11/2026 | Coordinación | Wilson | Despliegue de `v_revision_ciega` con `crear_tablas --solo vistas`, cuando BR08 entre a `main` | `sql/athena/vistas/v_revision_ciega.sql` |
| 28/11/2026 | Coordinación | Wilson | Despliegue de la corrección del 403 del portal (ADR 0032), que libera BR17 | [portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md) |
| 28/11/2026 | Coordinación | Titular | Conexión de Grafana con Athena (clave de `svc-dashboard`), que libera BR18 | `docs/guias/Guia_Equipo_Avisos_y_Grafana.md` |

## Avisos

- **Credenciales de AWS:** el 28/11/2026 los perfiles locales `bordonez` y `default` tenían el token
  vencido y no existe el perfil `costagas`; por eso ninguna consulta de BR03, BR09, BR13 ni BR14 se
  corrió en Athena. Una clave de acceso compartida en una conversación se rota antes de volver a usarla.
- **`resumen.sql` cambió en BR03:** la medición del 28/11 en Athena corresponde a la versión anterior;
  la nueva se mide de nuevo antes de marcar B03 en `PLAN.md`.

## Registro de cambios

| Fecha | Commit | Cambio |
|---|---|---|
| 26/11/2026 | `ace192a` | B01 · CODEOWNERS, plantilla de PR y `docs/flujo_git.md` |
| 26/11/2026 | `74aa582` | B02 · README de Grafana y `_variables.json` |
| 26/11/2026 | `1edbe88` | Fix de B02 · variable `producto` según `dim_producto`; «All» como `__all` |
| 26/11/2026 | `8190855` | B03 · página Resumen y `sql/athena/tablero/resumen.sql` |
| 26/11/2026 | `6822599` | B10 · `portal/index.html` y `portal/estilos.css` |
| 26/11/2026 | `e7a8a52` | B11 · `portal/app.js` con inicio de sesión SRP |
| 26/11/2026 | `9e7982f` | B15 · `docs/validacion/protocolo_ciego.md` |
| 26/11/2026 | `2715086` | B17 · plantilla del semáforo y sus pruebas |
| 26/11/2026 | `efb4614` | B18 · `docs/coordinacion/puntos_de_control.md` |
| 26/11/2026 | `25a697b` | B19 · actas y cronograma del cierre |
| 26/11/2026 | `21e5f61` | Seguimiento de los commits de Coordinación |
| 28/11/2026 | sin commit | Auditoría de BR01-BR24 (`auditoria_commits_bruno_2026-11-28.md`) |
| 28/11/2026 | sin commit | BR03, BR08, BR09, BR11, BR13, BR14, BR16 y BR20 implementados en `dev-bruno` |
