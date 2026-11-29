-- T9: conteo por semaforo replicando la vista, filtrado por particiones de ambas tablas.
WITH serie AS (
  SELECT entidad_id AS unidad_id,
         granularidad,
         periodo,
         estado,
         row_number() OVER (
           PARTITION BY entidad_id
           ORDER BY CASE granularidad WHEN 'semana' THEN 0 ELSE 1 END,
                    periodo DESC
         ) AS orden
  FROM costagas_gold.fact_serie
  WHERE entidad_tipo = 'unidad'
    AND anio BETWEEN 2020 AND 2026
    AND mes BETWEEN 1 AND 12
), ultimo_mes AS (
  SELECT unidad_id,
         senales,
         n_senales,
         row_number() OVER (
           PARTITION BY unidad_id ORDER BY anio DESC, mes DESC
         ) AS orden
  FROM costagas_gold.fact_unidad_mes
  WHERE anio BETWEEN 2020 AND 2026
    AND mes BETWEEN 1 AND 12
), clasificada AS (
  SELECT CASE
           WHEN s.estado = 'rojo'
             OR (contains(u.senales, 'S9') AND u.n_senales >= 2) THEN 'rojo'
           WHEN s.estado = 'ambar' THEN 'ambar'
           ELSE 'verde'
         END AS semaforo
  FROM serie s
  LEFT JOIN ultimo_mes u
    ON u.unidad_id = s.unidad_id AND u.orden = 1
  WHERE s.orden = 1
)
SELECT semaforo, count(*) AS unidades
FROM clasificada
GROUP BY semaforo
ORDER BY semaforo;
