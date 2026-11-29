# Insumos medidos para el cierre de resultados

**Corte documental:** 2026-11-29. **Tarea:** A24. **Estado:** borrador parcial; no cierra A24.

Este documento organiza resultados que ya tienen evidencia en el repositorio para apoyar el
informe. No sustituye las fuentes citadas ni atribuye fraude, robo o causa a una alerta. Los
resultados de modelo de F24 y la lectura de Gold posterior a las correcciones de W21 todavía no
están documentados; por eso las hipótesis que dependen de ellos quedan abiertas.

## Estado de las hipótesis

Las definiciones y señales de cada hipótesis vienen de
[`src/common/hipotesis.py`](../../src/common/hipotesis.py). “No evaluable” significa que la
evidencia versionada no permite contrastar la hipótesis; no significa que se haya descartado.

| Hipótesis | Contraste previsto | Evidencia medida disponible | Conclusión que permiten los datos | Estado |
|---|---|---|---|---|
| H1 · Sustracción en ruta o cambio de unidad | Diferencia persistente por unidad; S1, S4, S5, S7 y S8 | La corrida de Gold documenta alertas de S2, S3, S10 y S12; no registra alertas de S7. La medición de `fact_unidad_mes` deja sus 287 filas bloqueadas por calidad. | No se ha medido una diferencia persistente publicable por unidad ni una atribución a sustracción. | No evaluable con la evidencia actual. |
| H2 · Error de registro | Que las diferencias desaparezcan al normalizar placas, RUC y unidades; S1 | Hay reglas de normalización en código, pero las evidencias citadas no presentan una comparación medida antes/después para el mismo universo real. | La implementación de limpieza no demuestra por sí sola cuánto error de registro había ni que la diferencia desaparezca. | Pendiente de contraste medido. |
| H3 · Descalibración de balanzas | Diferencia sistemática por balanza o período | No se encontró en las evidencias de esta entrega una serie real de calibración enlazada con observaciones de producción. | No es posible estimar un sesgo de balanza ni separar su efecto de cobertura o registro. | No evaluable; no afirmar ni descartar. |
| H4 · Efecto de mercado | Contexto mensual y tipo de cambio; S10 | Se documenta la extracción real BCRP 2016–2024 (2 348 períodos) y la corrección de lectura de meses en castellano y rutas externas. La evidencia citada describe que `mercado_mes` quedó vacía antes de la corrección, pero no presenta una medición Gold posterior a ella. | Hay una fuente externa real y código corregido; todavía falta medir su salida posterior y enlazarla con S10 antes de atribuir cambios al mercado. | Parcial; contraste posterior pendiente. |
| H5 · Merma técnica | Diferencia dentro del rango técnico admitido | La evidencia de cobertura de compras y ventas muestra que las fuentes no representan el mismo universo; el KPI 1 y el KPI 2 quedan sin meses publicables. | Los datos disponibles no permiten separar una merma técnica de la falta de cobertura y del desajuste de universos. | No evaluable; no estimar merma con estos cruces. |

## Resultados reales que sí se pueden citar

- **Cruce S12:** tras la corrección de ventana, fecha y llave, la evidencia registra 99 alertas
  S12 distintas y 1 078 filas en `modelo_factura`; el conjunto etiquetado contiene 525 casos de
  clase 0 y 96 de clase 1. Son resultados de reglas y conciliación, no casos confirmados de robo.
  Fuente: [`s12_ventana_modelo_factura.md`](s12_ventana_modelo_factura.md).
- **KPI 1 y KPI 2:** no tienen meses publicables con la cobertura actual. Compras cubre 2020, 2022
  y 2023; ventas cubre 2020 y 2021, y los universos de 2020 tampoco coinciden. No presentar el
  99.5 % anterior como medición de pérdidas. Fuente:
  [`kpi1_cobertura_compras_ventas.md`](kpi1_cobertura_compras_ventas.md).
- **KPI 4 y S9:** permanecen bloqueados por calidad de Silver. Las 287 filas observadas de
  `fact_unidad_mes` tienen `calidad_fuente_bloqueada`; el umbral de calidad no debe relajarse para
  producir una cifra. Fuentes: [`corrida_gold_2026-11-28.md`](corrida_gold_2026-11-28.md) y
  [`calidad_carga_inicial.md`](calidad_carga_inicial.md).
- **Detector de series:** la consulta real de `fact_serie` encontró 227 filas (156 mensuales y 71
  semanales), con estados evaluables y no evaluables diferenciados. El semáforo no convierte esos
  estados en una explicación causal. Fuente:
  [`detector_datos_reales.md`](detector_datos_reales.md).
- **S10:** el cambio de identificador está integrado en `main` por el PR #57. La evidencia citada
  aquí no confirma una regeneración posterior de S10; no borrar filas ni contar la versión vieja
  como resultado de la llave nueva.

No mezclar los 1 796 registros históricos de S12 con las 99 alertas del resultado posterior. La
limpieza descrita en el repositorio está delimitada a S12 y a su ventana documentada; no autoriza
eliminar S10.

## Qué falta para cerrar A24

1. **F24:** incorporar el insumo que entregue Frank y verificar su alcance y procedencia antes de
   resumirlo; este borrador no presupone qué resultados contendrá.
2. **W21:** medir y documentar la salida Gold después de las correcciones externas ya fusionadas;
   el código implementado no reemplaza esa medición.
3. **Decisiones de alcance:** el equipo debe resolver cómo tratar la cobertura del KPI 4; no
   cambiar contratos ni umbrales desde este borrador.
4. **Revisión independiente:** completar la evaluación documental ciega cuando estén disponibles
   los puntajes reales y el procedimiento publicado.
5. **Versión del informe:** confirmar la versión de entrega antes de copiar estos insumos al
   documento final. El `PLAN.md` aún etiqueta A24 para el informe v17.

Por el costo estimado acumulado del job Glue documentado en
[`costos.md`](costos.md), no se propone lanzar otra corrida en este borrador. Cualquier corrida
pendiente requiere revisar primero el presupuesto y la causa de los fallos registrados.
