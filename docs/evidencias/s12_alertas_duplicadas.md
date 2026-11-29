# Control de duplicados S12

- **Fecha:** 2026-11-29, después del despliegue P2 y la corrida P3.
- **Fuente:** `costagas_gold.fact_alerta`, Athena `costagas-wg`, filtro de particiones 2018-2026.
- **Consulta:** conteos de filas, `factura_id` e `id_alerta` distintos por `senal` y `tipo`, con las
  fechas extrema de cada grupo; la salida no incluye identificadores.
- **Resultado medido:** 1 796 filas S12, 1 761 `factura_id` distintos, 1 770 `id_alerta` distintos,
  ninguna fila sin `factura_id`. Las 1 796 son `tipo = 'regla'` y caen entre 2022-02 y 2023-07;
  P3 no agregó alertas S12 de tipo modelo.
- **Evidencia posterior al despliegue:** run Glue `jr_d9afdc3e644d8692a24aef7f0abc20ff1bf2140bef9a6bc2a4087ab4bdffd0ea`
  (`SUCCEEDED`); query Athena `86515db9-3f52-429a-a32a-0980933a40d8`, 56 790 bytes escaneados.
- **Lo que explican los duplicados:** 35 filas de mas sobre 1 761 facturas, y 26 filas que comparten
  `id_alerta`. El resto de la diferencia frente a las 1 040 facturas emparejadas del informe (3.3) no es
  duplicacion: `cruce_s12` es un `full_outer` de compras (1 495 filas) contra pedidos de tesoreria
  (1 150 filas) y alerta las clases `solo_logistica`, `solo_tesoreria` y `kg_distinto`, de modo que el
  universo alertado es mayor que el de las facturas que si se emparejan.
- **Correccion en codigo:** `paso_modelo_s12` y `paso_modelo_factura` colapsan `modelo_factura` por
  `factura_id` con `deduplicar_facturas` antes de puntuar y de escribir, para que el cruce no genere
  varias filas S12 por factura en las corridas siguientes.
- **Lectura:** las filas históricas no se borraron ni modificaron a mano. El cambio desplegado evita
  volver a producir duplicados al puntuar, pero las filas históricas de tipo regla permanecen en
  Iceberg. La medición posterior al evento confirma que sus tres conteos no cambiaron.
- **Consecuencia para el modelo:** la etiqueta no esta inflada en el orden que se temia (35 filas sobre
  1 796), asi que el entrenamiento del S12 puede ejecutarse con la correccion desplegada.
