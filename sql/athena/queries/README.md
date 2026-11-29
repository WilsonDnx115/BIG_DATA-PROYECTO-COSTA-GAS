# Consultas de verificación

Consultas que comprueban un hecho sobre los datos ya escritos, no paneles. Cada una dice qué
pregunta responde y cuál es la respuesta esperada; el resultado se guarda en una evidencia de
`docs/evidencias/` con su fecha y su `QueryExecutionId`.

Se corren en el workgroup `costagas-wg`. Las de este directorio leen solo Gold.

| Archivo | Pregunta | Esperado |
|---|---|---|
| `defecto1_huerfanos_unidad_mes.sql` | ¿hay filas de `fact_unidad_mes` cuya unidad no esté en `dim_unidad`? | 0 filas |
| `defecto2_rol_sin_origen.sql` | ¿hay unidades con rol pero sin decir de dónde salió? | 0 filas |
