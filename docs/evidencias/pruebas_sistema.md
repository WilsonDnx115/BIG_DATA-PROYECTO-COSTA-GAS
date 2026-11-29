# Plan de pruebas del sistema (Tabla 2.9): resultado de cada fila

- **Fecha:** 2026-11-28
- **Responsable:** Oftcher Anghelo Alcántara Pérez (Calidad y documentación)
- **Procedencia:** corrida de CI en `main`, consulta del historial de GitHub Actions y verificación
  en AWS con el perfil de **gobierno**, que es de solo lectura, incluida la lectura de las
  instantáneas Iceberg de la corrida de Gold del 28/11.
- **Cumple** AR17. A las trece filas de la Tabla 2.9 se suman dos propias del repositorio, la
  integridad referencial de AR05 y el bloqueo de KPI por calidad de AR09, porque la primera corrida
  de Gold permitió medirlas sobre datos reales.

Las filas de prueba del **Anexo C.4 del informe v17** están aquí junto con dos controles propios
del repositorio. Ninguna queda sin resultado, fecha ni evidencia. La fecha indica cuándo se
ejecutó la prueba; si no se ejecutó, indica cuándo se verificó su estado y el bloqueo. «No corrida»
y «no verificable» no se presentan como resultados aprobados.

## Resultado

