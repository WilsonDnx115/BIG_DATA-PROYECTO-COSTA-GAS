# Auditoría de Coordinación: lo hecho y lo que falta (28/11/2026)

- **Fecha:** 2026-11-28
- **Responsable:** Bruno Ordóñez Gonzales (Coordinación)
- **Procedencia:** `git fetch --all --prune`; `git log origin/main..origin/dev-bruno`;
  `git merge-tree` de `dev-bruno` contra `dev-wilson` y `dev-frank`; existencia y contenido de cada
  archivo de los commits BR; `python -m pytest -q` en `dev-bruno`; casillas de la Fase 6 de
  [`PLAN.md`](../../PLAN.md). **Ninguna consulta a AWS**: costo US$ 0.00.
- **Complementa** la [auditoría de la mañana](auditoria_commits_bruno_2026-11-28.md), que listó qué
  commits estaban disponibles. Esta registra qué se hizo después y qué queda.
- **Cuatro niveles distintos** (regla 8 del equipo): *implementado* (el código existe), *probado*
  (sus pruebas pasan en local), *desplegado* (está en AWS) y *corrido* (se ejecutó con datos reales).
  Cada fila dice hasta cuál llega.

## 1. Estado de las ramas

| Rama | Commits fuera de `main` | Estado | Choque con `dev-bruno` |
|---|---|---|---|
| `dev-bruno` | 9 (`dca5324` a `15950c3`), subidos a `origin` | **sin pull request** | — |
| `dev-wilson` | 1 (`0a1d090`, despliegue continuo); toca `PLAN.md` y `docs/coordinacion/pedido_al_titular.md` | sin fusionar | ninguno (`git merge-tree` limpio) |
| `dev-frank` | 3 (`76beff5`, `2bda687`, `73dee38`: costos, inventario y consultas del detector) | sin fusionar | ninguno |
| `dev-anghelo` | 0 | al día | — |

`main` está en `f6a304c`. `dev-bruno` tiene todo `main` y no le falta ningún commit.

## 2. Cambios realizados

### 2.1 Primera versión del plan (26/11/2026), integrados en `main`

| Commit | Qué | Nivel alcanzado |
|---|---|---|
| `ace192a` | CODEOWNERS, plantilla de PR y `docs/flujo_git.md` | implementado |
| `74aa582`, `1edbe88` | Base del tablero en Grafana y variables comunes | probado (`tests/test_tablero_paginas.py`) |
| `8190855` | Página Resumen y `resumen.sql` | probado; en Athena **falló** el 28/11 por la forma de `calidad_silver` y Wilson lo corrigió ([consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md)) |
| `6822599` | Estructura y estilos del portal | desplegado: los archivos estáticos responden 200 en CloudFront ([portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md)) |
| `e7a8a52` | Inicio de sesión SRP con Cognito | corrido: sesión y cambio de contraseña obligatorio comprobados en el portal publicado |
| `9e7982f` | Protocolo de la validación ciega | implementado; Frank lo alineó con `revision.py` en `754ac94` |
| `2715086` | Plantilla del correo del semáforo | probado (`tests/test_plantilla_semaforo.py`, 16 casos) |
| `efb4614` | Acuerdo de los tres puntos de control | implementado; la conformidad de la gerencia no está registrada |
| `25a697b` | Actas y cronograma del cierre | implementado |
| `21e5f61` | Seguimiento de Coordinación | implementado |

### 2.2 Segunda versión del plan (28/11/2026), en `dev-bruno` sin fusionar

| Commit | ID | Qué | Nivel alcanzado |
|---|---|---|---|
| `dca5324` | BR08 | Vista `v_revision_ciega`: solo pendientes, sin S8, sin puntaje, probabilidad, grado ni revisiones previas; orden aleatorio por semana ISO | probado (3 pruebas nuevas en `tests/test_vistas_sql.py`); **no desplegado** |
| `af3d775` | BR09 | Página Revisión ciega sobre `v_revision_ciega`, con enlace al formulario del portal (`portal_url`) | probado (`tests/test_tablero_paginas.py`); no importado en Grafana |
| `982df11` | BR03 | Etiquetas del KPI 1: «referencia de mercado: 0.5 % (ADR 0027)» y «stock sin medición física» desde `v_kpi_1` | probado; **no corrido en Athena** |
| `7c9d6de` | BR11 | Formulario de revisión: 6 causas, confirmada o descartada, nivel 1 a 3; «sustracción» solo en nivel 3; abre `#revision/<id>` | probado (`tests/test_portal_revision.py`, 21 casos, ejecuta la validación en node); no desplegado |
| `1203792` | BR14 | `sql/athena/queries/tablero_resumen.sql`: los 5 KPI como cociente de sumas, conciliados con pandas | probado (`tests/test_queries_tablero.py`, 5 casos, en SQLite); no corrido en Athena |
| `fdfc22a` | BR13 | `src/reportes/kpi5.py`: KPI 5 semanal desde `v_kpi_5` con tendencia de 12 meses | probado (`tests/test_kpi5.py`, 10 casos con Athena simulado); **no corrido** |
| `fd637c6` | BR16 | 11 casillas B con `[x]` en `PLAN.md`, cada una con su commit; cronograma regenerado (32 de 96) | implementado; cada enlace relativo resuelve |
| `d71f839` | BR20 | Seguimiento con fecha en cada estado y tabla de entregas entre integrantes | implementado |
| `15950c3` | — | Auditoría de los commits disponibles | implementado |

