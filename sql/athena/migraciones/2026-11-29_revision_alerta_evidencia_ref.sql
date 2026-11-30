-- Migracion aplicada el 29/11/2026 a las 19:20 (hora de Lima) sobre costagas_gold.revision_alerta.
--
-- Por que: el PR #69 agrego `evidencia_ref` al DDL (sql/athena/ddl/gold_revision_alerta.sql) y a la
-- funcion `revision` del portal, que el CI de main desplego a las 19:05. Pero el DDL es
-- `CREATE TABLE IF NOT EXISTS`, asi que la tabla ya creada siguio con siete columnas, y el INSERT
-- de src/portal/revision.py nombra `evidencia_ref`: toda revision cargada desde el portal habria
-- fallado. Medido con `SHOW COLUMNS IN costagas_gold.revision_alerta` antes y despues.
--
-- Iceberg agrega la columna al final; el INSERT del portal nombra sus columnas, asi que el orden
-- no importa. Las 30 filas previas quedan con `evidencia_ref` nulo. Escaneo: 0 bytes.
ALTER TABLE costagas_gold.revision_alerta ADD COLUMNS (
  evidencia_ref string COMMENT 'el documento o registro que sostiene la decision; obligatorio en confirmada y descartada, nulo en sin_concluir');
