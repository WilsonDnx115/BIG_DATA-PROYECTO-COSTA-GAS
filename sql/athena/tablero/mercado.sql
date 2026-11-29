-- B06 · Pagina Mercado del tablero (dashboards/grafana/04_mercado.json).
-- Informe v18, Tabla 4.11: precio propio frente a la competencia, tipo de cambio, eventos de
-- mercado por mes y temas de las resoluciones. Usuario: gerencia y comercial.
--
-- UNA sola consulta por refresco (ADR 0016): los paneles comparten este resultado.
-- Variables: ${anio} y ${mes} definen el mes elegido; la ventana son ese mes y los 11 anteriores.
-- ${producto:sqlstring} entra en el precio propio, que si distingue producto; el contexto de
-- mercado (GDELT, Facilito, BCRP) no tiene producto y por eso no se filtra por el.
--
-- Esto NO es una medicion de la empresa: `mercado_mes` es contexto de la plaza. El precio propio
-- sale de `v_kpi_2`, que si es de la empresa, y por eso van en columnas distintas y nunca se
-- suman entre si.
--
-- Costo: `mercado_mes` esta particionada por anio/mes y la ventana poda particiones.
-- Un mes sin cobertura queda en NULL: el tablero muestra «sin dato», nunca un cero.
WITH ventana AS (
    SELECT anio, mes
      FROM costagas_gold.dim_tiempo
     WHERE anio BETWEEN ${anio} - 1 AND ${anio}
       AND anio * 12 + mes BETWEEN ${anio} * 12 + ${mes} - 11 AND ${anio} * 12 + ${mes}
),
entorno AS (
    SELECT anio, mes,
           MAX(n_eventos_gdelt)       AS n_eventos_gdelt,
           MAX(tono_promedio)         AS tono_promedio,
           MAX(precio_mediano_plaza)  AS precio_mediano_plaza,
           MAX(n_establecimientos)    AS n_establecimientos,
           MAX(tipo_cambio_promedio)  AS tipo_cambio_promedio,
           MAX(n_temas)               AS n_temas
      FROM costagas_gold.mercado_mes
     WHERE anio BETWEEN ${anio} - 1 AND ${anio}
       AND anio * 12 + mes BETWEEN ${anio} * 12 + ${mes} - 11 AND ${anio} * 12 + ${mes}
     GROUP BY anio, mes
),
propio AS (
    SELECT anio, mes,
           SUM(valor_diferencia_soles) AS valor_diferencia_soles,
           SUM(kg_no_explicados)       AS kg_no_explicados
      FROM costagas_gold.v_kpi_2
     WHERE anio BETWEEN ${anio} - 1 AND ${anio}
       AND anio * 12 + mes BETWEEN ${anio} * 12 + ${mes} - 11 AND ${anio} * 12 + ${mes}
       AND ('__all' IN (${producto:sqlstring}) OR producto IN (${producto:sqlstring}))
     GROUP BY anio, mes
)
SELECT format('%04d-%02d', v.anio, v.mes)                  AS periodo,
       v.anio, v.mes,
       e.precio_mediano_plaza,
       e.n_establecimientos,
       e.tipo_cambio_promedio,
       e.n_eventos_gdelt,
       e.tono_promedio,
       e.n_temas,
       p.valor_diferencia_soles,
       p.kg_no_explicados,
       CAST(p.valor_diferencia_soles AS double)
           / NULLIF(p.kg_no_explicados, 0)                 AS precio_implicito_propio
  FROM ventana v
  LEFT JOIN entorno e ON e.anio = v.anio AND e.mes = v.mes
  LEFT JOIN propio  p ON p.anio = v.anio AND p.mes = v.mes
 ORDER BY v.anio, v.mes