**Pruebas:** la suite completa en `dev-bruno` dio 848 pasadas, 133 omitidas y 0 fallidas el
28/11/2026 (las omitidas requieren PySpark).

**Archivos fuera de la lista de su commit**, con su motivo:

| Archivo | Commit | Motivo |
|---|---|---|
| `sql/athena/tablero/revision_ciega.sql` | BR09 | `tests/test_tablero_paginas.py` exige que el JSON copie su `.sql`; la carpeta es de Coordinación |
| `portal/estilos.css` | BR11 | sin estilo, los botones de opción del estado ocupaban todo el ancho |
| `tests/test_portal_revision.py` | BR11 | `CLAUDE.md`: toda función nueva lleva pruebas |
| `src/reportes/__init__.py` | BR13 | paquete Python del módulo, como los demás de `src/` |

## 3. Cobertura de BR01-BR24

| ID | Estado | Quién | Commit |
|---|---|---|---|
| BR01 | hecho, en `main` | Frank | `4ad2543` |
| BR02 | hecho, en `main` | Frank | `754ac94` |
| BR03 | hecho, en `dev-bruno` | Bruno | `982df11` |
| BR04 | hecho, en `main` | Anghelo | `5ce5981` |
| BR05 | hecho, en `main` | Anghelo | `5ce5981` |
| BR06 | hecho, en `main` | Wilson | `41ec2a9` |
| BR07 | hecho, en `main` | Anghelo | `5ce5981` |
| BR08 | hecho, en `dev-bruno` | Bruno | `dca5324` |
| BR09 | hecho, en `dev-bruno` (corrige la página de Wilson) | Bruno | `af3d775` |
| BR10 | hecho, en `main` | Anghelo | `757a7f2` |
| BR11 | hecho, en `dev-bruno` | Bruno (KPI: Anghelo) | `7c9d6de` |
| BR12 | falta | Bruno | — |
| BR13 | hecho, en `dev-bruno` | Bruno | `fdfc22a` |
| BR14 | hecho, en `dev-bruno` | Bruno | `1203792` |
| BR15 | falta | Bruno, con Wilson | — |
| BR16 | hecho, en `dev-bruno` | Bruno | `fd637c6` |
| BR17 | falta | Bruno | — |
| BR18 | falta | Bruno | — |
| BR19 | falta | Bruno y un segundo revisor | — |
| BR20 | hecho, en `dev-bruno` | Bruno | `d71f839` |
| BR21 | falta | Bruno | — |
| BR22 | falta | Bruno | — |
| BR23 | falta | los cuatro | — |
| BR24 | falta | Bruno | — |

**Resumen:** 15 de 24 hechos: 7 en `main`, entregados por otros integrantes (BR01, BR02, BR04,
BR05, BR06, BR07 y BR10), y 8 de Coordinación en `dev-bruno` (BR03, BR08, BR09, BR11, BR13, BR14,
BR16 y BR20). Faltan 9: BR12, BR15, BR17, BR18, BR19, BR21, BR22, BR23 y BR24.

## 4. Lo que falta

