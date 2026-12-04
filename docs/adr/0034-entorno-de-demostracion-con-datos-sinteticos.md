# 0034 · La demostración corre en el mismo pipeline, sobre `scaletest/`

- **Fecha:** 2026-12-02
- **Estado:** aceptada
- **Responsable:** Frank Trelles Díaz (Análisis y modelado)

## Contexto

Para mostrar el sistema funcionando hay que subir un archivo en el portal y ver cómo cambian las
capas y las alertas. Con el lago de la empresa eso no se puede hacer con datos de prueba: un libro
sintético lleva el nombre de archivo que reconoce el contrato, así que su Parquet **reemplazaría**
el de la empresa en Silver, y `fact_alerta` mezclaría alertas inventadas con las medidas. La regla
del proyecto es que los datos sintéticos solo viven en las pruebas y en `scaletest/`.

## Alternativas evaluadas

1. **Subir datos sintéticos al lago real y borrarlos después.** Descartada: Bronze es inmutable y
   el reemplazo en Silver ya ocurrió cuando alguien se acuerda de borrar.
2. **Una columna que marque la fila sintética.** Descartada por lo mismo que en el
   [ADR 0026](0026-replicas-de-escala-en-sim-escala.md): basta una consulta que olvide el filtro.
3. **Un segundo stack completo.** Descartada: duplica funciones, roles y jobs, y lo que se
   demostraría sería una copia, no el sistema.
4. **El mismo pipeline con otro lago, dentro de `scaletest/`.** Elegida.

## Criterio

- **Un solo código.** Las funciones de ingesta y limpieza, el job `costagas-gold-conciliacion`, los
  DDL y las vistas son los mismos. Solo cambian el prefijo y la base del catálogo.
- **El entorno sale de la ruta, no de un parámetro suelto.** [`src/common/entorno.py`](../../src/common/entorno.py)
  deriva las bases a partir de `LAKE_URI`. No existe la combinación de leer datos sintéticos y
  escribir en el Gold de la empresa.
- **La barrera está en los dos sentidos.** Los libros generados llevan una marca en las propiedades
  del archivo y la ingesta del lago real los rechaza (`sintetico_rechazado`) antes de copiarlos.
- **Se limpia solo.** El bucket ya borraba `scaletest/` a los 3 días.

`scaletest/` y no `sim/`: las réplicas de `sim/escala/` solo miden tiempos y no deben disparar nada.
La demostración necesita lo contrario, recorrer la cadena completa por eventos.

| | Empresa | Demostración |
|---|---|---|
| Entrada | `landing/interno/` | `scaletest/landing/interno/` |
| Capas | `bronze/`, `silver/`, `gold/` | las mismas bajo `scaletest/` |
| Catálogo | `costagas_silver`, `costagas_gold` | `costagas_demo_silver`, `costagas_demo_gold` |
| Disparo de Gold | `costagas-flujo-gold` | `costagas-flujo-demo` |
| Modos del job | todos | solo `evento`: puntúa, no entrena |

## Consecuencia

- [`src/sim/demo.py`](../../src/sim/demo.py) genera tres entregas con el formato de los contratos: una
  historia sin anomalías y dos entregas acumulativas con un número **conocido** de anomalías por señal.
  La segunda se sube encima de la primera, así que la demostración se puede repetir sin vaciarla.
  [`tests/test_demo.py`](../../tests/test_demo.py) comprueba que las reglas y el detector devuelven
  exactamente esas.
- El portal ofrece «Datos de la empresa» o «Demostración», con un aviso visible mientras está en
  demostración. La revisión de alertas y los KPI de la empresa no aparecen en ese modo.
- El calibrado del detector se copia del lago real: es un parámetro del método, no un dato.
- La demostración no corre los modelos complementarios ni escribe evidencia, y **sus cifras no son
  resultados del negocio**: no van a `docs/evidencias/`, al informe ni a los tableros de Grafana.
- `python -m src.sim.demo preparar` deja la historia cargada. Si pasan más de 3 días hay que
  repetirlo, porque el ciclo de vida del bucket ya la borró.
- Costo: una corrida de Gold por entrega, con 2 trabajadores G.1X, la misma tarifa que la real.
