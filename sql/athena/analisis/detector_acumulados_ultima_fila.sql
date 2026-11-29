-- T9: acumulados de la fila mas reciente por unidad; sin exponer entidad_id.
-- Replica la prioridad de granularidad semanal usada por v_semaforo_unidades.
WITH ordenadas AS (
  SELECT entidad_id,
         granularidad,
         estado,
         kg_acumulados,
         soles_acumulados,
         row_number() OVER (
           PARTITION BY entidad_id
           ORDER BY CASE granularidad WHEN 'semana' THEN 0 ELSE 1 END,
                    periodo DESC
         ) AS orden
  FROM costagas_gold.fact_serie
  WHERE entidad_tipo = 'unidad'
    AND anio BETWEEN 2020 AND 2026
    AND mes BETWEEN 1 AND 12
)
SELECT granularidad,
       estado,
       count(*) AS unidades,
       sum(kg_acumulados) AS kg_acumulados,
       sum(soles_acumulados) AS soles_acumulados
FROM ordenadas
WHERE orden = 1
GROUP BY granularidad, estado
ORDER BY granularidad, estado;
