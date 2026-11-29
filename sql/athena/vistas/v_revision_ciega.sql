-- Revisión ciega: alertas SIN revisar, sin lo que opina el modelo (informe, Tabla 4.11; B08).
-- Protocolo: docs/validacion/protocolo_ciego.md, secciones 4 a 6.
--
-- Qué NO sale de aquí, a propósito:
--   * puntaje, probabilidad y grado_evidencia: si el revisor ve lo que espera el modelo, su
--     juicio deja de ser independiente y la precisión documental que salga de ahí no mide nada;
--   * estado_revision, causa, nivel_evidencia, nota, revisor_hash y revisado_en: la doble
--     revisión exige que el segundo revisor no vea la decisión del primero (sección 8).
-- Qué sale: los hechos del expediente (señal, fecha, unidad, rol, factura, orden SCOP, kg, motivo
-- y fuentes), todos con identificadores seudonimizados como los trae fact_alerta.
--
-- Universo: alertas cuya última revisión en v_alerta es 'pendiente'. S8 no entra: es no
-- resoluble por falta de ventana común (src/signals/catalogo.yaml; protocolo, sección 6).
--
-- Orden: aleatorio y estable durante la semana ISO en curso. La semilla es la semana, así que la
-- lista no se reordena en cada refresco mientras alguien revisa, y cambia el lunes siguiente.
-- `orden_aleatorio` se expone para que la página ordene por él: el orden de una vista no se
-- garantiza a quien la consulta.
CREATE OR REPLACE VIEW costagas_gold.v_revision_ciega AS
SELECT id_alerta, senal, tipo, resolucion, fecha, unidad_id, rol, factura_id, codigo_scop, kg,
       motivo, fuentes, anio, mes,
       date_format(current_date, '%x-%v') AS semana_revision,
       from_big_endian_64(xxhash64(to_utf8(id_alerta || date_format(current_date, '%x-%v'))))
         AS orden_aleatorio
FROM costagas_gold.v_alerta
WHERE estado_revision = 'pendiente'
  AND senal <> 'S8'
