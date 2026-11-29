-- KPI 2 · Valor de la diferencia (S/), por producto y mes (Tabla 4.10).
-- kg no explicados × precio de compra del mes (columna valor_soles de fact_balance_planta).
-- Hereda los supuestos del KPI 1; el tablero suma valor_diferencia_soles después de filtrar.
CREATE OR REPLACE VIEW costagas_gold.v_kpi_2 AS
SELECT producto, anio, mes,
       -- Solo con compras y ventas medidas: sin ventas, todo lo comprado saldria como diferencia
       -- (29/11/2026: 2023 mostraba S/ 2.9 a 4.1 millones por mes con kg_vendidos = 0).
       CASE WHEN mes_completo THEN kg_no_explicados END AS kg_no_explicados,
       CASE WHEN mes_completo THEN valor_soles END      AS valor_diferencia_soles,
       delta_stock_kg IS NULL     AS stock_es_supuesto,
       merma_es_supuesto
FROM costagas_gold.fact_balance_planta
