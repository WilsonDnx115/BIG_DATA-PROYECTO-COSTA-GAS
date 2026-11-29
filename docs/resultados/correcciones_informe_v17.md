# Correcciones de resultados para el informe

**Tarea A24 · corte de evidencia: 2026-11-29 · estado: parcial.** El `PLAN.md` pide preparar
insumos para el informe v17; el documento adjunto para esta revisión es v18 y la captura menciona
una futura v19. Este archivo es la matriz de cambios para el equipo. No modifica el DOCX ni decide
por sí solo qué versión se entrega.

Se usan mediciones agregadas de fuentes reales ya registradas en el repositorio. No se incluyen
datos sintéticos, demos, identificadores de personas/unidades ni resultados inferidos. Una alerta
o discrepancia no se describe como robo confirmado.

## Tabla 3.10 · Optimizaciones y medición

- **Mantener como no medidas** las filas de partition pruning, predicate pushdown, broadcast join,
  `cache()`, data skew, DataFrames frente a RDD, marcadores y bloques GDELT. La fila de
  optimización en el plan de pruebas está marcada **no corrida**: falta el plan físico real de
  Glue y la medición de bytes en Athena ([`pruebas_sistema.md`](../evidencias/pruebas_sistema.md);
  [`tecnicas_curso.md`](../tecnicas_curso.md) acredita implementación, no tiempos medidos).
- El v18 informa 440 KB frente a 2 799 KB para Parquet/CSV, con metadatos del 12/11/2026. El
  repositorio no contiene el artefacto que reproduce esa comparación. Si se conserva, citarla como
  medición histórica del v18 y agregar su soporte reproducible; no presentarla como resultado nuevo.
- **No completar huecos con estimaciones de rendimiento.** Los tiempos sin corrida real deben
  quedar fuera de la columna de resultados.

## Tabla 3.11 · Escalabilidad

- Las filas de AWS siguen **no cubiertas**: el repositorio no tiene un punto de entrada que lea
  las réplicas de escala; ningún job de Glue las consume ([`escalabilidad.md`](../evidencias/escalabilidad.md)).
- No llevar al informe cifras de escalado local: corresponden a réplicas y no a los 35 archivos
  reales. Tampoco presentarlas como una medición AWS.
- El historial consultado en AWS contiene 27 corridas del job Gold, pero no una corrida de la
  prueba W24. Su costo calculado por DPUSeconds es aproximadamente US$1.1214 para ese job; es una
  estimación, no un cargo de facturación ([`costos.md`](../evidencias/costos.md)). No se propone
  iniciar Glue mientras ese monto y el tope del proyecto no se reconcilien.

## Tabla 4.4 · Línea base técnica

- Mantener las metas como metas, separadas de resultados observados.
- Incorporar con fecha y procedencia los agregados actuales: `fact_serie` tiene 227 filas (156
  mensuales y 71 semanales); su semáforo derivado clasifica 6 rojas, 18 verdes y 0 ámbar. Los
  estados no evaluables se distinguen en la fuente y no deben contarse como evaluaciones verdes
  ([`detector_datos_reales.md`](../evidencias/detector_datos_reales.md)).
