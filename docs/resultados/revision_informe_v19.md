# Revisión del informe: qué límites tiene que conservar el v19

- **Fecha:** 2026-11-30
- **Responsable:** Oftcher Anghelo Alcántara Pérez (Calidad y documentación)
- **Qué es:** la revisión que le faltaba a [A24](correcciones_informe_v17.md): contrastar el
  informe contra la matriz de insumos y comprobar que no presente como resultado lo que está
  declarado como no medido.
- **Procedencia:** lectura completa del DOCX disponible (989 párrafos y 98 tablas) y contraste
  línea por línea con la matriz de A24 y las evidencias que cita.

## Antes que nada: el v19 no está donde se pueda revisar

**El informe que se revisó es el v18.** El v19 que menciona la matriz no está en el repositorio ni
en la carpeta compartida del equipo: el único DOCX disponible es
`Informe_BigData_CostaGas_Trujillo_v18.docx`.

Eso deja A24 con una dependencia que no es de redacción sino de entrega: **quien tenga el v19
tiene que ponerlo donde el equipo pueda leerlo**. Mientras no esté, nadie puede afirmar que
conserva sus límites, y esta revisión aplica al v18, que es el que existe.

La buena noticia es que el v18 **sí conserva sus límites**, y bien. Lo que sigue es qué hay que
cuidar para no perderlos al pasar al v19, y las tres cifras que quedaron viejas.

## Lo que el v18 ya dice bien y no se debe perder

Son frases que acotan una cifra. Si el v19 las recorta, el informe pasa a afirmar más de lo
medido:

- **La línea base de mayo de 2020.** Dice «13 578 kg de diferencia en mayo de 2020, entre 1.7 % y
  2.0 % de lo comprado antes de descontar stock y merma, y entre 1.2 % y 1.5 % al descontar la
  merma técnica de referencia de 0.5 %; **una referencia de origen, no una prueba de
  sustracción**». La última oración es el límite.
- **Por qué solo hay un mes.** «Los registros solo permiten un balance integral para mayo de
  2020 […] **un solo mes no permite distinguir si el comportamiento es habitual, estacional o
  atípico**». Conviene reforzarlo con la causa ya medida: compras y ventas solo coinciden en 2020
  ([`kpi1_cobertura_compras_ventas.md`](../evidencias/kpi1_cobertura_compras_ventas.md)).
- **La merma de 0.5 % es una referencia externa**, de Emerson (2019), no una merma medida en la
  planta ([ADR 0027](../adr/0027-merma-tecnica-referencia-de-mercado.md)). El v18 la nombra así
  cada vez que aparece.
- **No hay casos de robo confirmados.** El v18 lo dice como riesgo tratado y apoya el modelo en la
  etiqueta documental de S12. Ninguna alerta se presenta como sustracción.
- **Las metas son metas.** Las Tablas 4.7 y 4.4 traen `≥ 0.70`, `≥ 0.40` y `≥ 0.90` como criterios
  de aceptación con su semana, no como resultados obtenidos.

## Las tres cifras del v18 que ya no son las vigentes

| Dónde | Qué dice el v18 | Qué corresponde en el v19 |
|---|---|---|
| Riesgo de la etiqueta de sustracción | «la etiqueta documental de S12 (**77 discrepancias** verificadas entre tesorería y logística)» | La corrida corregida da **99 alertas** (21 `kg_distinto`, 37 `solo_logistica`, 41 `solo_tesoreria`). Son cortes distintos: etiquetar cuál es cuál y no compararlos como si fueran la misma ejecución |
| Tabla 3.10, fila de Parquet | «Parquet: **440 KB** frente a **2 799 KB** en CSV (6.4 veces menos)», fechada 12/11/2026 | El repositorio no tiene el artefacto que la reproduce. O se cita como **medición histórica del v18** con esa fecha, o se acompaña del script que la rehace. No presentarla como medición nueva |
| Sección 3.7 y Tabla 3.11 | El texto describe la prueba de escalabilidad como ejecutada, con réplicas 1×, 10× y 100× en Lambda y Glue | Las filas de **AWS siguen sin cubrirse** y la casilla W24 está abierta: lo medido es local, hasta 1000×. Separar lo local de lo que exigiría una corrida en Glue |

## Lo que el v19 puede agregar y el v18 todavía no tiene

- **Qué KPI se publica y con cuál etiqueta.** Desde el
  [ADR 0033](../adr/0033-cobertura-de-atribucion-no-bloquea.md): KPI 1 y 2 publicados, **KPI 3
  fuera**, KPI 4 y KPI 5 publicables **siempre con su cobertura** (0.7368 y 0.8010). Está en
  [`bloqueo_kpi_29-11.md`](../evidencias/bloqueo_kpi_29-11.md) y es nuevo respecto del v18.
- **La corrida real de Gold**, con sus conteos por tabla y la advertencia de que una alerta es
  candidata a revisión y no una pérdida
  ([`corrida_gold_2026-11-28.md`](../evidencias/corrida_gold_2026-11-28.md)).
- **El plan de pruebas con resultado por fila**, incluida la prueba de mínimo privilegio, que pasa
  con el *explicit deny* medido ([`pruebas_sistema.md`](../evidencias/pruebas_sistema.md)).

## Una corrección sobre quién hace la revisión ciega

El v18 dice que **la validación documental ciega la conduce Bruno Ordóñez, desde Coordinación**, y
que calidad y documentación **define los robos inyectados del escenario B**. Son dos papeles que
no se pueden juntar en la misma persona sin romper la ceguera de la validación del detector.

Para la **revisión documental de alertas reales** la restricción del protocolo es distinta: pide
alguien distinto del autor del detector. Quien la haga tiene que quedar registrado en
`revision_alerta` con su `revisor_hash`, y el informe debe decir quién fue. Hoy ninguna de las dos
mediciones humanas existe, y eso es lo que mantiene abiertas las filas de precisión documental.

## Lo que esta revisión no hace

No corrige el DOCX ni decide qué versión se entrega: eso es de quien lo redacta. No vio el v19.
Y no valida que las cifras del v18 estén bien calculadas: comprueba que **cada cifra vaya con el
límite que le corresponde**, que es lo que pide A24.
