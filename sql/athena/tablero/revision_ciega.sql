-- B09 · Pagina Revision ciega (dashboards/grafana/06_revision_ciega.json).
-- Informe, Tabla 4.11: alertas en orden aleatorio, SIN probabilidad, puntaje ni grado de
-- evidencia, con enlace al formulario de revision del portal. Usuario: control interno.
--
-- Lee la vista ciega `v_revision_ciega` (B08), no `v_alerta`: la vista ya quita lo que opina el
-- modelo y lo que decidio un revisor anterior, y deja solo las alertas pendientes sin S8
-- (docs/validacion/protocolo_ciego.md, secciones 4, 5 y 8). Si quien revisa ve el puntaje o la
-- decision previa, su revision deja de ser independiente y la precision documental no mide nada.
--
-- UNA sola consulta por refresco (ADR 0016). El orden es el de la vista: aleatorio y estable
-- durante la semana ISO, para que la lista no se reordene mientras alguien revisa.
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
       motivo,
       fuentes,
       semana_revision,
       anio,
       mes
  FROM costagas_gold.v_revision_ciega
 WHERE anio = ${anio}
   AND mes = ${mes}
   AND ('__all' IN (${rol:sqlstring}) OR rol IN (${rol:sqlstring}))
 ORDER BY orden_aleatorio