- Para S12, no mezclar tres cortes distintos: 77 era la línea base del v18; 608 fue una expectativa
  antes de corregir además ventana y fecha; la medición posterior registra 99 alertas (21
  `kg_distinto`, 37 `solo_logistica` y 41 `solo_tesoreria`), con 99 identificadores distintos
  ([`s12_alertas_duplicadas.md`](../evidencias/s12_alertas_duplicadas.md),
  [`s12_ventana_modelo_factura.md`](../evidencias/s12_ventana_modelo_factura.md)). Presentar las
  99 como la corrida corregida más reciente y etiquetar su corte; no compararla como si fuera la
  misma ejecución que los 77 o la expectativa de 608. No actualizar los conteos de S2, S3, S6, S7
  o S10 sin una medición nueva comparable. El último `evento` visible en el metadato AWS empezó a
  las 01:47 de Lima ([`costos.md`](../evidencias/costos.md)); el [PR #57](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/pull/57)
  se integró después, a las 02:13. No hay evidencia de una corrida posterior a esa integración.

## Tabla 4.7 · Evaluación del modelo

- Conservar los valores de esta tabla como **criterios de aceptación**, no como logros.
- No publicar precision@20, recuperación, RMSE, AUC, PR-AUC, estabilidad ni intervalos bootstrap
  como resultados: la validación documental real está registrada como no ejecutada y falta la
  evaluación F24 ([`pruebas_sistema.md`](../evidencias/pruebas_sistema.md)).
- Las 621 filas etiquetadas de `modelo_factura` (525 clase 0 y 96 clase 1) describen el conjunto
  disponible para S12; no equivalen a una revisión independiente ni a una evaluación del modelo.
  Fuente: [`s12_ventana_modelo_factura.md`](../evidencias/s12_ventana_modelo_factura.md).

## Tabla 4.8e · Medidas de operación

- Sí puede informarse que la corrida real dejó 172 filas en `fact_operacion`, 11 medidas y tres
  tramos: facturas (18 filas por medida, feb-2022 a jul-2023), unidades (14, ene-2020 a feb-2021)
  y clientes (3, may-2020 a abr-2024); 68 filas incluyen nota. No hay una ventana común para sumar
  los tres tramos ([`gold_operacion_corrida.md`](../evidencias/gold_operacion_corrida.md)).
- Identificar como **histórico** el tramo de facturas: esa corrida usó las 1 796 alertas S12 con
  la llave anterior. No copiar sus precision/retenciones como medida vigente después del cambio
  S12. Los tramos de unidades y clientes no dependen de S12, según la misma evidencia.
- No afirmar que se cumple el tiempo extremo a extremo de cinco minutos ni las metas de retención
  sin una medición que las compare expresamente.

## Tabla 4.8h · Validación y aplicación real

- No incorporar resultados de simulación al informe ni usarlos para afirmar desempeño del
  negocio. Esta revisión solicita evidencia real únicamente.
- La parte real disponible para S12 registra 1 078 filas en `modelo_factura`, 621 etiquetas
  maduras (525 clase 0, 96 clase 1) y 457 casos `kg_desconocido` sin etiqueta; además, la alerta
  S12 corregida contiene 99 filas. Son salidas de reglas y conciliación. No miden precision@20,
  falsos positivos ni recuperación de casos confirmados.
- La revisión ciega del top 20 y la recuperación de los 10 sobrecobros F08 no tienen resultado
  documentado. Dejarlos como no medidos hasta contar con la revisión independiente y sus fuentes,
  no sustituirlos con etiquetas de reglas
  ([`pruebas_sistema.md`](../evidencias/pruebas_sistema.md);
  [`protocolo_ciego.md`](../validacion/protocolo_ciego.md)).

## Tabla 6.1b · Cierre de H1–H5

| Hipótesis | Evidencia real disponible | Redacción de cierre recomendada |
|---|---|---|
| H1 · Sustracción en ruta o cambio de unidad | S12 produjo 99 discrepancias estructuradas; no son casos confirmados. Las 287 filas observadas de `fact_unidad_mes` conservan el bloqueo de calidad ([`correccion_defectos_gold_2026-11-28.md`](../evidencias/correccion_defectos_gold_2026-11-28.md)). | **No concluyente.** Hay discrepancias que justifican revisión; no hay confirmación de sustracción ni una medición publicable por unidad que cierre H1. |
| H2 · Error de registro | La evidencia S12 registra 13 filas de `pedidos_proveedor` marcadas `llave_repetida` y documenta filas sin pago/vencimiento y correcciones de fecha/llave. No cuantifica cuánto baja la discrepancia tras normalizar en el mismo universo. | **Parcialmente respaldada como causa de calidad de registro; contribución a las discrepancias no cuantificada.** No atribuirle un porcentaje. |
| H3 · Descalibración de balanzas | No se encontró una serie de calibración enlazada con producción en la evidencia del repositorio. | **No contrastable con la entrega disponible.** No inferir un sesgo de balanza. |
| H4 · Efecto de mercado | La extracción real BCRP contiene 2 348 periodos de 2016–2024; el lector de meses castellanos y las rutas externas se corrigieron en código. No hay medición Gold posterior a esas correcciones en la evidencia revisada. | **Abierta.** La fuente existe, pero todavía no se midió su salida corregida junto con S10/mercado para contrastar un efecto mensual. |
| H5 · Merma técnica | El KPI 1 y el KPI 2 no tienen meses publicables con la cobertura actual; en 2020 compras de planta y ventas de flota representan universos distintos. El 0.5 % es una referencia técnica externa, no una merma medida en la planta. | **No determinada.** No llamar merma técnica a la diferencia bruta mientras no se comparen universos equivalentes y stock medido. |

Fuentes complementarias: [`kpi1_cobertura_compras_ventas.md`](../evidencias/kpi1_cobertura_compras_ventas.md),
[`calidad_carga_inicial.md`](../evidencias/calidad_carga_inicial.md),
[`bcrp_meses_en_castellano.md`](../evidencias/bcrp_meses_en_castellano.md) y
[`ADR 0027`](../adr/0027-merma-tecnica-referencia-de-mercado.md).

## Dependencias que mantienen A24 abierto

1. Incorporar F24 de Frank y sus fuentes; no completar métricas de evaluación por inferencia.
2. Obtener una medición real de Gold posterior a W21 para `mercado_mes`, S6 y S10. El último
   `evento` observado en AWS es anterior a la integración del PR #57 que corrigió la llave S10.
3. Completar la revisión documental independiente para las métricas que la exigen.
4. Confirmar si el siguiente documento de entrega será v19, dado que el plan A24 todavía nombra
   v17 y el archivo recibido es v18.

La consulta AWS de este corte fue solo `get-job-runs`; no escribió en Gold, no lanzó Glue y no
generó datos de prueba.
