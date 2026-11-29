# 0031 · Arquitectura Lambda y no Kappa

- **Fecha:** 2026-11-28
- **Estado:** aceptada
- **Responsable:** Frank Trelles Díaz

## Contexto

El informe v18 ya separa el procesamiento por lotes del procesamiento por eventos y la consulta
de Gold, pero el repositorio no tenía una decisión que nombrara esa arquitectura y asignara
cada componente a una capa. La planta trabaja por semanas; no necesita mantener un flujo de
streaming encendido para reprocesar el histórico.

## Alternativas evaluadas

1. **Lambda:** una capa batch reprocesa la historia, una capa de velocidad procesa las cargas
   que llegan y una capa de servicio publica las vistas.
2. **Kappa:** un solo flujo de eventos se conserva y se vuelve a procesar mediante un motor de
   streaming continuo.

## Criterio

Se adopta Lambda porque corresponde al flujo que describe y ejecuta el informe v18, permite
reprocesar Silver completo con Glue y deja el procesamiento por archivo en las funciones de
Lambda. Kappa exigiría mantener un registro y un servicio de streaming encendido; la planta
decide por semana y el costo por hora no se justifica para esa frecuencia. La distinción sigue
el modelo de arquitectura Lambda de Marz y Warren (2015) y la propuesta Kappa de Kreps (2014).

| Capa | Componentes Costa Gas | Responsabilidad |
|---|---|---|
| Batch | AWS Glue, Spark e Iceberg; `--modo entrenar` | Reprocesar Silver, actualizar Gold y entrenar/evaluar los modelos MLlib sobre el histórico. |
| Velocidad | S3, Lambda de ingesta y limpieza, EventBridge y `--modo evento` | Procesar los archivos y puntuar las nuevas entidades con el modelo vigente; el modo evento no entrena. |
| Servicio | Athena, Grafana Cloud y portal | Consultar Gold, presentar KPI y alertas y recibir las revisiones del control interno. |

## Consecuencia

El flujo conserva tres modos de Glue con responsabilidades separadas: evento para puntuación,
entrenamiento para recalibrar modelos y operación para medir la Tabla 4.8e. `costagas-silver-actualizado`
permanece deshabilitado durante las corridas controladas A4–A7 para atribuir su costo; se habilita
después de validarlas, conforme al plan del piloto, y entonces se mide la cadena por evento. No se
agrega Kinesis ni otro servicio de streaming. La arquitectura y sus referencias ya aparecen en la
sección 2.1 del informe v18.

## Referencias

- Kreps, J. (2014). *Questioning the Lambda Architecture*. O'Reilly Radar.
  https://www.oreilly.com/radar/questioning-the-lambda-architecture/
- Marz, N., & Warren, J. (2015). *Big Data: Principles and best practices of scalable realtime
  data systems*. Manning.
  https://www.manning.com/books/big-data
