# Seguimiento de los commits de Coordinación (BR01-BR24)

Coordinación, tablero y validación ciega · rama `dev-bruno` · cada bloque de 6 commits entra a
`main` por pull request que revisa otro integrante.

**Última actualización:** 28/11/2026, después de los PR #45 y #46 · `main` en `d9c9442` · `dev-bruno` al día con `main`.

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
| Integrado en `main` el 28/11/2026 (PR #42, `854fa1f`, fusionado por Frank) | BR03, BR08, BR09, BR11, BR13, BR14, BR16, BR20 |
| Integrado en `main` el 28/11/2026 (PR #45, `8e10557`) | BR12, BR15 |
| Medido en Athena el 28/11/2026 por Wilson | BR03 (`resumen.sql`), BR08 (vista desplegada), BR09 (`revision_ciega.sql`) |
| Bloqueado | BR17, BR18, BR19, BR21, BR22, BR23, BR24 |

## Estado por commit

| ID | Asunto | Estado | Fecha | Commit o evidencia | Prueba |
|---|---|---|---|---|---|
| BR01 | Roles de la Semana 8 | hecho por Frank | 28/11/2026 | `4ad2543` (`docs/equipo.md`) | coincide con `README.md` y `.github/CODEOWNERS` |
| BR02 | Niveles de evidencia alineados con `revision.py` | hecho por Frank | 28/11/2026 | `754ac94` | el protocolo usa 1 a 3 (Tabla 4.8f), como `revision.py` |
| BR03 | Etiquetas de referencia en el KPI 1 | integrado (PR #42) | 28/11/2026 | `resumen.sql` lee `merma_es_supuesto` y `stock_es_supuesto`; paneles 11 y 12 en `01_resumen.json` | `resumen.sql` SUCCEEDED en Athena (`c419dcab-540b-46b6-a34e-903ade76cab5`, 7 244 B) [consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md) |
| BR04 | Página Balance y unidades | hecho por Anghelo | 28/11/2026 | `5ce5981` | `balance_unidades.sql` SUCCEEDED en Athena ([consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md)) |
| BR05 | Página Bandeja de alertas | hecho por Anghelo | 28/11/2026 | `5ce5981` | `bandeja.sql` SUCCEEDED en Athena |
| BR06 | Página Mercado | hecho por Wilson | 28/11/2026 | `41ec2a9` | `mercado.sql` no figura entre las consultas medidas |
| BR07 | Página Semáforo de unidades | hecho por Anghelo | 28/11/2026 | `5ce5981` | `semaforo.sql` SUCCEEDED en Athena |
| BR08 | Vista `v_revision_ciega` | integrado (PR #42) | 28/11/2026 | `sql/athena/vistas/v_revision_ciega.sql`; `VISTAS` de `tests/test_vistas_sql.py` | desplegada con `crear_tablas --solo vistas` (`5239e226-da01-4983-a4f6-4b58af8c0c03`) |
| BR09 | Página Revisión ciega sobre `v_revision_ciega` | integrado (PR #42) | 28/11/2026 | `06_revision_ciega.json` y `sql/athena/tablero/revision_ciega.sql`; enlace por alerta al portal | `revision_ciega.sql` SUCCEEDED en Athena (`69b98327-fea8-4c3a-b880-9eb43f34d72e`, 1 295 B), sin puntaje, probabilidad ni grado [consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md); sin importación en Grafana |
| BR10 | Subida y estado por capa | hecho por Anghelo | 28/11/2026 | `757a7f2` (`portal/panel.js`) | `tests/test_portal_pagina.py`; refresca cada 10 s |
| BR11 | KPI y formulario de revisión | integrado (PR #42) | 28/11/2026 | formulario en `portal/index.html`, validación en `portal/app.js`; KPI de `757a7f2` | `tests/test_portal_revision.py`: 21 casos, ejecuta la validación en node |
| BR12 | Guía de uso | integrado (PR #45, `aaf6d9e`) | 28/11/2026 | `docs/guias/guia_usuario.md`: por usuario (gerencia, operaciones, administración, control interno), cada KPI con su responsable de la Tabla 4.10 y el estado del sistema al 28/11 | cada enlace resuelve; cada umbral existe en `config.py` |
| BR13 | Seguimiento semanal del KPI 5 | integrado (PR #42) | 28/11/2026 | `src/reportes/kpi5.py` | `tests/test_kpi5.py`: 10 casos con Athena simulado; sin corrida real |
| BR14 | Consultas del tablero conciliadas con Python | integrado (PR #42) | 28/11/2026 | `sql/athena/queries/tablero_resumen.sql` | `tests/test_queries_tablero.py`: SQL (SQLite) y pandas dan lo mismo; fórmulas idénticas a `resumen.sql` |
| BR15 | Acta de la decisión de EMR | integrado (PR #45) | 28/11/2026 | `65e9f1d`: Acta N.º 1 en `actas.md`, con el material de Wilson (PR #43) y el [ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md) | `tests/test_sin_pendientes.py` pasa |
| BR16 | Cronograma con el avance real | integrado (PR #42) | 28/11/2026 | `cronograma_cierre.md` regenerado; 11 casillas B con `[x]` en `PLAN.md`, cada una con su commit | cada enlace relativo resuelve a un archivo que existe |
| BR17 | Pruebas del portal publicado | bloqueado | 28/11/2026 | espera el despliegue de la corrección del 403 (ADR 0032, W22) y BR11 en `main` | — |
| BR18 | Capturas del tablero con datos reales | bloqueado | 28/11/2026 | espera BR08 y BR09 en `main`, la conexión de Grafana con Athena (titular) y el fin del bloqueo por calidad de `fact_unidad_mes` | — |
| BR19 | Primera semana de revisión ciega | bloqueado | 28/11/2026 | espera WR11 y BR13 en `main`, y la revisión hecha por una persona distinta del autor | — |
| BR20 | Seguimiento al día | integrado (PR #42) | 28/11/2026 | este archivo | cada estado lleva fecha |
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
| 28/11/2026 | Coordinación | Wilson | Despliegue de `v_revision_ciega` con `crear_tablas --solo vistas` | **entregado el 28/11/2026**: las nueve vistas en SUCCEEDED ([consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md), `cc39e61`) |
| 28/11/2026 | Wilson | Coordinación | Segunda medición de `resumen.sql` y `revision_ciega.sql`, las dos en SUCCEEDED | `cc39e61` |
| 28/11/2026 | Wilson | Coordinación | Material del acta de la decisión sobre EMR (BR15) | PR #43, `docs/coordinacion/insumo_acta_emr.md` |
| 28/11/2026 | Coordinación | Wilson | Política de confianza de `costagas-github-deploy`: aceptar `repo:…:environment:produccion` además de `ref:refs/heads/main`; el job «Ejecutar el change set y publicar» del run 46215820132 falló por eso | `infra/cloudformation/stack.yaml`, alrededor de la línea 786 |
| 28/11/2026 | Coordinación | Wilson | Despliegue de la corrección del 403 del portal (ADR 0032), que libera BR17 | [portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md) |
| 28/11/2026 | Coordinación | Titular | Conexión de Grafana con Athena (clave de `svc-dashboard`), que libera BR18 | `docs/guias/Guia_Equipo_Avisos_y_Grafana.md` |

## Avisos

- **Credenciales de AWS:** el perfil `costagas` (usuario `bruno.ordonez`, gobierno, `us-east-2`) quedó
  configurado el 28/11/2026 y responde a `aws sts get-caller-identity`. Su clave se compartió en una
  conversación: se rota en cuanto se pueda.
- **Despliegue continuo:** el run 46215820132 de `cd` en `main` (`854fa1f`) falló en «Ejecutar el
  change set y publicar» con `Not authorized to perform sts:AssumeRoleWithWebIdentity`. El job usa
  `environment: produccion` y el rol solo confía en `ref:refs/heads/main`. No lo causa el PR #42: su
  CI pasó en el mismo commit.
- **`resumen.sql` y `revision_ciega.sql` ya están medidas** en su versión actual (segunda medición del
  28/11/2026, `cc39e61`); B03, B08 y B09 pasan a `[x]` en `PLAN.md`.
- **Corridas propias en Athena:** `src/reportes/kpi5.py` (BR13) y `tablero_resumen.sql` (BR14) esperan
  que el titular aplique la política de gobierno corregida (`pedido_al_titular.md`, punto 1).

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
| 28/11/2026 | `15950c3` | Auditoría de BR01-BR24 (`auditoria_commits_bruno_2026-11-28.md`) |
| 28/11/2026 | `dca5324` … `ac7d18a` | BR03, BR08, BR09, BR11, BR13, BR14, BR16 y BR20, más dos auditorías; integrados con el PR #42 (`854fa1f`) |
| 28/11/2026 | `65e9f1d` | BR15 · Acta N.º 1 en `actas.md` |
| 28/11/2026 | `8f4acfd` | Seguimiento tras el PR #42 |
| 28/11/2026 | `aaf6d9e` | BR12 · `docs/guias/guia_usuario.md` |
| 28/11/2026 | `0c6b9ae` | Seguimiento con BR12 |
| 28/11/2026 | sin commit | Enlace al ADR 0027 corregido en `02_balance_unidades.json`; B03, B08, B09 y B14 con `[x]` en `PLAN.md` |
