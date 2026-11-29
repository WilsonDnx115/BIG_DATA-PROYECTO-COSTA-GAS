# Lo que necesitamos del titular de la cuenta

- **Fecha:** 2026-11-28
- **Pide:** Wilson Mirano Ríos (Ingeniería de datos)
- **Por qué existe esta hoja:** son **seis** cosas que **solo puede hacer el titular**, y cada una
  tiene a alguien distinto esperando. Ninguna cuesta dinero.

## 1. Aplicar la política de gobierno corregida

**Archivo:** `infra/iam/costagas-gobierno.json`, ya revisado y mergeado en `main`.

`costagas-base` deniega `iam:CreatePolicyVersion` y `iam:SetDefaultPolicyVersion` a los cuatro
usuarios del equipo ([ADR 0012](../adr/0012-usuarios-por-persona-permisos-por-funcion.md)), así que
el cambio no lo puede aplicar nadie más. La cuenta sigue con la versión anterior.

**Qué desbloquea:** que Calidad pueda consultar en Athena. Hoy responde
`INSUFFICIENT_PERMISSIONS: Unable to verify/create output bucket`. Con eso siguen sin medirse las
tres filas de Athena del plan de pruebas, la parte en Athena de la conciliación y el «Data
scanned» de cada página del tablero.

**La causa está diagnosticada** en [`permisos_athena_gobierno.md`](../evidencias/permisos_athena_gobierno.md):
no faltaba `s3:PutObject`, sino que `s3:ListBucket` y `s3:GetBucketLocation` estaban en una
sentencia con una condición sobre `s3:prefix` que nunca se cumple.

**Decisión que firma el titular al aplicarla:** el perfil de gobierno pasa a poder **listar** los
nombres de las claves de todo el bucket, Bronze incluido. Leerlas sigue denegado. Son rutas de
archivo y un hash, no datos de personas, pero la decisión es suya.

## 2. Cuenta de Grafana Cloud y clave de `svc-dashboard`

Pasos 2 a 4 de [la guía del equipo](../guias/Guia_Equipo_Avisos_y_Grafana.md): crear la cuenta
gratuita, crear la clave de acceso de `svc-dashboard` y configurar el origen de datos de Athena.

**Qué desbloquea:** las **seis páginas** del tablero (Tabla 4.11 del informe v18) ya están
escritas y versionadas en `dashboards/grafana/`, y sus seis consultas corrieron y se midieron en
Athena ([consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md)).
Sin la cuenta no hay dónde importarlos. Ingeniería de datos no puede hacerlo: su usuario no tiene
permiso ni para leer `svc-dashboard` en IAM.

La clave de `svc-dashboard` **solo vive en Grafana**: no entra al repositorio, ni a un JSON
exportado, ni al chat.

## 3. Subir el escenario B sellado a `sim/_spec/`

El prefijo `s3://costagas-trujillo-lake-upao-g4-2026/sim/_spec/` existe y está **vacío**.

**Qué desbloquea:** la Lambda `costagas-validacion-detector` ya está desplegada (3 008 MB) y lo
único que le falta es el archivo que debe leer. Sin eso no se puede validar el detector.

**Lo sube el titular, nunca quien valida.** Ese es el punto del escenario sellado: si quien mide
conoce el escenario, la medición no vale.

## 4. Secretos y aprobación del despliegue continuo (W23)

El flujo [`.github/workflows/cd.yml`](../../.github/workflows/cd.yml) ya está escrito: entra por
OIDC sin claves guardadas, crea un change set, lo muestra y **espera una aprobación** antes de
ejecutarlo, actualizar el código de las doce funciones y publicar el portal. Hoy se detiene antes
de pedir credenciales porque le faltan cuatro cosas, todas en la configuración del repositorio:

| Dónde | Nombre | Valor |
|---|---|---|
| Secret | `AWS_ROL_DESPLIEGUE` | el ARN que el stack expone como `RolDespliegueGithub` |
| Secret | `COSTAGAS_CORREO1` | el mismo correo que ya es `Correo1` en el stack |
| Variable | `PROYECTO_SUFIJO` | `upao-g4-2026` |
| Environment | `produccion` | creado, con el titular como *required reviewer* |

