# Por qué el perfil de gobierno no podía consultar en Athena, y qué se corrigió

- **Fecha:** 2026-11-28
- **Responsable:** Wilson Mirano Ríos (Ingeniería de datos)
- **Procedencia:** las políticas versionadas de [`infra/iam/`](../../infra/iam/README.md), leídas del
  repositorio. **No se ejecutó ninguna llamada a AWS para escribir este documento**: el diagnóstico
  sale del texto de la política y del error que registró Calidad.
- **Responde a** la fila «Wilson o el titular» de [`estado_y_pendientes.md`](../estado_y_pendientes.md)
  y a las tres filas de Athena de [el plan de pruebas](pruebas_sistema.md).

## El síntoma

Calidad y documentación, con el perfil `costagas-gobierno`:

```powershell
aws athena start-query-execution --work-group costagas-wg --query-string "SELECT count(*) FROM costagas_silver.gastos" --profile costagas-gobierno
```

> `InvalidRequestException` … `INSUFFICIENT_PERMISSIONS`: Unable to verify/create output bucket
> costagas-trujillo-lake-upao-g4-2026

## La causa, que no era la que parecía

El plan de pruebas lo anotó como «falta `s3:PutObject` sobre `athena-results/`». **El permiso ya
estaba** en `costagas-gobierno.json`, en la sentencia `ResultadosDeAthena`. Lo que faltaba era otra
cosa, y el mensaje lo dice: Athena no llegó a escribir nada, se quedó en *verificar el bucket*.

`s3:GetBucketLocation` y `s3:ListBucket` estaban en una sola sentencia con esta condición:

```json
"Condition": { "StringLike": { "s3:prefix": ["silver/*", "gold/*", "athena-results/*"] } }
```

Athena verifica el destino del workgroup con un `ListBucket` **sin prefijo**, y `GetBucketLocation`
no acepta la clave `s3:prefix` en ninguna petición. Una condición `StringLike` sobre una clave que
**no viaja** en la petición no se cumple, así que las dos acciones quedaban denegadas. Es un fallo
de la condición, no del permiso: por eso agregar `PutObject` otra vez no habría arreglado nada.

## Lo que se corrigió en la política versionada

| Sentencia | Cambio |
|---|---|
| `ListarElBucket` | `s3:ListBucket` sobre el bucket **sin condición de prefijo**, que es lo que Athena exige para verificar el destino |
| `NoListarLoCrudo` | **Deny** de `s3:ListBucket` cuando el prefijo es `bronze/*` o `landing/*` |
| `UbicacionDelBucket` | `s3:GetBucketLocation` en su propia sentencia, sin condición |
| `ResultadosDeAthena` | se suma `s3:ListMultipartUploadParts`, que Athena usa cuando el resultado pasa de 5 MB |

El precedente es el rol del portal (`RolPortal` en `stack.yaml`), que ya lleva `s3:ListBucket` sobre
el bucket sin condición y por eso sus consultas de Athena sí funcionan.

## La frontera de privacidad, dicha con precisión

Lo que se abrió es **listar nombres de claves**, no leerlas. `s3:GetObject` del perfil de gobierno
sigue acotado a `silver/*` y `gold/*`, así que `bronze/` y `landing/` no se pueden leer, y
`tests/test_politicas_iam.py` lo comprueba sobre los dos perfiles de lectura.

Hay que decir lo que el `Deny` **no** cubre, porque es una consecuencia real de este cambio: un
`ListBucket` sin prefijo devuelve nombres de claves de todo el bucket, `bronze/` incluido. El
`Deny` solo ataja la petición que pide ese prefijo expresamente. Los nombres de las claves de Bronze
son rutas de archivo y un hash, no datos de personas, pero la decisión de abrir el listado del
bucket al perfil de gobierno **la firma el titular al aplicar la política**, no este documento.

## Lo que falta para que esto surta efecto

`costagas-base` deniega `iam:CreatePolicyVersion` y `iam:SetDefaultPolicyVersion` a los cuatro
usuarios del equipo ([ADR 0012](../adr/0012-usuarios-por-persona-permisos-por-funcion.md)), así que
**ni ingeniería de datos puede aplicar este cambio**: le toca al titular de la cuenta. El archivo del
repositorio es la política corregida; la cuenta sigue con la versión anterior. Mientras no se aplique:

- las tres filas de Athena del plan de pruebas siguen sin medir;
- la parte en Athena de la conciliación de la Tabla 2.9 sigue sin verificar;
- las métricas de calidad salen de `silver/_control/`, que es la fuente oficial y no depende de esto.

Cuando se aplique, la verificación es volver a lanzar la consulta de arriba y guardar aquí su
`QueryExecutionId` con la fecha.
