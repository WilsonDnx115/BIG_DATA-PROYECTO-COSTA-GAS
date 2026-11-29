-- Figura de volumen por señal del informe. Salida agregada, sin identificadores.
-- Acotar siempre por particiones anio/mes al periodo presentado.
SELECT anio, mes, senal, count(*) AS alertas
FROM costagas_gold.fact_alerta
WHERE (anio = 2022 AND mes BETWEEN 1 AND 12)
   OR (anio = 2023 AND mes BETWEEN 1 AND 12)
GROUP BY anio, mes, senal
ORDER BY anio, mes, senal
