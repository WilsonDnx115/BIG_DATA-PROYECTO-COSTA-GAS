-- T9: menor desviacion estandarizada absoluta evaluable en ene-2020 a feb-2021.
-- z = ((real - esperado) / esperado) / sigma; comparar con h mensual del modelo.
SELECT grupo,
       count(*) AS observaciones_evaluables,
       count(DISTINCT periodo) AS meses_evaluables,
       min(abs(z)) AS z_abs_min,
       max(abs(z)) AS z_abs_max
FROM costagas_gold.fact_serie
WHERE entidad_tipo = 'unidad'
  AND granularidad = 'mes'
  AND estado <> 'no_evaluable'
  AND z IS NOT NULL
  AND ((anio = 2020 AND mes BETWEEN 1 AND 12)
       OR (anio = 2021 AND mes BETWEEN 1 AND 2))
GROUP BY grupo
ORDER BY grupo;