| Prueba | Criterio de aceptación | Resultado | Fecha de ejecución o verificación del estado | Evidencia |
|---|---|---|---|---|
| Unitarias e integración | Todas las pruebas pasan | **Cumple en CI.** La suite de `main` termina en success; CI ejecuta Spark en Ubuntu. La ejecución local actual también termina con código 0, aunque omite las pruebas que requieren PySpark en Windows | 28/11/2026 (22:53 Lima) | [CI tras PR #50](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/actions/runs/46222343943); ejecución local `python -m pytest -q` |
| Mínimo privilegio | `AccessDenied` con *explicit deny* | **Cumple.** `lambda:ListFunctions` en `us-east-1` responde «not authorized … **with an explicit deny** in an identity-based policy: `costagas-base`». Y `s3:ListBucket` sobre `bronze/` responde «no identity-based policy allows», que es la negación por omisión del prefijo | 28/11/2026 | [abajo](#mínimo-privilegio-medido-el-28112026) |
| Ingesta | El archivo nuevo llega a `bronze/` con su hash; el repetido se rechaza | **No verificable con el perfil de gobierno:** no tiene `s3:ListBucket` sobre `landing/` ni `bronze/`; debe medirlo Ingeniería de datos con su perfil | 28/11/2026 (bloqueo verificado; no corrida) | [mínimo privilegio](#mínimo-privilegio-medido-el-28112026) |
| Silver | Conteos iguales a los del diccionario v3.0 | **Cumple.** Los 26 controles de `silver/_control/` de la corrida del 28/11 dan las diez tablas en estado `ok`; nueve tablas coinciden y la cifra de `distribuidores` está corregida con la medición de AWS | 28/11/2026 | [calidad de la carga inicial](calidad_carga_inicial.md) |
| Idempotencia y reproceso | Sin filas duplicadas; mismos conteos | **Probada en local, no corrida en AWS.** Las pruebas la cubren sobre la muestra; la verificación en el lago requiere escribir en `landing/`, que el perfil de gobierno no puede | 28/11/2026 (local; AWS no corrida) | [`test_pipeline.py`](../../tests/test_pipeline.py), [`test_silver.py`](../../tests/test_silver.py), [`test_lambda_ingesta.py`](../../tests/test_lambda_ingesta.py); [permisos](#mínimo-privilegio-medido-el-28112026) |
| Conciliación en Gold | Diferencia de 0 kg; may-2020 como mes completo | **Parcial.** El job terminó en `SUCCEEDED` en su quinto intento y escribió `fact_balance_planta` (57 filas), `fact_unidad_mes` (287) y `fact_alerta` (2 349). La diferencia de 0 kg exige compararlas con Silver **en Athena**, que este perfil no puede ejecutar | 28/11/2026 | [corrida de Gold](corrida_gold_2026-11-28.md); [permisos de Athena](#lo-que-athena-no-deja-hacer-con-este-perfil) |
| Integridad referencial de Gold (AR05) | `left_anti` de cada hecho contra su dimensión da 0 filas | **No cumple.** 45 de las 287 filas de `fact_unidad_mes`, que son 10 unidades distintas, no tienen su `unidad_id` en `dim_unidad` | 28/11/2026 | [corrida de Gold](corrida_gold_2026-11-28.md) |
| Bloqueo de KPI por calidad (AR09) | Una meta incumplida bloquea su KPI y lo informa | **Cumple.** Las 287 filas salieron con `estado_puntaje = calidad_fuente_bloqueada` y `alerta_base = false`, porque `gastos` y `unidades` incumplen `META_PLACA_VALIDA` | 28/11/2026 | [corrida de Gold](corrida_gold_2026-11-28.md); [calidad de Silver](calidad_carga_inicial.md) |
| Validación cruzada | Mismos totales por mes y producto entre DataFrames y RDD | **Probada en local, no corrida en AWS.** La igualdad está cubierta por pruebas; sobre datos reales espera otra corrida de Gold | 28/11/2026 (local; AWS no corrida) | [ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md); [corrida de Gold](corrida_gold_2026-11-28.md) |
| Optimización | `PushedFilters`, `BroadcastHashJoin` y menos bytes leídos | **No corrida.** Exige el plan físico de Glue y bytes escaneados en Athena; el perfil de gobierno no puede consultar Athena | 28/11/2026 (bloqueo verificado; no corrida) | [permisos de Athena](#lo-que-athena-no-deja-hacer-con-este-perfil); [despliegue y corridas](../guias/despliegue_y_corridas.md) |
| Escalabilidad | Punto de quiebre de Lambda y ganancia de Glue registrados | **Medida sobre réplicas sintéticas, no sobre la entrega real** | 25/11/2026 | [escalabilidad.md](escalabilidad.md) |
| Modelos | Metas de la Tabla 4.7 | **No ejecutada con revisión documental real.** `fact_alerta` tiene 2 349 alertas; falta la validación ciega de las 20 de mayor puntaje por una persona distinta del autor (BR19) | 28/11/2026 (bloqueo verificado; no corrida) | [corrida de Gold](corrida_gold_2026-11-28.md); [protocolo de validación ciega](../validacion/protocolo_ciego.md) |
| Extremo a extremo | El cambio aparece en Grafana en menos de 5 minutos | **No corrida.** Gold permanece detenido por la regla de carga inicial y el portal aún no tiene evidencia de despliegue de la última corrección | 28/11/2026 (no corrida) | [ADR 0020](../adr/0020-regla-gold-prefijos-internos.md); [CD tras PR #49](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/actions/runs/46221989881) |
| Disparadores sin bucle | Solo el archivo interno lanza el flujo de Gold | **No verificable con el perfil de gobierno:** exige escribir en `gold/mr/` y `silver/entorno/`; la prueba corresponde a Ingeniería de datos | 28/11/2026 (bloqueo verificado; no corrida) | [mínimo privilegio](#mínimo-privilegio-medido-el-28112026); [despliegue y corridas](../guias/despliegue_y_corridas.md) |
| Consulta y tablero | Menos de 5 s y 10 MB; mismos valores que la consulta | **No corrida.** Requiere Athena y vistas de Gold; este perfil no puede escribir resultados en `athena-results/` | 28/11/2026 (bloqueo verificado; no corrida) | [permisos de Athena](#lo-que-athena-no-deja-hacer-con-este-perfil); [vistas medidas](consultas_tablero_medidas.md) |
| Portal web | La carga aparece en el estado; sin token responde 401 | **No verificada tras el merge.** PR #49 quedó fusionado y CI pasó, pero el CD falló en `configure-aws-credentials`; no hay evidencia de que se desplegara la corrección ni de que ahora responda 401 | 28/11/2026 (bloqueo verificado; no corrida) | [evidencia del 403](portal_403_medido_tras_el_oac.md); [CI de PR #49](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/actions/runs/46221989890); [CD fallido tras PR #49](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/actions/runs/46221989881) |

Resumen tras la corrida de Gold del 28/11: **tres filas cumplen con evidencia medida sobre AWS**
(mínimo privilegio, Silver y el bloqueo de KPI por calidad), **una no cumple y hay que corregirla**
(integridad referencial), **una queda parcial** (conciliación, a falta de Athena), **dos están
probadas en local**, **una está medida sobre réplicas** y **siete esperan** otro modo del job, un
permiso de escritura o una revisión humana.

## Mínimo privilegio, medido el 28/11/2026

Con la clave del usuario `anghelo.alcantara` (rol de gobierno), en la cuenta `765656213018`:

```powershell
aws lambda list-functions --region us-east-1 --profile costagas-gobierno
```

> An error occurred (AccessDeniedException) when calling the ListFunctions operation: User:
> arn:aws:iam::765656213018:user/anghelo.alcantara is not authorized to perform:
> lambda:ListFunctions on resource: * **with an explicit deny in an identity-based policy**:
> arn:aws:iam::765656213018:policy/costagas-base

Es exactamente el criterio de aceptación de la fila: fuera de `us-east-2` la política base niega
explícitamente, no simplemente omite el permiso.

```powershell
aws s3 ls s3://costagas-trujillo-lake-upao-g4-2026/bronze/ --profile costagas-gobierno
```

> An error occurred (AccessDenied) … is not authorized to perform: s3:ListBucket … because no
> identity-based policy allows the s3:ListBucket action

El mismo perfil sí lee `silver/` y `gold/`, que son los prefijos que le corresponden. La
separación por prefijo del ADR 0012 funciona como está diseñada.

## Lo que Athena no deja hacer con este perfil

```powershell
aws athena start-query-execution --work-group costagas-wg --query-string "SELECT count(*) FROM costagas_silver.gastos" --profile costagas-gobierno
```

> An error occurred (InvalidRequestException) … `INSUFFICIENT_PERMISSIONS`: Unable to
> verify/create output bucket costagas-trujillo-lake-upao-g4-2026

El workgroup `costagas-wg` escribe sus resultados en `athena-results/`, y el perfil de gobierno no
tiene `s3:PutObject` sobre ese prefijo. Afecta a tres filas de esta tabla —optimización, consulta y
tablero, y la parte de Athena de la conciliación— y se resuelve agregando `s3:ListBucket` sobre el
bucket y `s3:PutObject`/`GetObject` sobre `athena-results/*` a la política del rol de gobierno.
Mientras tanto, las métricas de calidad salen de `silver/_control/`, que es la fuente oficial.
