# Recuperación de placas de formato antiguo

- **Medición:** 2026-11-28, lectura en memoria de las fuentes reales en `landing/interno/`.
- **Fuentes contrastadas:** `VENTAS FLOTA 2020.xlsx`, `VENTAS FLOTA 2021.xlsx` y los tres maestros
  declarados en `contracts/unidades.yaml`.
- **Medición posterior a P2:** Athena leyó solo `costagas_silver.ventas_unidad_mes`, agrupó por
  origen y devolvió conteos. Query `788c5691-0b46-4442-a182-b05d810a391b` (3 026 bytes): 223 filas
  con las formas `LDDDDD` o `DDDDDL` en `proyecto` (197 de 2020 y 26 de 2021); 150 tienen
  `placa_norm` (138 y 12), y 73 siguen con `placa_norm` nula (59 y 14). De las nulas, 64 tienen
  forma `LDDDDD` y 9 `DDDDDL`. No se consultó ni imprimió el valor de `proyecto` o de `placa_norm`.
- **Lectura:** el conteo agregado 223 / 150 / 73 coincide con el conteo previo. La salida Silver
  actual no demuestra una recuperación de las 73: `recuperadas_en_silver` es 0 y las 73 siguen
  nulas. Los JSON de control consultados no contienen las métricas
  `placas_formato_antiguo_detectadas` ni `placas_formato_antiguo_recuperadas`; sus controles se
  generaron antes de P2 y no se reejecutó la limpieza en P3. Por eso el resultado se describe como
  filas detectadas / normalizadas / aún nulas en la instantánea Silver observada.
- **Regla desplegada:** `src/common/limpieza.py` admite las dos formas verificadas de seis
  caracteres además de `LLLDDD`. La query agregada guardada en
  `sql/athena/analisis/placas_formato_antiguo.sql` permite repetir el conteo sin exponer valores.
- **Sin unidad asignada:** se contaron 33 proyectos sin dígitos, con 308 456,74 kg. El pipeline los
  conserva sin placa; no se infiere una unidad a partir del texto del proyecto.
- **Combustible:** los 475 registros de combustible de `Ventas E` sin placa permanecen en el
  denominador de calidad, según el contrato.
- **Calidad de placa contra `META_PLACA_VALIDA = 0.98`:** controles Silver actuales: `gastos_flota_2020`
  0.9469; `relacion_unidades` 0.801; `soat_2020` 0.8367; `ventas_flota_2020` filas con placa
  0.9405 y kg con placa 0.984; `ventas_flota_2021` filas con placa 0.6946 y kg con placa 0.7368.
  Los dos orígenes de ventas de unidad tienen menos de 0.98 de filas con placa; algunos orígenes de
  gasto/unidades declaran o miden tasa 0 o 1 y se enumeran en el agregado del reporte de cierre.
  `fact_unidad_mes` tiene 287 filas con `estado_puntaje = calidad_fuente_bloqueada` y
  `alerta_base = false`; KPI 4 no se publica.
