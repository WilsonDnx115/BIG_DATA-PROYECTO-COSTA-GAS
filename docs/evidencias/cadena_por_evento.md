# La cadena por evento, medida de punta a punta · 29/11/2026

- **Fecha:** 2026-11-29, 23:38 a 23:44 UTC. **Region:** `us-east-2`.
- **Que demuestra:** que una escritura en el lago dispara sola el procesamiento hasta Gold, sin que
  nadie lance nada a mano. Es la capa de velocidad del ADR 0031 y la orquestacion por eventos que
  promete el objetivo general del informe.
- **Costo medido:** la corrida de Glue que disparo el evento consumio **535 DPU-segundos** en clase
  STANDARD: `535 x 0.44 / 3 600` = **US$ 0.065**.

## Lo que se hizo

La regla `costagas-silver-actualizado` estuvo **DISABLED** hasta el despliegue de hoy, por diseno: el
parametro `EstadoReglaGold` de `stack.yaml` la deja apagada «durante la carga inicial de los 35
archivos, para no lanzar una corrida por cada lote». Terminada esa carga, se habilito. Desde ese
momento ninguna escritura habia tocado `silver/`, asi que el workflow no tenia corridas: no era un
defecto, era que el disparador no habia tenido ocasion de actuar.

Para comprobarlo sin agregar datos que no existen, se reescribio un objeto que ya estaba en Silver,
bajo uno de los siete prefijos que la regla vigila:

```
aws s3 cp s3://costagas-trujillo-lake-upao-g4-2026/silver/produccion/produccion_diaria/produccion_octubre_2018.parquet \
          s3://costagas-trujillo-lake-upao-g4-2026/silver/produccion/produccion_diaria/produccion_octubre_2018.parquet \
          --metadata-directive REPLACE
```

Eso emite un `Object Created` identico al que produce una carga real, **sin alterar ni una fila**: el
contenido del Parquet es el mismo antes y despues.

## Los tiempos, medidos

| Hora UTC | Tramo | Evidencia |
|---|---|---|
| 23:38:08 | Escritura en `silver/produccion/` | salida del `aws s3 cp` |
| 23:39:08 | **La regla dispara el workflow** `costagas-flujo-gold` | `get-workflow-runs`: primera corrida, estado RUNNING |
| 23:39:43 | El workflow lanza el job, por el disparador `costagas-al-actualizar-silver` | `get-job-runs`: `TriggerName` |
| 23:44:20 | Workflow **COMPLETED**, job **SUCCEEDED** | 535 DPU-s, clase STANDARD |

- **Del evento al workflow: 60 segundos.**
- **Del evento a Gold actualizada: 6 minutos y 12 segundos.**

El job no se lanzo con `start-job-run`: lo lanzo el disparador del workflow, y asi consta en
`TriggerName`. Es la diferencia entre tener la orquestacion escrita y tenerla funcionando.

## Que cambia para el tablero

Las paginas de Grafana y el portal consultan Gold con Athena en cada carga, asi que al terminar la
cadena muestran el estado nuevo sin tocar nada: basta recargar. La cadena completa desde el portal es
la misma con un tramo mas por delante: el navegador pide una URL prefirmada a `costagas-portal-firmar`
—vale 5 minutos, un solo `PUT`, siempre bajo `landing/interno/` y solo con una extension que admita
`contracts/_archivos.yaml`— y escribe directo en S3; de ahi la Lambda de ingesta calcula la huella
SHA-256, escribe Bronze inmutable y `costagas-bronze-to-silver` produce Silver, que es donde empieza
lo medido arriba.

Un archivo ya cargado **no** vuelve a recorrer la cadena: la ingesta lo rechaza por su huella, que es
lo que protege a Bronze de duplicarse.

## Como repetirlo

```
aws glue get-workflow-runs --name costagas-flujo-gold --profile costagas-titular --region us-east-2 \
  --query 'Runs[0].{Estado:Status,Inicio:StartedOn}'

aws glue get-job-runs --job-name costagas-gold-conciliacion --profile costagas-titular \
  --region us-east-2 --query 'JobRuns[0].{Estado:JobRunState,DPU:DPUSeconds,Trigger:TriggerName}'
```

Los siete prefijos que la regla vigila son `silver/compras/`, `silver/ventas/`,
`silver/ventas_unidad/`, `silver/gastos/`, `silver/flota/`, `silver/maestros/` y
`silver/produccion/`. El job tiene `MaxConcurrentRuns = 1`, asi que una rafaga de objetos no abre
corridas en paralelo.