| ID | Qué falta | Lo bloquea | Quién lo destraba | Costo en AWS |
|---|---|---|---|---|
| — | **Pull request de `dev-bruno` hacia `main`** con los 9 commits | nada | Bruno lo abre; lo revisa otro integrante | US$ 0 |
| BR15 | Acta de la decisión sobre EMR (ADR 0029) | la fecha y los acuerdos de la reunión real con Wilson | Bruno | US$ 0 |
| BR12 | Guía de uso del portal y del tablero, por usuario y con el responsable de cada KPI (Tabla 4.10) | que BR08, BR09 y BR11 entren a `main` | el pull request de arriba | US$ 0 |
| BR17 | Pruebas del portal publicado con una captura por paso | el 403 de las funciones: la corrección (ADR 0032) está probada en local y sin desplegar; `cd.yml` (W23) espera los secretos del titular ([pedido_al_titular.md](pedido_al_titular.md), §4, en `dev-wilson`) | Wilson y el titular | US$ 0 |
| BR18 | Seis capturas del tablero con datos reales | BR08 y BR09 en `main`; la conexión de Grafana con Athena (clave de `svc-dashboard`, titular); el bloqueo por calidad de `fact_unidad_mes` (`calidad_fuente_bloqueada` en las 287 filas, `README.md`) | titular y Anghelo (calidad) | US$ 0 |
| BR19 | Primera semana de revisión ciega: top 20 y 10 aleatorias, KPI 5, tasa base y acuerdo entre revisores | WR11 (casilla W11 abierta en `PLAN.md`); BR13 en `main`; `v_revision_ciega` desplegada; una persona distinta del autor del modelo | Wilson y el segundo revisor | menos de US$ 0.01 |
| BR21 | Guion de la demostración | BR17 y BR18 | — | una corrida, ≈ US$ 0.044 |
| BR22 | Estructura de la presentación | FR24 y AR24 (casillas F24 y A24 abiertas en `PLAN.md`) | Frank y Anghelo | US$ 0 |
| BR23 | Acta de cierre firmada por los cuatro | BR21 y BR22 | el equipo | US$ 0 |
| BR24 | Revisión final del repositorio y fecha del desmontaje | todo lo anterior y WR24 | — | US$ 0 |

### Mediciones que faltan de lo ya hecho

Lo de la sección 2.2 está probado pero no corrido. Para pasarlo a *corrido* hace falta una sesión
válida de AWS (sección 5):

| Qué | Cómo | Costo estimado |
|---|---|---|
| `resumen.sql` nueva (BR03) | correrla en `costagas-wg` con `anio = 2020`, `mes = 12` y anotar lo escaneado; la medición del 28/11 es de la versión anterior | menos de US$ 0.01 |
| `revision_ciega.sql` nueva (BR09) | igual, después de desplegar `v_revision_ciega` | menos de US$ 0.01 |
| `tablero_resumen.sql` (BR14) | correrla y comparar sus filas con las de `resumen.sql` del mismo mes | menos de US$ 0.01 |
| `kpi5.py` (BR13) | `python -m src.reportes.kpi5 --semana 48 --anio 2020 --mes 12` | menos de US$ 0.01 |
| `v_revision_ciega` (BR08) | la despliega Wilson con `python -m sql.athena.crear_tablas --solo vistas` | US$ 0 |

## 5. Hallazgos y riesgos

1. **Credenciales de AWS.** No existe el perfil `costagas` en este equipo, y `bordonez` y `default`
   tienen el token vencido. Además, el 28/11 se compartió en una conversación un archivo
   `*accessKeys.csv` con una clave de acceso: esa clave se rota (crear una nueva, configurarla y
   borrar la anterior) antes de volver a usar AWS. `.gitignore` ya ignora `*accessKeys*.csv`.
2. **Mediciones desactualizadas.** `pedido_al_titular.md` (en `dev-wilson`) dice que las seis
   consultas del tablero se midieron; `resumen.sql` y `revision_ciega.sql` cambiaron después, en
   BR03 y BR09. Al fusionar, la medición de esas dos queda por repetir (sección 4).
3. **La página Revisión ciega de `main` no es ciega del todo.** Hasta que `af3d775` entre a `main`,
   la página lee `v_alerta` y muestra el estado, el nivel y la fecha de revisiones anteriores. No
   debe usarse para la revisión de BR19 antes de la fusión.
4. **`PLAN.md` lo editan dos ramas.** `dev-bruno` (casillas B) y `dev-wilson` (casilla W23) no
   chocan hoy, pero la que se fusione segunda debe actualizarse con `main` antes.
5. **Wilson escribe en `docs/coordinacion/`** (`pedido_al_titular.md`), que en CODEOWNERS es de
   Coordinación: su pull request pedirá la revisión de Bruno.

## 6. Orden recomendado

1. Abrir el pull request de `dev-bruno` hacia `main` (9 commits).
2. Rotar la clave de acceso y entrar con una sesión válida de AWS.
3. Pedir a Wilson el despliegue de `v_revision_ciega` y medir las cuatro consultas de la sección 4.
4. BR15, con la fecha y los acuerdos de la reunión sobre el ADR 0029.
5. BR12, en cuanto el pull request se fusione.
6. BR17, BR18 y BR19, a medida que Wilson, el titular y Anghelo entreguen lo que los bloquea.
7. BR21 a BR24, al final.

## 7. Cómo repetir esta auditoría

```powershell
git fetch --all --prune
git log --format='%h %ad %an %s' --date=short origin/main..origin/dev-bruno
git branch -r | ForEach-Object { $b = $_.Trim(); "$b $(git rev-list --count origin/main..$b)" }
git merge-tree --write-tree origin/dev-bruno origin/dev-wilson
python -m pytest -q
Select-String -Path PLAN.md -Pattern '^\- \[x\] \*\*B'
```
