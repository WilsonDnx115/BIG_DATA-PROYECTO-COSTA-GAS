-- Reemplazo de las alertas S12 y de modelo_factura tras canonizar el proveedor en la llave
-- (commit 4db08be) y aplicar la ventana S12 en la tabla de modelado.
-- Al cambiar la llave cambia el id_alerta, y el MERGE de --modo evento sumaria las alertas
-- nuevas a las viejas en vez de reemplazarlas. modelo_factura se reconstruye entera en cada
-- corrida, asi que se vacia. Ejecutar en orden, en Athena (motor 3), antes de --modo evento.
-- Las tres consultas de conteo se repiten despues del borrado y despues de la corrida.

-- 1. Conteo de S12 por tipo en la ventana feb-2022 a jul-2023
SELECT tipo, count(*) AS alertas, count(DISTINCT id_alerta) AS ids
FROM costagas_gold.fact_alerta
WHERE senal = 'S12'
  AND ((anio = 2022 AND mes BETWEEN 2 AND 12) OR (anio = 2023 AND mes BETWEEN 1 AND 7))
GROUP BY tipo;

-- 2. S12 fuera de la ventana (debe dar cero filas)
SELECT anio, count(*) AS alertas
FROM costagas_gold.fact_alerta
WHERE senal = 'S12'
  AND NOT ((anio = 2022 AND mes BETWEEN 2 AND 12) OR (anio = 2023 AND mes BETWEEN 1 AND 7))
GROUP BY anio;

-- 3. modelo_factura por clase
SELECT clase_s12, etiqueta_s12, count(*) AS filas
FROM costagas_gold.modelo_factura
WHERE anio BETWEEN 2016 AND 2024
GROUP BY clase_s12, etiqueta_s12
ORDER BY clase_s12;

-- 4. Borrado de las S12 (Iceberg, DELETE por particion)
DELETE FROM costagas_gold.fact_alerta
WHERE senal = 'S12'
  AND ((anio = 2022 AND mes BETWEEN 2 AND 12) OR (anio = 2023 AND mes BETWEEN 1 AND 7));

-- 5. Vaciado de modelo_factura
DELETE FROM costagas_gold.modelo_factura
WHERE anio BETWEEN 2016 AND 2024 OR anio IS NULL;
