# Auditoría general de Coordinación: todo lo realizado y lo que falta

- **Fecha:** 2026-11-28 (hora de Lima)
- **Responsable:** Bruno Ordóñez Gonzales (Coordinación)
- **Procedencia:** `git fetch --all --prune` y `git log` de `origin/main` (`23951e0`) y de las
  ramas `dev-*`; pull requests y runs de GitHub Actions leídos con la API pública de GitHub;
  `aws iam list-access-keys` y `aws glue get-table` con el perfil `costagas` (lectura, US$ 0.00);
  `python -m pytest -q` en `dev-bruno`; casillas B de [`PLAN.md`](../../PLAN.md).
- **Reemplaza en vigencia** a las auditorías anteriores del mismo día
  ([commits disponibles](auditoria_commits_bruno_2026-11-28.md) y
  [cierre](auditoria_cierre_coordinacion_2026-11-28.md)), que quedan como registro.
- **Cuatro niveles** (regla 8 del equipo): *implementado* (existe), *probado* (sus pruebas pasan),
  *desplegado* (está en AWS) y *corrido* (se ejecutó con datos reales).

## 1. Resumen

| Indicador | Valor |
|---|---|
| Commits de Coordinación en `main` | 27 (3 de octubre y 24 del 26 al 28/11/2026) |
| Pull requests de `dev-bruno` fusionados | 4: #16 (26/11), #42, #44 y #45 (28/11) |
| Commits de Coordinación sin integrar | 3 en `origin/dev-bruno`, sin pull request abierto |
| Casillas B de `PLAN.md` con `[x]` | 11 de 24 en `main`; 15 de 24 al fusionar los 3 commits pendientes |
| Commits BR del plan v2 hechos | 16 de 24 (8 por Coordinación, 7 por otros integrantes, BR12 y BR15 de Coordinación con aporte de otros) |
| Pruebas | 858 pasadas, 133 omitidas (PySpark), 0 fallidas, en `dev-bruno` el 28/11/2026 |
| Gasto de AWS de Coordinación | US$ 0.00: solo lecturas del catálogo y de IAM; las consultas de Athena las corrió Ingeniería de datos |

## 2. Lo realizado

### 2.1 Por área

| Área | Qué | Commit | Nivel |
|---|---|---|---|
| Colaboración | CODEOWNERS, plantilla de pull request y `docs/flujo_git.md` | `ace192a` | implementado |
| Tablero · base | README de Grafana y variables comunes (`anio`, `mes`, `producto`, `rol`; «All» como `__all`) | `74aa582`, `1edbe88` | probado |
| Tablero · 01 Resumen | 5 KPI, semáforo del KPI 1, tendencia de 12 meses, calidad; etiquetas «referencia de mercado: 0.5 % (ADR 0027)» y «stock sin medición física» | `8190855`, `982df11` | **corrido**: `resumen.sql` SUCCEEDED, 7 244 B ([consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md)) |
| Tablero · 06 Revisión ciega | Lee `v_revision_ciega`; enlace por alerta al formulario del portal | `af3d775` | **corrido**: `revision_ciega.sql` SUCCEEDED, 1 295 B, sin puntaje, probabilidad ni grado |
| Vista `v_revision_ciega` | Solo pendientes, sin S8, sin opinión del modelo ni revisiones previas; orden aleatorio por semana ISO | `dca5324` | **desplegado**: `crear_tablas --solo vistas`, `5239e226-da01-4983-a4f6-4b58af8c0c03` |
| Portal · estructura | Secciones, diseño adaptable, CSP y carga de `config.js` | `6822599` | desplegado: los archivos estáticos responden 200 en CloudFront |
| Portal · sesión | Inicio de sesión SRP con Cognito, tokens en `sessionStorage`, renovación | `e7a8a52` | **corrido**: sesión y cambio de contraseña comprobados en el portal publicado |
| Portal · revisión | Formulario con las 6 causas, confirmada o descartada, nivel 1 a 3, igual que `revision.py` | `7c9d6de` | probado (21 casos, validación ejecutada en node); en el portal publicado responde 403 (sección 5) |
| Controles | Plantilla del correo del semáforo diario (sin datos personales, máximo 50 unidades) | `2715086` | probado (16 casos); la función que la llama no existe |
| Validación ciega | Protocolo: quién revisa, muestra semanal, ceguera, registro, KPI 5, discrepancias | `9e7982f` | implementado; Frank lo alineó con `revision.py` en `754ac94` |
| Reportes | `src/reportes/kpi5.py`: KPI 5 semanal desde `v_kpi_5`, tendencia de 12 meses | `fdfc22a` | probado (10 casos con Athena simulado); no corrido |
| Consultas | `tablero_resumen.sql`: los 5 KPI conciliados entre SQL y pandas, fórmulas idénticas a `resumen.sql` | `1203792` | probado (5 casos en SQLite); no corrido |
| Coordinación | Puntos de control con gerencia | `efb4614` | implementado; conformidad de la gerencia sin registrar |
| Coordinación | Actas, plantilla y Acta N.º 1 (decisión sobre EMR, ADR 0029) | `25a697b`, `65e9f1d` | implementado |
| Coordinación | Cronograma regenerado desde `PLAN.md` y casillas B verificadas | `fd637c6`, `8697b2a`* | implementado |
| Coordinación | Seguimiento con fecha por estado y entregas entre integrantes | `21e5f61`, `d71f839`, `8f4acfd`, `0c6b9ae`, `248e2a3`* | implementado |
| Coordinación | Dos auditorías del 28/11 | `15950c3`, `ac7d18a` | implementado |
| Guías | Guía de uso por usuario, con el responsable de cada KPI (Tabla 4.10) | `aaf6d9e` | implementado; Wilson actualizó su estado en `31b53ed` |
| Tablero · 02 Balance | Enlace al ADR 0027 corregido | `a4ef031`* | probado |

