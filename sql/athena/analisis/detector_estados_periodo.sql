-- T9: estado del detector por granularidad para unidades, con filtro de particiones.
SELECT granularidad,
       estado,
       count(*) AS filas,
       count(DISTINCT periodo) AS periodos
FROM costagas_gold.fact_serie
WHERE entidad_tipo = 'unidad'
  AND anio BETWEEN 2020 AND 2026
  AND mes BETWEEN 1 AND 12
GROUP BY granularidad, estado
ORDER BY granularidad, estado;
