# Auditoría de los commits de Coordinación (BR01-BR24)

- **Fecha:** 2026-11-28
- **Responsable:** Bruno Ordóñez Gonzales (Coordinación)
- **Procedencia:** `git fetch --all --prune` de las 18 ramas remotas; comparación de cada rama con
  `origin/main` (`git rev-list --count origin/main..<rama>`); historial de las carpetas de
  Coordinación (`git log origin/main -- dashboards portal sql/athena/tablero ...`); existencia y
  contenido de cada archivo que entrega un commit BR, en `main` en `f6a304c`; casillas de la
  Fase 6 de [`PLAN.md`](../../PLAN.md); [`README.md`](../../README.md) («Hasta dónde llega»).
  **Ninguna consulta a AWS**: costo US$ 0.00.
- **Qué es:** una revisión del repositorio. No prueba que nada funcione en AWS; distingue lo que
  está en `main` de lo que falta.

## 1. Estado de las ramas

| Rama | Commits que no están en `main` | Último commit |
|---|---|---|
| `dev-frank` | 3 (`76beff5`, `2bda687`, `73dee38`: evidencias de costos e inventario y consultas del detector) | 2026-11-28 |
| `dev-bruno` | 0 (al día con `main` desde esta auditoría) | 2026-11-26 |
| `dev-wilson`, `dev-anghelo` | 0 | 2026-11-28 |
| Otras 14 ramas (`docs/*`, `feat/*`, `wp-*`) | 0 | 2026-10-08 a 2026-11-26 |

Los 3 commits de `dev-frank` solo tocan `docs/evidencias/`, `sql/athena/analisis/` y `tests/`:
ninguno entrega un archivo de Coordinación.

## 2. Estado de cada commit

| ID | Estado | Evidencia |
|---|---|---|
| BR01 | Hecho por Frank | `4ad2543`: `docs/equipo.md` con los roles de las semanas 8-14 (Tabla 4.8d), iguales a los del `README.md` y de `.github/CODEOWNERS` |
| BR02 | Hecho por Frank | `754ac94`: el protocolo usa los niveles 1 a 3 de la Tabla 4.8f, los mismos que valida `src/portal/revision.py` |
| BR03 | **Disponible** | `sql/athena/vistas/v_kpi_1.sql` ya expone `merma_es_supuesto` y `stock_es_supuesto` (4 apariciones); `sql/athena/tablero/resumen.sql` y `01_resumen.json` no las leen (0 apariciones) |
| BR04 | Hecho por Anghelo | `5ce5981`: `02_balance_unidades.json` y `sql/athena/tablero/balance_unidades.sql` |
| BR05 | Hecho por Anghelo | `5ce5981`: `03_bandeja.json` y `sql/athena/tablero/bandeja.sql` |
| BR06 | Hecho por Wilson | `41ec2a9`: `04_mercado.json` y `sql/athena/tablero/mercado.sql` |
| BR07 | Hecho por Anghelo | `5ce5981`: `05_semaforo.json` y `sql/athena/tablero/semaforo.sql` |
| BR08 | **Disponible** | No existe `sql/athena/vistas/v_revision_ciega.sql`; `VISTAS` de `tests/test_vistas_sql.py` no la incluye |
| BR09 | **Disponible como corrección**, después de BR08 | `41ec2a9` creó `06_revision_ciega.json`, pero no usa una vista ciega (sección 3) |
| BR10 | Hecho por Anghelo | `757a7f2`: `portal/panel.js` pide la URL a `firmar`, sube el archivo y repinta el `estado` cada 10 s (`REFRESCO_MS = 10000`), no cada 15 s |
| BR11 | **Disponible en parte** | Los KPI 1 a 5 ya los muestra `portal/panel.js`. El formulario de revisión no existe: ni `portal/index.html` ni ningún JS del portal piden causa, estado o nivel de evidencia |
| BR12 | Espera BR08, BR09 y BR11 (de Coordinación) | No existe `docs/guias/guia_usuario.md` |
| BR13 | **Disponible** | Requería WR10: el job de Gold corrió el 28/11 ([corrida_gold_2026-11-28.md](../evidencias/corrida_gold_2026-11-28.md)). No existe `src/reportes/kpi5.py` |
| BR14 | **Disponible** | No existen `sql/athena/queries/tablero_resumen.sql` ni `tests/test_queries_tablero.py` |
| BR15 | **Disponible con datos de Bruno** | Requería WR20: existe [ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md) y `CLAUDE.md` ya prohíbe EMR. El acta registra una reunión real con Wilson: hacen falta su fecha y sus acuerdos. `actas.md` no tiene ninguna acta registrada |
| BR16 | **Disponible** | No requiere nada. `cronograma_cierre.md` refleja el corte del 26/11 |
| BR17 | Bloqueado | Espera BR11 y el despliegue de la corrección del 403 del portal: la casilla W22 de `PLAN.md` dice que la corrección ([ADR 0032](../adr/0032-funciones-del-portal-por-cloudfront-con-oac.md)) está probada en local y sin desplegar ([portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md)) |
| BR18 | Bloqueado | Espera BR08 y BR09, la conexión de Grafana con Athena que hace el titular y el fin del bloqueo por calidad: las 287 filas de `fact_unidad_mes` salieron con `calidad_fuente_bloqueada` (`README.md`) |
| BR19 | Bloqueado | Espera WR11 (casilla W11 sin marcar en `PLAN.md`), BR13 y la revisión ciega hecha por una persona distinta del autor |
| BR20 | **Disponible** | `seguimiento_bruno.md` refleja el corte del 26/11 y no registra lo que entregaron otros integrantes en las áreas de Coordinación |
| BR21 | Bloqueado | Espera BR17 y BR18 |
| BR22 | Bloqueado | Espera FR24 y AR24 (casillas F24 y A24 sin marcar en `PLAN.md`) |
| BR23 | Bloqueado | Espera BR21 y BR22 |
| BR24 | Bloqueado | Espera todo lo anterior |