\* En `origin/dev-bruno`, sin integrar (sección 4).

### 2.2 Cobertura del plan v2 (BR01-BR24)

| ID | Estado | Quién | Commit |
|---|---|---|---|
| BR01 | hecho | Frank | `4ad2543` |
| BR02 | hecho | Frank | `754ac94` |
| BR03 | hecho y corrido | Coordinación | `982df11` |
| BR04 | hecho y corrido | Anghelo | `5ce5981` |
| BR05 | hecho y corrido | Anghelo | `5ce5981` |
| BR06 | hecho, sin medición | Wilson | `41ec2a9` |
| BR07 | hecho y corrido | Anghelo | `5ce5981` |
| BR08 | hecho y desplegado | Coordinación | `dca5324` |
| BR09 | hecho y corrido | Coordinación (página de Wilson) | `af3d775` |
| BR10 | hecho | Anghelo | `757a7f2` |
| BR11 | hecho y probado | Coordinación (KPI de Anghelo) | `7c9d6de` |
| BR12 | hecho | Coordinación | `aaf6d9e` |
| BR13 | hecho y probado, sin correr | Coordinación | `fdfc22a` |
| BR14 | hecho y probado, sin correr | Coordinación | `1203792` |
| BR15 | hecho | Coordinación, con el material de Wilson | `65e9f1d` |
| BR16 | hecho; la última actualización sin integrar | Coordinación | `fd637c6`, `8697b2a` |
| BR17 | falta | — | — |
| BR18 | falta | — | — |
| BR19 | falta | — | — |
| BR20 | hecho; la última actualización sin integrar | Coordinación | `d71f839` … `248e2a3` |
| BR21 | falta | — | — |
| BR22 | falta | — | — |
| BR23 | falta | — | — |
| BR24 | falta | — | — |

## 3. Lo que falta

### 3.1 Depende solo de Coordinación

| Qué | Detalle | Costo |
|---|---|---|
| **Pull request de `dev-bruno`** | 3 commits (`a4ef031`, `8697b2a`, `248e2a3`) sin pull request abierto. Antes, actualizar la rama: le faltan 2 commits de `main` (`f6b3747`, `23951e0`) | US$ 0 |
| **Terminar la rotación de la clave de AWS** | La clave vieja ya no existe; la única activa de `bruno.ordonez` es `AKIA3ERFKUYNAL…`, creada el 29/11/2026 03:21 UTC, cuya clave secreta **también se compartió en una conversación**. Faltan: crear la definitiva sin compartirla, configurarla y borrar esta | US$ 0 |

### 3.2 Depende de otros

