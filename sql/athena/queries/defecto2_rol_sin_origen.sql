-- Defecto 2 de la corrida del 28/11/2026: procedencia del rol en dim_unidad.
--
-- El rol sale del maestro cuando su clase o su uso lo nombran; si no, del movimiento que
-- hizo la unidad. `rol_origen` deja escrito cual de los dos fue: `maestro`, `movimiento`
-- o `movimiento_ambiguo` cuando la misma placa compro a granel y vendio por unidad, caso
-- en el que el rol queda NULO a proposito (no es evaluable, que no es lo mismo que
-- elegirle un rol).
--
-- Dos preguntas en una:
--   a) ¿hay rol sin procedencia?            esperado: 0 filas
--   b) ¿hay procedencia incoherente?        esperado: 0 filas
-- La dimension no esta particionada y pesa kilobytes: no necesita filtro de particion.
SELECT 'rol sin procedencia'        AS problema, count(*) AS filas
  FROM costagas_gold.dim_unidad
 WHERE rol IS NOT NULL AND rol_origen IS NULL
UNION ALL
SELECT 'ambiguo con rol asignado'   AS problema, count(*) AS filas
  FROM costagas_gold.dim_unidad
 WHERE rol_origen = 'movimiento_ambiguo' AND rol IS NOT NULL
UNION ALL
SELECT 'procedencia desconocida'    AS problema, count(*) AS filas
  FROM costagas_gold.dim_unidad
 WHERE rol_origen NOT IN ('maestro', 'movimiento', 'movimiento_ambiguo')
