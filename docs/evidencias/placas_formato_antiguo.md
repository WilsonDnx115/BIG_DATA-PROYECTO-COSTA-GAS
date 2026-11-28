# Recuperación de placas de formato antiguo

- **Medición:** 2026-11-28, lectura en memoria de las fuentes reales en `landing/interno/`.
- **Fuentes contrastadas:** `VENTAS FLOTA 2020.xlsx`, `VENTAS FLOTA 2021.xlsx` y los tres maestros
  declarados en `contracts/unidades.yaml`.
- **Resultado agregado:** 73 filas de ventas coinciden con el maestro y no las reconocía el patrón
  vigente; corresponden a 25 identificadores distintos. Se observaron 64 filas con forma
  `LDDDDD` y 9 con forma `DDDDDL` (L = letra, D = dígito). No se conservan valores de celda en
  esta evidencia.
- **Regla aplicada:** `src/common/limpieza.py` acepta esas dos formas de seis caracteres, además
  del formato vigente `LLLDDD`; las filas que no encajan siguen con `placa_norm = null`. La
  transformación registra `placas_formato_antiguo_recuperadas` en el control de Silver.
- **Sin unidad asignada:** se contaron 33 proyectos sin dígitos, con 308 456,74 kg. El pipeline los
  conserva sin placa; no se infiere una unidad a partir del texto del proyecto.
- **Combustible:** los 475 registros de combustible de `Ventas E` sin placa permanecen en el
  denominador de calidad, según el contrato.
- **Límite:** la tasa final de placa válida se vuelve a medir desde `silver/_control/` después de
  desplegar y reprocesar. Esta evidencia no sustituye ese control ni afirma aún el 99,16 % esperado.
