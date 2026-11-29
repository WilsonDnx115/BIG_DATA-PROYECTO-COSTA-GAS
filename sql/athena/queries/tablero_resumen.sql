-- B14 v2 · Los cinco KPI de la página Resumen, como cociente de sumas, para conciliar con Python.
-- Pregunta: ¿las fórmulas de sql/athena/tablero/resumen.sql dan, mes a mes, lo mismo que el
-- cálculo en pandas de tests/test_queries_tablero.py? Esperado: los mismos valores (o NULL en los
-- mismos meses), sobre el mismo universo.
--
-- Fórmulas (Tabla 4.10). Las expresiones de las columnas kpi* son IDÉNTICAS a las de resumen.sql;
-- la prueba lo comprueba texto a texto, así que si una cambia, la otra tiene que cambiar con ella.
--   KPI 1 sin merma = (Σ kg_comprados − Σ kg_vendidos) ÷ Σ kg_comprados            (v_kpi_1)
--   KPI 1 con merma = KPI 1 sin merma − merma_tecnica_pct (0.5 %, ADR 0027)         (v_kpi_1)
--   KPI 2 = Σ valor_diferencia_soles                                                (v_kpi_2)
--   KPI 3 = Σ n_con_segundo_registro ÷ Σ n_compras                                  (v_kpi_3)
--   KPI 4 = Σ combustible_soles ÷ (Σ kg ÷ 1000), todos los roles                    (v_kpi_4)
--   KPI 5 = Σ n_confirmadas ÷ Σ n_revisadas                                         (v_kpi_5)
-- Un divisor en cero o nulo da NULL, nunca infinito ni cero. Un mes sin fila en una vista queda en
-- NULL para ese KPI, no en cero.
--
-- Periodo: anio = 2020, el año piloto (ANIO_PILOTO de src/common/config.py; ADR 0003). Filtra por
-- anio en cada vista para que Athena pode las particiones de los hechos (menos de 1 GB).
-- Sin variables de Grafana: se corre tal cual en el workgroup costagas-wg y el resultado se guarda
-- en una evidencia con su fecha y su QueryExecutionId (sql/athena/queries/README.md).
-- Usa solo SQL común a Athena y SQLite (sin format() ni bool_or), para que la prueba corra la
-- misma consulta sin AWS.
WITH k1 AS (
    SELECT anio, mes,
           SUM(kg_comprados)      AS kg_comprados,
           SUM(kg_vendidos)       AS kg_vendidos,
           MAX(merma_tecnica_pct) AS merma_tecnica_pct
      FROM costagas_gold.v_kpi_1
     WHERE anio = 2020
     GROUP BY anio, mes
),
k2 AS (
    SELECT anio, mes, SUM(valor_diferencia_soles) AS valor_diferencia_soles
      FROM costagas_gold.v_kpi_2
     WHERE anio = 2020
     GROUP BY anio, mes
),
k3 AS (
    SELECT anio, mes,
           SUM(n_compras)              AS n_compras,
           SUM(n_con_segundo_registro) AS n_con_segundo_registro
      FROM costagas_gold.v_kpi_3
     WHERE anio = 2020
     GROUP BY anio, mes
),
k4 AS (
    SELECT anio, mes,
           SUM(combustible_soles) AS combustible_soles,
           SUM(kg)                AS kg
      FROM costagas_gold.v_kpi_4
     WHERE anio = 2020
     GROUP BY anio, mes
),
k5 AS (
    SELECT anio, mes,
           SUM(n_revisadas)   AS n_revisadas,
           SUM(n_confirmadas) AS n_confirmadas
      FROM costagas_gold.v_kpi_5
     WHERE anio = 2020
     GROUP BY anio, mes
),
meses AS (
    SELECT anio, mes FROM k1
    UNION SELECT anio, mes FROM k2
    UNION SELECT anio, mes FROM k3
    UNION SELECT anio, mes FROM k4
    UNION SELECT anio, mes FROM k5
)
SELECT v.anio, v.mes,
       CAST(k1.kg_comprados - k1.kg_vendidos AS double)
           / NULLIF(k1.kg_comprados, 0)                                AS kpi1_sin_merma,
       CAST(k1.kg_comprados - k1.kg_vendidos AS double)
           / NULLIF(k1.kg_comprados, 0) - k1.merma_tecnica_pct          AS kpi1_con_merma,
       CAST(k2.valor_diferencia_soles AS double)                        AS kpi2_soles,
       CAST(k3.n_con_segundo_registro AS double) / NULLIF(k3.n_compras, 0) AS kpi3_pct,
       CAST(k4.combustible_soles AS double) / NULLIF(k4.kg / 1000.0, 0) AS kpi4_soles_por_t,
       CAST(k5.n_confirmadas AS double) / NULLIF(k5.n_revisadas, 0)     AS kpi5_pct
  FROM meses v
  LEFT JOIN k1 ON k1.anio = v.anio AND k1.mes = v.mes
  LEFT JOIN k2 ON k2.anio = v.anio AND k2.mes = v.mes
  LEFT JOIN k3 ON k3.anio = v.anio AND k3.mes = v.mes
  LEFT JOIN k4 ON k4.anio = v.anio AND k4.mes = v.mes
  LEFT JOIN k5 ON k5.anio = v.anio AND k5.mes = v.mes
 ORDER BY v.anio, v.mes
