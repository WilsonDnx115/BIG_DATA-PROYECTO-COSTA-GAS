-- WP 0.8 / A11. Métricas de priorización y disponibilidad de revisión documental.
-- Acotar siempre por particiones anio/mes. Ajustar el periodo al corte evaluado.
-- La tabla revision_alerta no almacena evidencia_ref ni identidad del autor del modelo;
-- por ello la precisión documental se deja NULL hasta conciliar el expediente externo.
WITH alertas AS (
  SELECT id_alerta, senal, fecha, puntaje, grado_evidencia, anio, mes
  FROM costagas_gold.fact_alerta
  WHERE (anio = 2022 AND mes BETWEEN 1 AND 12)
     OR (anio = 2023 AND mes BETWEEN 1 AND 12)
), puntajes AS (
  SELECT *,
         rank() OVER (PARTITION BY senal ORDER BY puntaje ASC) AS rango_puntaje,
         count(*) OVER (PARTITION BY senal, puntaje) AS empates,
         count(*) OVER (PARTITION BY senal) AS n_senal,
         CASE grado_evidencia WHEN 'alto' THEN 2 WHEN 'medio' THEN 1
              WHEN 'indicio' THEN 0 ELSE NULL END AS grado_orden
  FROM alertas
), priorizadas AS (
  SELECT *,
         (rango_puntaje + (empates - 1) / 2.0) / n_senal AS percentil_senal
  FROM puntajes
), ultima_revision AS (
  SELECT id_alerta, estado,
         row_number() OVER (PARTITION BY id_alerta ORDER BY revisado_en DESC) AS orden
  FROM costagas_gold.revision_alerta
), con_revision AS (
  SELECT p.*, r.estado AS estado_revision
  FROM priorizadas p
  LEFT JOIN ultima_revision r ON r.id_alerta = p.id_alerta AND r.orden = 1
), top20 AS (
  SELECT * FROM con_revision
  ORDER BY grado_orden DESC, percentil_senal DESC, fecha DESC, id_alerta ASC
  LIMIT 20
), resumen AS (
  SELECT count(*) AS alertas_periodo,
         (SELECT count(*) FROM top20) AS top_disponibles,
         (SELECT count(*) FROM top20 WHERE estado_revision IN ('confirmada', 'descartada')) AS top_revisadas_operativas,
         (SELECT count(*) FROM top20 WHERE estado_revision = 'confirmada') AS top_confirmadas_operativas
  FROM alertas
)
SELECT alertas_periodo, top_disponibles, top_revisadas_operativas,
       top_confirmadas_operativas,
       CAST(NULL AS DOUBLE) AS precision_top20_documental,
       CAST(NULL AS DOUBLE) AS tasa_base_control_aleatorio,
       CAST(NULL AS DOUBLE) AS recuperacion_casos_conocidos,
       'pendiente: evidencia independiente y muestra de control no están en Gold' AS limitacion
FROM resumen
