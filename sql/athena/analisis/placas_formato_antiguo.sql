-- T3: conteo agregado de formas historicas conservadas en Silver.
-- No devuelve ni agrupa los valores de proyecto o placa.
WITH base AS (
  SELECT origen,
         placa_norm,
         regexp_replace(
           regexp_replace(
             regexp_replace(upper(proyecto), '[0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4}', ''),
             '\\([^)]*\\)', ''),
           '\\s+', '') AS compacto
  FROM costagas_silver.ventas_unidad_mes
  WHERE anio BETWEEN 2020 AND 2021
    AND mes BETWEEN 1 AND 12
), limpio AS (
  SELECT origen,
         placa_norm,
         regexp_replace(compacto, '(CAMION|CISTERNA|TRACTO|GRANELERO|LABO|PICK ?UP|CAMIONETA)$', '') AS compacto
  FROM base
), clases AS (
  SELECT origen,
         placa_norm,
         regexp_replace(compacto, '[^A-Z0-9]', '') AS antiguo,
         regexp_like(compacto, '^[A-Z0-9]{3}-?[0-9]{3}$') AS aceptada_v6
  FROM limpio
)
SELECT origen,
       count_if(regexp_like(antiguo, '^([A-Z][0-9]{5}|[0-9]{5}[A-Z])$')) AS detectadas,
       count_if(regexp_like(antiguo, '^([A-Z][0-9]{5}|[0-9]{5}[A-Z])$')
                AND aceptada_v6 AND placa_norm IS NOT NULL) AS aceptadas_v6,
       count_if(regexp_like(antiguo, '^([A-Z][0-9]{5}|[0-9]{5}[A-Z])$')
                AND NOT aceptada_v6 AND placa_norm IS NOT NULL) AS recuperadas_en_silver,
       count_if(regexp_like(antiguo, '^([A-Z][0-9]{5}|[0-9]{5}[A-Z])$')
                AND placa_norm IS NULL) AS aun_sin_placa,
       count_if(regexp_like(antiguo, '^[A-Z][0-9]{5}$') AND placa_norm IS NULL) AS sin_placa_letra_digitos,
       count_if(regexp_like(antiguo, '^[0-9]{5}[A-Z]$') AND placa_norm IS NULL) AS sin_placa_digitos_letra
FROM clases
GROUP BY origen
ORDER BY origen;
