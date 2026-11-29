-- Defecto 1 de la corrida del 28/11/2026: integridad referencial de fact_unidad_mes (AR05).
--
-- Pregunta: ¿queda alguna fila del hecho cuya unidad no exista en la dimension?
-- Esperado: CERO filas. La corrida del 28/11 dejo 45 filas de 10 unidades, porque
-- `dim_unidad` no veia las placas de `gastos` ni de `ventas_unidad_mes`.
-- Corregido en `src/glue/dimensiones.py` (commit 2ec71eb).
--
-- Filtra por anio y mes aunque la pregunta sea global: los hechos estan particionados
-- por anio/mes y sin filtro Athena lee todas las particiones.
SELECT h.anio,
       h.mes,
       h.unidad_id,
       count(*) AS filas
  FROM costagas_gold.fact_unidad_mes h
  LEFT JOIN costagas_gold.dim_unidad u
    ON u.placa_norm = h.unidad_id
 WHERE u.placa_norm IS NULL
 GROUP BY h.anio, h.mes, h.unidad_id
 ORDER BY h.anio, h.mes, h.unidad_id
