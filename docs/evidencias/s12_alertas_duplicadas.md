# Control de duplicados S12

- **Fecha:** 2026-11-28
- **Fuente:** `costagas_gold.fact_alerta`, Athena `costagas-wg`, particiones 2022-2023.
- **Consulta:** conteo de filas, de `factura_id` distintos y de `id_alerta` distintos de la senal S12,
  y distribucion por `tipo` y ventana.
- **Resultado medido:** 1 796 filas S12, 1 761 `factura_id` distintos, 1 770 `id_alerta` distintos,
  ninguna fila sin `factura_id`. Las 1 796 son `tipo = 'regla'` y caen entre 2022-02 y 2023-07.
- **Lectura:** 53 594 bytes escaneados en dos consultas (0.000054 GB; costo Athena menor a US$ 0.000001).
- **Lo que explican los duplicados:** 35 filas de mas sobre 1 761 facturas, y 26 filas que comparten
  `id_alerta`. El resto de la diferencia frente a las 1 040 facturas emparejadas del informe (3.3) no es
  duplicacion: `cruce_s12` es un `full_outer` de compras (1 495 filas) contra pedidos de tesoreria
  (1 150 filas) y alerta las clases `solo_logistica`, `solo_tesoreria` y `kg_distinto`, de modo que el
  universo alertado es mayor que el de las facturas que si se emparejan.
- **Correccion en codigo:** `paso_modelo_s12` y `paso_modelo_factura` colapsan `modelo_factura` por
  `factura_id` con `deduplicar_facturas` antes de puntuar y de escribir, para que el cruce no genere
  varias filas S12 por factura en las corridas siguientes.
- **Limite de esta evidencia:** las filas historicas no se borraron ni se modificaron a mano. Hay que
  volver a medir los tres conteos despues de desplegar el cambio y correr el modo `evento`; si las filas
  de mas persisten, se requiere una reconciliacion versionada de Iceberg antes del entrenamiento S12.
- **Consecuencia para el modelo:** la etiqueta no esta inflada en el orden que se temia (35 filas sobre
  1 796), asi que el entrenamiento del S12 puede ejecutarse con la correccion desplegada.