El rol ya está en la plantilla (`RolDespliegueGithub`): su confianza solo acepta este repositorio
en la rama `main`, así que no hay clave de acceso que guardar ni que rotar.

**Qué desbloquea:** que un merge a `main` despliegue solo, con una aprobación de por medio, en vez
de que alguien corra `deploy.sh` desde su máquina. Mientras no estén, el check de `cd` sale en
verde sin desplegar nada, que es lo correcto, pero W23 no se puede cerrar.

## 5. MFA de root y de los cuatro usuarios

Fila abierta desde la revisión de seguridad del 25/11. Cada integrante activa el suyo desde
*IAM → su usuario → Security credentials*; el de root solo lo puede hacer el titular.

## 6. Preguntar a la empresa por las ventas a nivel de planta (2022 y 2023)

**Esta es la unica de la hoja que no depende de AWS, y la que mas pesa en el informe: sin ella
dos de los cinco indicadores se declaran no publicables.**

El KPI 1 (diferencia no explicada de planta) y el KPI 2 (su valor en soles) necesitan compras y
ventas **del mismo mes y del mismo universo**. Medido el 29/11/2026 en Athena
([kpi1_cobertura_compras_ventas.md](../evidencias/kpi1_cobertura_compras_ventas.md)):

| Tabla Silver | Anios con filas |
|---|---|
| `compras_glp` | 2020, **2022**, **2023** |
| `ventas_detalle` | 2020, 2021 |

**Solo 2020 tiene los dos lados**, y ahi las compras son 4x las ventas en GLP-E y **35x** en
GLP-G, porque `ventas_detalle` sale de las hojas de la flota y no de la salida total de planta.

**Lo que hay que pedir, en estos terminos:** las ventas o despachos **totales de planta** de
2022 y 2023, en kg y por mes, separadas de las ventas de flota. Si la empresa solo lleva la
venta por unidad, conviene saberlo: entonces la respuesta es que el balance de planta no se
puede cerrar con esta entrega, y eso se escribe como resultado.

**Antes de molestar a la empresa, dos cosas que ya sabemos y conviene no volver a preguntar:**

- En la entrega hay **reportes mensuales de 2019 sin encabezado** que hoy no se leen
  (`contracts/README.md`, fila `ventas_detalle`). Se podrian incorporar declarandolos por
  posicion, como ya se hizo con `GASTOS FLOTA`, `CO01` y `PRIMAX`. **Pero son de 2019 y las
  compras empiezan en 2020**, asi que no cierran este hueco: no es ahi donde esta la respuesta.
- `produccion_diaria` solo trae **31 dias de octubre de 2018**, asi que tampoco hay cierre
  fisico de inventario para sustituir el cruce ([produccion_diaria_en_la_entrega.md](../evidencias/produccion_diaria_en_la_entrega.md)).

**Quien espera:** el informe. Mientras no haya respuesta, el tablero muestra las dos tarjetas en
«sin dato» con el motivo escrito, que es lo correcto pero deja dos de cinco indicadores vacios.

## Resumen

| # | Qué | Cuesta | Quién espera |
|---|---|---|---|
| 1 | Aplicar `costagas-gobierno.json` | US$ 0.00 | Calidad, el tablero y el plan de pruebas |
| 2 | Grafana Cloud y clave de `svc-dashboard` | US$ 0.00 (plan Free) | el tablero completo |
| 3 | Escenario B en `sim/_spec/` | US$ 0.00 | la validación del detector |
| 4 | Secretos y environment del CD | US$ 0.00 | W23, el despliegue sin máquina de nadie |
| 5 | MFA | US$ 0.00 | la revisión de seguridad |
| 6 | ventas de planta 2022-2023 | US$ 0.00 | los KPI 1 y 2 del informe |

**El gasto medido del proyecto supero el tope**: US$ 1.222 de US$ 1 al 29/11/2026
([costo_tope_superado.md](../evidencias/costo_tope_superado.md))
(`docs/evidencias/costos.md`, más la corrida de `operacion` en
[gold_operacion_corrida.md](../evidencias/gold_operacion_corrida.md)). Ninguna de estas
**seis** cosas lo mueve.
