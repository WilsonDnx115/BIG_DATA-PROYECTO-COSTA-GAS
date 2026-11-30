# Insumos de resultados para el informe v19

**Tarea A24 · corte de evidencia: 2026-11-29, segunda actualización · estado: parcial.** F24 ya
generó el informe v19 con cifras medidas. Esta matriz actualiza las recomendaciones tras los
PR #60–#73 y sus evidencias; no modifica el DOCX ni decide por sí sola qué versión se entrega.

Lo que cambió en esta vuelta: ya se sabe **qué KPI se puede publicar y con qué etiqueta**, porque
el [ADR 0033](../adr/0033-cobertura-de-atribucion-no-bloquea.md) resolvió el bloqueo por calidad
que tenía en «sin dato» al KPI 4 y al KPI 5.

Se usan mediciones agregadas de fuentes reales ya registradas en el repositorio. No se incluyen
datos sintéticos, demos, identificadores de personas/unidades ni resultados inferidos. Una alerta
o discrepancia no se describe como robo confirmado.

## Actualización tras F24 y los PR #60–#71

- **Modelo S12 (F24):** ya existe una evaluación real con 621 facturas etiquetadas. En la
  evaluación hacia adelante, el Random Forest obtuvo precisión 0.247, recall 0.317 y PR-AUC 0.314;
  la regla S2+S6 obtuvo precisión 0.278 y el mismo recall. No alcanzó la meta de precisión 0.70,
  no fue promovido y S12 continúa operando por regla. Se pueden reportar estas métricas como
  evaluación temporal del modelo sobre etiquetas disponibles, citando su corte y limitaciones; no
  equivalen a precisión documental revisada por una persona
  ([`s12_primer_entrenamiento.md`](../evidencias/s12_primer_entrenamiento.md)).
- **GDELT y mercado (W21):** la corrida real dejó 109 meses de tipo de cambio en `mercado_mes`
  (ene-2016–nov-2026) y 24 meses con eventos GDELT, 51 997 eventos en total. Esto documenta la
  ingesta y disponibilidad; por sí solo no demuestra que el mercado explique cambios de S10 ni
  cierra H4 ([`bcrp_meses_en_castellano.md`](../evidencias/bcrp_meses_en_castellano.md);
  [`gdelt_2020.md`](../evidencias/gdelt_2020.md)).
- **Validación:** el registro del 29/11 contiene una adjudicación automática por contraste de
  registros (13 confirmadas, 4 descartadas y 13 sin concluir). No fue la revisión ciega firmada
  por una persona. No usarla para afirmar BR19, KPI 5, precisión documental independiente ni
  recuperación ([`revision_documental_29-11.md`](../evidencias/revision_documental_29-11.md)).