### Resumen

| Estado | Cantidad | Commits |
|---|---|---|
| Hecho por otro integrante | 7 | BR01, BR02, BR04, BR05, BR06, BR07, BR10 |
| Disponible | 9 | BR03, BR08, BR11 (formulario), BR13, BR14, BR15 (con datos de la reunión), BR16, BR20, y BR09 como corrección tras BR08 |
| Espera commits de Coordinación | 1 | BR12 |
| Bloqueado por otras áreas o por AWS | 7 | BR17, BR18, BR19, BR21, BR22, BR23, BR24 |

## 3. Hallazgo: la página Revisión ciega no lee una vista ciega

`dashboards/grafana/06_revision_ciega.json` y su consulta
[`sql/athena/tablero/revision_ciega.sql`](../../sql/athena/tablero/revision_ciega.sql) (`41ec2a9`)
cumplen dos condiciones de la Tabla 4.11: no muestran puntaje ni probabilidad, y ordenan las
alertas al azar con `xxhash64` sobre `id_alerta` y el mes. Pero no cumplen el protocolo
([protocolo_ciego.md](../validacion/protocolo_ciego.md)) en tres puntos:

| Punto | Lo que hace la consulta | Lo que exige el protocolo |
|---|---|---|
| Fuente | Lee `costagas_gold.v_alerta` directamente | Una vista ciega, `v_revision_ciega` (BR08) |
| Revisiones anteriores | Muestra `estado_revision`, `nivel_evidencia` y `revisado_en` | En la doble revisión, el segundo revisor no ve la decisión del primero |
| Universo | Todas las alertas del mes | Las alertas sin revisar de la muestra |

**Consecuencia:** una revisión hecha desde esta página no es independiente de la anterior, y la
tasa de acuerdo entre revisores que se calcule con ella no mide nada.

**Corrección:** BR08 crea la vista sin esas columnas y BR09 apunta la página a ella. BR09 solo
lista el JSON, pero la consulta vive también en `sql/athena/tablero/revision_ciega.sql`, escrito
por Wilson; ese archivo cambia en el mismo commit para que no queden dos versiones de la misma
consulta.

## 4. Diferencias menores con el plan

- **Refresco del estado en el portal:** 10 s en `portal/panel.js` frente a 15 s en BR10. No
  bloquea nada; el valor está anunciado en la página.
- **`seguimiento_bruno.md` y `cronograma_cierre.md`:** reflejan el corte del 26/11 y no las
  entregas de BR01, BR02, BR04 a BR07 y BR10 hechas por otros integrantes. Se ponen al día en
  BR20 y BR16.

## 5. Orden recomendado

1. **BR08**, la vista ciega: libera BR09, BR12, BR18 y BR19.
2. **BR09**: la página Revisión ciega apuntada a `v_revision_ciega`.
3. **BR11**: el formulario de revisión, que libera BR12 y BR17.
4. **BR03**, **BR14**, **BR13**, **BR16** y **BR20**: no dependen de ningún otro integrante.
5. **BR15**: con la fecha y los acuerdos de la reunión con Wilson sobre el ADR 0029.

## 6. Cómo repetir esta auditoría

```powershell
git fetch --all --prune
git branch -r | ForEach-Object { $b = $_.Trim(); "$b $(git rev-list --count origin/main..$b)" }
git log --format='%h %an %ad %s' --date=short origin/main -- dashboards portal sql/athena/tablero src/reportes docs/coordinacion docs/validacion docs/sustentacion docs/entrega
Select-String -Path sql/athena/tablero/resumen.sql, sql/athena/vistas/v_kpi_1.sql -Pattern 'merma_es_supuesto|stock_es_supuesto'
Test-Path sql/athena/vistas/v_revision_ciega.sql, src/reportes/kpi5.py, sql/athena/queries/tablero_resumen.sql, docs/guias/guia_usuario.md
```
