# Guía: de las credenciales a la corrida de Gold corregida

- **Fecha:** 2026-11-28
- **Autor:** Wilson Mirano Ríos (Ingeniería de datos)
- **Para qué:** dejar escrito el camino exacto que falta recorrer en AWS, quién ejecuta cada
  paso y qué hay que registrar al terminar. No reemplaza a [el flujo de git](../flujo_git.md)
  ni a [la guía de IAM](Guia_Implementacion_IAM.pdf).

Quién ejecuta cada paso está marcado así: **(titular)** el titular de la cuenta, **(persona)**
quien tiene el teclado, **(asistido)** se puede correr desde la sesión de trabajo.

## 0. De dónde partimos, en hechos

- La pila `costagas-trujillo` **ya existe**: el 28/11 corrió `costagas-gold-conciliacion` cinco
  veces y la quinta terminó en `SUCCEEDED`
  ([evidencia](../evidencias/corrida_gold_2026-11-28.md)). Lo que viene es una **actualización**
  de la pila, no una creación.
- El parámetro `/costagas/seudonimo/sal` ya está en Parameter Store: sin él la corrida del 28 no
  habría pasado del segundo paso de `deploy.sh`.
- El gasto acumulado es **US$ 0.00** hasta el 25/11
  ([evidencia](../evidencias/servicios_aws_2026-11-25.md)) y el presupuesto
  `costagas-tope-1usd` avisa al 50 % y al 100 % del tope de US$ 1
  ([evidencia](../evidencias/ajustes_aws_2026-11-26.md)).
- Esa corrida dejó dos defectos, ya corregidos en el código y en revisión: 45 filas de
  `fact_unidad_mes` sin pareja en `dim_unidad`, y el rol de la unidad derivado solo de la clase
  del maestro. **Corregidos en el código no es corregidos en los datos**: eso lo decide la
  corrida del paso 5.
- Siete tablas de Gold siguen vacías. Las escriben los modos `entrenar` y `operacion` del job y
  el portal de revisión.

## 1. El perfil del AWS CLI **(persona)**

```powershell
aws configure --profile costagas
```

Cuatro respuestas: el *Access key ID*, el *Secret access key*, `us-east-2` como región y `json`
como formato. Queda en `%USERPROFILE%\.aws\credentials`, que está fuera del repositorio.

Las claves **las teclea la persona**: no se escriben en archivos del proyecto, ni en comandos, ni
en el chat. La comprobación, que no toca el secreto:

```powershell
aws sts get-caller-identity --profile costagas
```

Debe responder con el ARN del usuario propio. Si dice `The config profile (costagas) could not be
found`, el paso no se hizo.

### 1.1 Rotar la clave **(persona)**

Si el secreto pasó por un chat, un correo o un archivo compartido, se rota. En la consola, no por
CLI: `aws iam create-access-key` imprime el secreto nuevo en la terminal, y una terminal es un
registro.

1. IAM → *Users* → el usuario propio → *Security credentials* → **Create access key**.
2. `aws configure --profile costagas` otra vez, con la clave nueva.
3. Comprobar con `get-caller-identity`, y recién entonces borrar la vieja, que solo necesita el
   ID:

```powershell
aws iam delete-access-key --access-key-id <ID-de-la-clave-vieja> --profile costagas
```

4. Borrar el CSV de descargas.

`costagas-base` permite esto sobre el propio usuario (sentencia
`GestionarSuPropiaClaveYMFA`): crear, listar, desactivar y borrar sus claves, y activar su MFA.
El MFA está en la misma pestaña y es una de las filas abiertas de la revisión de seguridad.

## 2. El archivo `.env` **(persona)**

Se copia de `.env.example` y lleva **cuatro** valores propios de la cuenta:

| Clave | Valor | Por qué |
|---|---|---|
| `PROYECTO_SUFIJO` | `upao-g4-2026` | es el sufijo de los buckets que ya existen |
| `AWS_REGION` | `us-east-2` | [ADR 0011](../adr/0011-region-us-east-2.md) |
| `AWS_PROFILE` | `costagas` | el perfil del paso 1 |
| `COSTAGAS_CORREOS` | de 1 a 4 correos, con coma | son los destinatarios de las alertas de Budgets; sin esto `deploy.sh` se detiene en su línea 32 |

`SEUDONIMO_SAL` se deja **vacío**: la sal vigente vive en SSM (`SSM_PARAM_SAL`) y es la única que
mantiene los seudónimos consistentes entre tablas. Poner otra aquí rompería esa consistencia sin
que nada falle a la vista.

`.env` no se versiona (`.gitignore`, línea 11) y **no lleva claves de AWS**: esas están en el
perfil del CLI.

## 3. Validar sin crear nada **(asistido)**

```powershell
bash infra/scripts/deploy.sh --validar
```

Sube la plantilla a `_plantillas/stack.yaml` y la valida con CloudFormation. **No crea ni modifica
ningún recurso** y termina en «Plantilla válida. No se creó nada.» Costo: US$ 0.00.

Si se quiere ver el cambio antes de aplicarlo, `--revisar` crea el *change set* y no lo ejecuta.

## 4. Actualizar la pila **(asistido, con confirmación)**

```powershell
bash infra/scripts/deploy.sh
```

Lo que hace, en orden: empaqueta `src/`, `contracts/` y tres dependencias en
`costagas_src.zip`; sube `gold_job.py` como `_code/glue_gold_job.py`; aplica la plantilla;
actualiza el código de las once Lambdas; crea los prefijos de las capas, incluidos `sim/` y
`sim/_spec/`; y publica el portal si existe `portal/`.