| ID | Qué falta | Lo bloquea | Quién |
|---|---|---|---|
| BR13, BR14 (corrida) | Correr `kpi5.py` y `tablero_resumen.sql` con el perfil de gobierno | La política de gobierno corregida no está aplicada: el perfil no puede escribir resultados de Athena | titular (`pedido_al_titular.md`, punto 1) |
| BR17 | Pruebas del portal publicado, una captura por paso | Las funciones del portal siguen en 403. Ingeniería encontró las dos causas: falta `lambda:InvokeFunction` y falta la cabecera `x-amz-content-sha256` en los POST. La corrección está en `main` (`f6b3747`, [portal_403_medido_tras_el_oac.md](../evidencias/portal_403_medido_tras_el_oac.md)) y **sin desplegar** | Wilson |
| BR18 | Seis capturas del tablero con datos reales | No hay cuenta de Grafana Cloud; `fact_unidad_mes` sigue bloqueada por calidad | titular; Anghelo (calidad) |
| BR19 | Primera semana de revisión ciega: top 20 y 10 aleatorias, KPI 5, tasa base, acuerdo | El formulario del portal (mismo 403); WR11 (casilla W11 abierta); una persona distinta del autor del detector | Wilson y el segundo revisor |
| BR21 | Guion de la demostración | BR17 y BR18 | — |
| BR22 | Estructura de la presentación | F24 y A24 (casillas abiertas en `PLAN.md`) | Frank y Anghelo |
| BR23 | Acta de cierre firmada por los cuatro | BR21 y BR22 | el equipo |
| BR24 | Revisión final y fecha del desmontaje | todo lo anterior y WR24 | — |
| B06 en `PLAN.md` | `[x]` de la página Mercado | `mercado.sql` sin medición; `mercado_mes` vacía hasta que corran los extractores | Wilson |
| Conformidad de la gerencia | Firma de los umbrales de los puntos de control | reunión con la gerencia | Coordinación con la empresa |

## 4. Estado de las ramas

| Rama | Fuera de `main` | Detalle |
|---|---|---|
| `dev-bruno` | 3 | `a4ef031` enlace del ADR 0027 · `8697b2a` B03, B08, B09 y B14 en `PLAN.md` · `248e2a3` seguimiento; **no hay pull request abierto** |
| `dev-frank` | 6 | costos, inventario de servicios, consultas del detector, corrida de Gold y calidad de placas, S12 en `lake_uri` |
| `dev-wilson` | 1 | `99ff6d2` avance de ingeniería del 28/11 |
| `dev-anghelo` | 0 | al día |

## 5. Hallazgos y riesgos

1. **El despliegue continuo falla en cada merge a `main`.** Los tres últimos runs de `cd`
   (`ed7ef74`, `854fa1f`, `23951e0`) fallan en «Ejecutar el change set y publicar», en el paso
   `configure-aws-credentials`. La política de confianza de `costagas-github-deploy` acepta
   `ref:refs/heads/main` y no `environment:produccion`, que es como se identifica el job con
   aprobación. Mientras siga así, la corrección del 403 no se despliega sola.
2. **La clave activa de Coordinación está expuesta** (sección 3.1).
3. **Otros integrantes editan archivos de Coordinación.** Ingeniería cambió `portal/app.js`
   (`f6b3747`, hash del cuerpo para OAC), `docs/guias/guia_usuario.md` (`31b53ed`) y escribió en
   `docs/coordinacion/` (`pedido_al_titular.md`, `insumo_acta_emr.md`, `avance_wilson_2026-11-28.md`).
   Son cambios justificados; CODEOWNERS pide la revisión de Coordinación en esos pull requests.
4. **`dev-bruno` está detrás de `main`** por 2 commits que tocan `portal/app.js`; actualizar la
   rama antes de seguir trabajando en el portal evita conflictos.
5. **Lo probado no es lo corrido.** `kpi5.py`, `tablero_resumen.sql` y el formulario de revisión
   solo tienen pruebas locales; ninguna cifra suya puede presentarse como resultado.

## 6. Orden recomendado

1. Actualizar `dev-bruno` con `main` y abrir el pull request de los 3 commits.
2. Terminar la rotación de la clave.
3. Pedir a Wilson que corrija la confianza del rol del CD y despliegue la corrección del 403.
4. Empujar al titular: política de gobierno (destraba BR13 y BR14) y cuenta de Grafana (BR18).
5. Con el portal funcionando: BR17 y luego BR19, con un segundo revisor.
6. Pedir F24 y A24 a Frank y Anghelo para BR22.
7. BR21, BR23 y BR24 al final.

## 7. Cómo repetir esta auditoría

```powershell
git fetch --all --prune
git log --no-merges --format='%h %ad %s' --date=short origin/main --author=Bruno
git rev-list --count origin/main..origin/dev-bruno
Select-String -Path PLAN.md -Pattern '^\- \[x\] \*\*B'
aws iam list-access-keys --user-name bruno.ordonez --profile costagas --query "AccessKeyMetadata[].[AccessKeyId,Status]" --output table
python -m pytest -q
```
