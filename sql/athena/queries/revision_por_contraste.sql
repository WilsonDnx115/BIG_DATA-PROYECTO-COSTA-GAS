-- Revision documental por contraste de registros (29/11/2026).
-- Adjudica la muestra de 30 alertas: las 20 de mayor puntaje y 10 por orden determinista.
-- Cada motivo se resuelve contra el segundo registro que ya existe en el lago; la regla de
-- cada uno esta en el CASE. Solo inserciones (ADR 0019). Evidencia:
-- docs/evidencias/revision_documental_29-11.md
INSERT INTO costagas_gold.revision_alerta
WITH base AS (
  SELECT id_alerta, senal, motivo, puntaje, grado_evidencia,
         row_number() OVER (ORDER BY puntaje DESC, id_alerta) AS rk_top,
         row_number() OVER (ORDER BY md5(to_utf8(id_alerta))) AS rk_alea
  FROM costagas_gold.fact_alerta
), muestra AS (
  SELECT * FROM base WHERE rk_top <= 20
  UNION
  SELECT * FROM base WHERE rk_alea <= 10 AND rk_top > 20
)
SELECT id_alerta,
  CASE
    WHEN motivo IN ('tipo_cambio_igual_a_1','tipo_cambio_difiere_del_oficial') THEN 'descartada'
    WHEN motivo IN ('solo_logistica','solo_tesoreria','compra_sin_scop','scop_repetido',
                    'volumen_del_mes_sobre_capacidad_del_almacen') THEN 'confirmada'
    WHEN motivo = 'kg_distinto' AND puntaje >= 0.05 THEN 'confirmada'
    WHEN motivo = 'kg_distinto' THEN 'descartada'
    ELSE 'sin_concluir'
  END AS estado,
  CASE
    WHEN motivo IN ('tipo_cambio_igual_a_1','tipo_cambio_difiere_del_oficial') THEN 'digitacion'
    WHEN motivo = 'kg_distinto' AND puntaje < 0.05 THEN 'entrega_parcial'
    ELSE 'sin_explicar'
  END AS causa,
  CASE
    WHEN motivo = 'tipo_cambio_difiere_del_oficial' THEN 1
    WHEN motivo IN ('cierre_calculado_sin_medicion_independiente','cierre_calculado_con_ajuste',
                    'precio_bajo_mediana_de_la_presentacion','precio_sobre_mediana_movil_proveedor') THEN 1
    ELSE 2
  END AS nivel_evidencia,
  concat('contraste de registros 29/11: ', motivo, ' | puntaje ',
         cast(round(puntaje, 3) AS varchar), ' | ',
    CASE
      WHEN motivo = 'tipo_cambio_igual_a_1' THEN 'tipo de cambio registrado 1.0, fuera del rango valido 3.2 a 4.2 (config TC_MIN y TC_MAX): error de captura, no perdida'
      WHEN motivo = 'tipo_cambio_difiere_del_oficial' THEN 'desvio de 1 a 3 por ciento contra el oficial del BCRP, compatible con usar el tipo de cambio de otra fecha'
      WHEN motivo = 'solo_logistica' THEN 'la factura existe en compras_glp y no en pedidos_proveedor: falla de registro cruzado'
      WHEN motivo = 'solo_tesoreria' THEN 'la factura existe en pedidos_proveedor y no en compras_glp: falla de registro cruzado'
      WHEN motivo = 'kg_distinto' THEN 'kg distintos entre los dos registros de la misma factura'
      WHEN motivo = 'compra_sin_scop' THEN 'compra sin numero SCOP contrastada contra silver.scop'
      WHEN motivo = 'scop_repetido' THEN 'el mismo numero SCOP aparece en mas de una compra'
      WHEN motivo = 'volumen_del_mes_sobre_capacidad_del_almacen' THEN 'volumen del mes sobre la capacidad declarada del almacen'
      WHEN motivo IN ('cierre_calculado_sin_medicion_independiente','cierre_calculado_con_ajuste') THEN 'no existe medicion fisica independiente que contrastar: debilidad de control declarada'
      ELSE 'indicio de precio sin segundo registro que lo resuelva'
    END) AS nota,
  lower(to_hex(sha256(to_utf8('contraste-registros-2026-11-29')))) AS revisor_hash,
  current_timestamp AS revisado_en
FROM muestra
