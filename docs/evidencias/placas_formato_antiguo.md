# Recuperación de placas de formato antiguo

- **Medición:** 2026-11-28, lectura en memoria de las fuentes reales en `landing/interno/`.
- **Fuentes contrastadas:** `VENTAS FLOTA 2020.xlsx`, `VENTAS FLOTA 2021.xlsx` y los tres maestros
  declarados en `contracts/unidades.yaml`.
- **Resultado agregado:** al revisar las hojas de ventas, 223 filas tenían una de las formas
  compactas `LDDDDD` o `DDDDDL` (L = letra, D = dígito). El parser 3+3 ya aceptaba 150; la regla
  nueva recupera las otras 73, que coinciden con el maestro: 64 con forma `LDDDDD` y 9 con forma
  `DDDDDL`. No se conservan valores de celda en esta evidencia.
- **Regla aplicada:** `src/common/limpieza.py` acepta esas dos formas de seis caracteres, además
  del formato vigente `LLLDDD`; las filas que no encajan siguen con `placa_norm = null`. El control
  de Silver separa `placas_formato_antiguo_detectadas` de
  `placas_formato_antiguo_recuperadas`; esta última excluye lo que ya aceptaba el parser 3+3.
- **Sin unidad asignada:** se contaron 33 proyectos sin dígitos, con 308 456,74 kg. El pipeline los
  conserva sin placa; no se infiere una unidad a partir del texto del proyecto.
- **Combustible:** los 475 registros de combustible de `Ventas E` sin placa permanecen en el
  denominador de calidad, según el contrato.
- **Límite:** la tasa final de placa válida se vuelve a medir desde `silver/_control/` después de
  desplegar y reprocesar. Esta evidencia no sustituye ese control ni afirma aún el 99,16 % esperado.