Costo de la actualización en sí: **US$ 0.00**. CloudFormation no cobra por recurso y la pila no
tiene nada encendido en reposo. Lo que cuesta son las corridas del paso 5, el almacenamiento por
GB-mes y las consultas de Athena por TB escaneado. **Antes de correr este paso hay que decir el
costo estimado y esperar la confirmación de quien paga la cuenta.**

Lo que **no** hace este paso: cambiar IAM de los usuarios. Las políticas de `infra/iam/` las
aplica el titular a mano (paso 8).

## 5. La corrida que cierra los dos defectos **(asistido, con confirmación)**

```powershell
aws glue start-job-run --job-name costagas-gold-conciliacion --arguments '{"--modo":"evento"}' --profile costagas
```

Devuelve un `JobRunId`. El estado:

```powershell
aws glue get-job-run --job-name costagas-gold-conciliacion --run-id <JobRunId> --query 'JobRun.{Estado:JobRunState,Minutos:ExecutionTime,Error:ErrorMessage}' --profile costagas
```

**El costo depende de la duración real**: 2 trabajadores G.1X, facturación por tiempo de corrida
con un mínimo de un minuto, y la ventana objetivo del diseño son 15 minutos. El precio por
DPU-hora y el total estimado están en la Tabla 2.7 del informe v17; **el gasto real se lee después
en Cost Explorer**, y es el que vale. Una estimación del informe no es un costo medido.

### 5.1 Comprobar que los defectos se corrigieron **en los datos**

No basta con que el job termine en `SUCCEEDED`. Las dos preguntas, con su respuesta esperada:

1. **Huérfanos:** ninguna fila de `fact_unidad_mes` con una `unidad_id` que no esté en
   `dim_unidad`. Esperado: **0 filas**. La corrida del 28 dejó 45.
2. **Procedencia del rol:** `dim_unidad.rol_origen` poblado, con `maestro`, `movimiento` y, si
   alguna placa compró a granel y vendió por unidad, `movimiento_ambiguo` con el rol en nulo.
   Esperado: ninguna fila con rol no nulo y `rol_origen` nulo.

Las consultas van en `sql/athena/queries/` y su resultado, con fecha y `QueryExecutionId`, en una
evidencia nueva de `docs/evidencias/`. Conciliar el mismo número con Python, como pide
`CLAUDE.md`.

## 6. Las siete tablas vacías **(asistido, con confirmación)**

```powershell
aws glue start-job-run --job-name costagas-gold-conciliacion --arguments '{"--modo":"entrenar"}' --profile costagas
```

```powershell
aws glue start-job-run --job-name costagas-gold-conciliacion --arguments '{"--modo":"operacion"}' --profile costagas
```

`entrenar` deja el modelo de S12 en el registro y escribe `fact_serie` y `modelo_factura`;
`operacion` escribe `fact_operacion` y `calidad_silver`. `revision_alerta` la escribe el portal
cuando alguien revisa una alerta, no un job. `dim_contraparte` y `mercado_mes` dependen de los
extractores de fuentes externas.

El modo `evento` no puntúa S12 hasta que exista un modelo vigente: por eso `entrenar` va antes de
volver a correr `evento` si lo que se busca son puntajes de S12.

## 7. Registrar y apagar **(asistido)**

1. Una evidencia por corrida en `docs/evidencias/`, con fecha, procedencia, capa y tabla,
   resolución, ventana, fórmula y valor, más el enlace a la consulta que lo reproduce. Las filas
   se leen de `total-records` de la instantánea actual de Iceberg, no contando archivos.
2. El plan físico de la etapa de MapReduce, con sus cuatro etapas
   ([ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md)).
3. El costo real de Cost Explorer en `docs/evidencias/costo_real.md`.
4. Si se crearon réplicas para la prueba de escalabilidad, borrarlas:

```powershell
bash infra/scripts/teardown.sh scaletest
```

`teardown.sh` sin argumentos **borra el lago, el bucket de código y la pila**, pide el sufijo
escrito a mano para confirmar y es irreversible. No se corre mientras las evidencias no estén
guardadas.

## 8. Lo que esta guía no puede resolver

Estas filas no dependen del teclado de ingeniería de datos:

| Qué | Quién | Qué desbloquea |
|---|---|---|
| Aplicar `infra/iam/costagas-gobierno.json` | **(titular)**, porque `costagas-base` deniega `iam:CreatePolicyVersion` a los cuatro usuarios | las tres filas de Athena de [el plan de pruebas](../evidencias/pruebas_sistema.md) y la parte en Athena de la conciliación |
| MFA de root y de los cuatro usuarios | **(titular)** y cada persona el suyo | una fila abierta de la revisión de seguridad |
| Subir el escenario B sellado a `sim/_spec/` | **(titular)**, nunca quien valida | la validación del detector, que si no no tiene qué leer |
| `puntuar_s12` | Frank | cinco commits de la cadena del modelo S12 |
| Validación documental ciega del top 20 | Bruno, por ser distinto del autor | la precisión documental, que hoy no se puede reportar |
| Cómo se desbloquea el KPI 4 | decisión de equipo | los 287 registros de `fact_unidad_mes` salen con `estado_puntaje = calidad_fuente_bloqueada` |

## 9. Reglas que no se negocian en ningún paso

- Ninguna acción en AWS sin su costo estimado dicho antes y la confirmación de quien paga.
- Nada se crea por consola ni por CLI fuera de `stack.yaml`. Si falta un recurso, se agrega a la
  plantilla y se vuelve a desplegar.
- Las credenciales las teclea su dueño. No entran a archivos del proyecto, a comandos registrados
  ni al chat.
- Sin datos personales en Silver, Gold, muestras, tableros, registros, evidencias ni chat.
- Un dato que la entrega no cubre se declara «no cubierto» con la medición que lo sostiene. Eso es
  un resultado, no un pendiente.
