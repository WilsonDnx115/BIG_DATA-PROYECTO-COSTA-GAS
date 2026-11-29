-- B09 · Pagina Revision ciega (dashboards/grafana/06_revision_ciega.json).
-- Informe v18, Tabla 4.11: alertas en orden aleatorio, SIN probabilidad, puntaje ni grado de
-- evidencia, con enlace al formulario de revision del portal. Usuario: control interno.
--
-- El orden aleatorio y la ausencia de puntaje son el metodo, no un adorno: si quien revisa ve
-- lo que el modelo opina, su revision deja de ser independiente y la precision documental que
-- salga de ahi no mide nada (docs/validacion/protocolo_ciego.md).
--
-- UNA sola consulta por refresco (ADR 0016). La semilla del orden es el mes elegido, para que
-- la lista no se reordene en cada refresco mientras alguien la esta revisando.
SELECT id_alerta,
       senal,
       tipo,
       resolucion,
       fecha,
       unidad_id,
       rol,
       factura_id,
       codigo_scop,
       kg,
       estado_revision,
       nivel_evidencia,
       revisado_en,
       motivo,
       fuentes,
       anio,
       mes
  FROM costagas_gold.v_alerta
 WHERE anio = ${anio}
   AND mes = ${mes}
   AND ('__all' IN (${rol:sqlstring}) OR rol IN (${rol:sqlstring}))
 ORDER BY from_big_endian_64(xxhash64(to_utf8(id_alerta || CAST(${anio} * 100 + ${mes} AS varchar))))