- **Grafana:** el PR #64 verificó que el origen Athena funciona y que el resumen muestra datos
  reales de Gold. Esto habilita capturar las páginas reales para BR18/B21; todavía hacen falta las
  capturas de evidencia ([PR #64](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/pull/64)).

## Qué KPI puede entrar al informe, y con qué etiqueta (29/11)

Antes de citar cualquier indicador conviene saber cuál se puede publicar. Medido sobre
`silver/_control/` con `calidad_silver.bloqueos` y la regla del
[ADR 0033](../adr/0033-cobertura-de-atribucion-no-bloquea.md)
([medición](../evidencias/bloqueo_kpi_29-11.md)):

| KPI | Estado | Cómo se cita en el informe |
|---|---|---|
| KPI 1, KPI 2 | publicado | Sin etiqueta de calidad. Su límite es otro y está más abajo: compras y ventas solo coinciden en 2020 |
| KPI 3 | **bloqueado** | **No se publica.** `pedidos_proveedor` incumple `META_KG_EN_RANGO` (`kg_positivo` 0.2352 en PRIMAX): falta el dato, no la cobertura |
| KPI 4 | publicado con cobertura | Siempre **con «cobertura 0.7368»** al lado de la cifra. La limita `ventas_flota_2021` |
| KPI 5 | publicado con cobertura | Siempre **con «cobertura 0.8010»**. La limita `relacion_unidades` |

Tres precisiones para quien redacte:

- **La cobertura no es un margen de error.** Dice sobre qué parte del universo se calculó: el
  26.32 % de las filas del KPI 4 no se puede atribuir a una unidad, pasa a nulo y se cuenta.
- **Un KPI 4 sin su cobertura afirma más de lo medido.** Es la condición con la que se levantó su
  bloqueo; publicarlo pelado revierte la decisión del ADR 0033.
- **El KPI 3 sigue fuera.** No se sustituye con una cifra parcial ni se presenta como cero.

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
  misma ejecución que los 77 o la expectativa de 608. S6 y S10 sí tienen medición posterior: el
  `evento` del 29/11 midió 508 alertas `tipo_cambio_igual_a_1` y 76
  `tipo_cambio_difiere_del_oficial`; S10 dejó 457 filas con 457 IDs distintos. No mezclar estos
  conteos con cortes anteriores y citar la evidencia de la corrida
  ([`bcrp_meses_en_castellano.md`](../evidencias/bcrp_meses_en_castellano.md)).

## Tabla 4.7 · Evaluación del modelo

- Conservar las metas de la tabla como **criterios de aceptación**, separados de resultados.
- F24 ya midió precisión, recall, PR-AUC e intervalos bootstrap del modelo con etiquetas maduras;
  publicar solo las cifras de [`s12_primer_entrenamiento.md`](../evidencias/s12_primer_entrenamiento.md),
  indicando evaluación temporal, tamaño y que el modelo no se promovió. No convertirlas en
  precision@20 documental ni en KPI 5.
- Las 621 filas etiquetadas de `modelo_factura` (525 clase 0 y 96 clase 1) describen el conjunto
  disponible para S12; no equivalen a una revisión independiente ni a una evaluación del modelo.
  Fuente: [`s12_ventana_modelo_factura.md`](../evidencias/s12_ventana_modelo_factura.md).

## Tabla 4.8e · Medidas de operación

- La segunda corrida real, posterior al reemplazo de S12 por 99 alertas, dejó 172 filas medidas en
  `fact_operacion`: 108 de facturas, 56 de unidades y 8 de clientes. Sus ventanas siguen siendo
  distintas, así que no deben sumarse como un total de periodo común
  ([`gold_operacion_corrida.md`](../evidencias/gold_operacion_corrida.md)).
- Para facturas (2022-02 a 2023-07), se midieron 96/96 descuadres en misma carga, 58/95 pagos
  retenidos a tiempo y 4/63 retenciones innecesarias. `precision_alertas` no tiene valor (0/0),
  porque S12 sigue operando por regla y el modelo no fue promovido. Monto retenido y tiempo hasta
  alerta quedan no cubiertos por falta de datos de monto y de registro de cargas.
- No afirmar que se cumple el tiempo extremo a extremo de cinco minutos ni las metas de retención
  sin una medición que las compare expresamente.

## Tabla 4.8h · Validación y aplicación real

- No incorporar resultados de simulación al informe ni usarlos para afirmar desempeño del
  negocio. Esta revisión solicita evidencia real únicamente.
- La parte real disponible para S12 registra 1 078 filas en `modelo_factura`, 621 etiquetas
  maduras (525 clase 0, 96 clase 1) y 457 casos `kg_desconocido` sin etiqueta; además, la alerta
  S12 corregida contiene 99 filas. Son salidas de reglas y conciliación. No miden precision@20,
  falsos positivos ni recuperación de casos confirmados.
- La adjudicación automática de 30 casos del 29/11 no es revisión ciega humana ni refrendo
  independiente. La revisión humana independiente del top 20, la tasa base del control aleatorio y
  la recuperación de los 10 sobrecobros F08 siguen sin resultado validado. Dejarlos como no medidos
  hasta contar con la muestra acordada, documentos y firmas de revisores; no sustituirlos con
  etiquetas de reglas
  ([`pruebas_sistema.md`](../evidencias/pruebas_sistema.md);
  [`protocolo_ciego.md`](../validacion/protocolo_ciego.md)).

## Tabla 6.1b · Cierre de H1–H5

| Hipótesis | Evidencia real disponible | Redacción de cierre recomendada |
|---|---|---|
| H1 · Sustracción en ruta o cambio de unidad | S12 produjo 99 discrepancias estructuradas; no son casos confirmados. Desde el [ADR 0033](../adr/0033-cobertura-de-atribucion-no-bloquea.md), `fact_unidad_mes` **sí tiene medición publicable**, con cobertura 0.7368 ([`bloqueo_kpi_29-11.md`](../evidencias/bloqueo_kpi_29-11.md)); lo que falta no es el indicador, sino la revisión que confirme un caso ([`correccion_defectos_gold_2026-11-28.md`](../evidencias/correccion_defectos_gold_2026-11-28.md)). | **No concluyente.** Hay discrepancias que justifican revisión y ya hay un indicador por unidad citable con su cobertura; no hay confirmación de sustracción, que es lo que cerraría H1. |
| H2 · Error de registro | La evidencia S12 registra 13 filas de `pedidos_proveedor` marcadas `llave_repetida` y documenta filas sin pago/vencimiento y correcciones de fecha/llave. No cuantifica cuánto baja la discrepancia tras normalizar en el mismo universo. | **Parcialmente respaldada como causa de calidad de registro; contribución a las discrepancias no cuantificada.** No atribuirle un porcentaje. |
| H3 · Descalibración de balanzas | No se encontró una serie de calibración enlazada con producción en la evidencia del repositorio. | **No contrastable con la entrega disponible.** No inferir un sesgo de balanza. |
| H4 · Efecto de mercado | La corrida posterior midió 109 meses de tipo de cambio y 24 meses con 51 997 eventos GDELT; S6 tuvo 584 alertas y S10 457 IDs distintos. No hay análisis que enlace esas señales con un efecto de mercado ni datos mensuales de Facilito (404). | **Abierta.** La ingesta está medida; su efecto sobre el negocio no está demostrado y no se debe inferir correlación ni causalidad. |
| H5 · Merma técnica | El KPI 1 y el KPI 2 no tienen meses publicables con la cobertura actual; en 2020 compras de planta y ventas de flota representan universos distintos. El 0.5 % es una referencia técnica externa, no una merma medida en la planta. | **No determinada.** No llamar merma técnica a la diferencia bruta mientras no se comparen universos equivalentes y stock medido. |

Fuentes complementarias: [`kpi1_cobertura_compras_ventas.md`](../evidencias/kpi1_cobertura_compras_ventas.md),
[`calidad_carga_inicial.md`](../evidencias/calidad_carga_inicial.md),
[`bcrp_meses_en_castellano.md`](../evidencias/bcrp_meses_en_castellano.md) y
[`ADR 0027`](../adr/0027-merma-tecnica-referencia-de-mercado.md).

## Dependencias que mantienen A24 abierto

1. F24 ya está cerrado y sus métricas medidas se incorporaron arriba; falta confirmar que el DOCX
   v19 conserva sus límites y referencias.
2. La medición posterior a W21 ya actualiza `mercado_mes`, S6 y S10. H4 sigue abierta porque la
   disponibilidad de esas fuentes no mide su relación con el resultado de negocio.
3. Completar la revisión humana independiente. El formulario ya tiene correcciones de escritura,
   pero la muestra del portal y la que espera el módulo aún difieren; Frank debe acordar un origen
   antes de que una revisión real alimente la línea base
   ([`puente_revision_documental.md`](../evidencias/puente_revision_documental.md)).
4. ~~Alinear el nombre A24 del `PLAN.md` con el informe v19~~. Hecho el 29/11: la fila de A24 en
   [`PLAN.md`](../../PLAN.md) nombra el informe v19 y enlaza este documento.

La decisión sobre qué KPI se publica **ya no es una dependencia**: la cerró el ADR 0033 y su
medición está arriba.

Esta actualización solo reorganiza evidencia ya versionada en `main`; no consultó ni modificó AWS,
no lanzó Glue y no generó datos de prueba.
