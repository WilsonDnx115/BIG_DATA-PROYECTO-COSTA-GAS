# `revision_alerta` tiene dos orígenes mezclados, y se distinguen por el hash

- **Fecha:** 2026-11-30
- **Responsable:** Oftcher Anghelo Alcántara Pérez (Calidad y documentación)
- **Procedencia:** las 65 filas de la instantánea actual de
  `gold/revision_alerta`, leídas con el perfil de gobierno (solo lectura). No se escribió nada.
- **Por qué importa:** el KPI 5 y la precisión documental se calculan sobre esta tabla. Si las dos
  vías se suman, una adjudicación automática se presenta como revisión humana.

## Lo que hay

**65 filas sobre 61 alertas distintas**, en dos bloques que se reconocen por la longitud del
`revisor_hash`:

| Vía | Filas | Alertas | Cuándo | `revisor_hash` | Qué trae |
|---|---:|---:|---|---|---|
| **Adjudicación masiva** | 30 | 30 | 29/11 22:43:26, **todas con la misma marca al milisegundo** | 64 caracteres | 30 notas, ningún `evidencia_ref` |
| **Formulario del portal** | 35 | 31 | 30/11 entre 00:31 y 01:15 | 32 caracteres | 17 con `evidencia_ref`, ninguna nota |

**No se superponen**: ninguna alerta tiene las dos vías. 30 alertas solo tienen la masiva y 31
solo la del portal, así que la «última revisión» que toma `v_alerta` es masiva en 30 casos y del
portal en 31.

## Por qué la longitud del hash separa las dos

`src/portal/revision.py` escribe el revisor con `sha256(f"{sal}|{nombre}")[:32]`: **32
caracteres**. Es el único camino que inserta en `revision_alerta` desde el portal.

Las 30 filas del 29/11 traen un hash de **64 caracteres**, que es un SHA-256 sin recortar. No
salieron del formulario. Coinciden en número y en estados con la adjudicación automática por
contraste de registros que ya está descrita en la matriz de A24 (13 confirmadas, 4 descartadas,
13 sin concluir).

Que se distingan es una suerte, no un diseño: **nada en la tabla dice que esas filas no son
humanas**. Un cálculo de KPI 5 sobre `revision_alerta` las contaría igual que las del portal.

## Lo que esto obliga

1. **El KPI 5 todavía no se puede reportar como precisión documental.** De las 61 alertas
   revisadas, 30 lo fueron por una regla, y una regla que contrasta registros no es una persona
   leyendo documentos. Es lo mismo que ya decía la matriz de A24; aquí queda medido.
2. **Las filas masivas necesitan una marca propia**, o salir de la tabla. Mientras dependan de la
   longitud de un hash para distinguirse, cualquiera que sume la tabla se equivoca sin notarlo.
   Es de Ingeniería de datos, que es quien escribe por esa vía.
3. **La revisión del portal sí arrancó**: 35 filas sobre 31 alertas, repartidas en 44 minutos y
   con `evidencia_ref` en 17. Esa parte sí es material para BR19, con dos salvedades: hay 4
   alertas revisadas dos veces, y **29 de las 61 quedaron en `sin_concluir`**, que no es ni
   confirmada ni descartada y no debe contarse como ninguna de las dos.

## Lo que no dice este documento

No dice que las 30 filas masivas estén mal calculadas: dice que **no son una revisión humana** y
que no pueden presentarse como tal. Tampoco juzga las 31 del portal: no sé quién las hizo ni con
qué documentos, y eso lo tiene que declarar quien las firmó, con su nombre en el informe.

## Cómo se reproduce

```powershell
aws s3 cp s3://costagas-trujillo-lake-upao-g4-2026/gold/revision_alerta/data/ .\rev\ --recursive --profile costagas-gobierno
```

Y sobre esos Parquet, agrupar por la longitud de `revisor_hash`.
