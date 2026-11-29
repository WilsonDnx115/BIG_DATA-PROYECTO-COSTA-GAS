# Insumo para el acta de la decisión sobre EMR (BR15)

- **Fecha de este insumo:** 2026-11-28
- **Lo entrega:** Wilson Mirano Ríos (Ingeniería de datos)
- **Lo pide:** Bruno Ordóñez Gonzales (Coordinación), en su auditoría de cierre del
  28/11/2026 (`docs/coordinacion/auditoria_cierre_coordinacion_2026-11-28.md`, todavía en la rama
  `dev-bruno`, sin fusionar), §4, fila BR15: «la fecha y los acuerdos de la reunión real con
  Wilson».
- **Para qué:** que Coordinación pegue el acta en [actas.md](actas.md) sin tener que reconstruir
  la parte técnica. **El acta la redacta y la firma Coordinación**; esto es solo el material.

## Lo que sí tiene fuente

Todo lo de abajo sale del repositorio, no de la memoria de nadie:

| Hecho | Dónde está |
|---|---|
| La decisión: el patrón MapReduce se ejecuta con Spark SQL en Glue, sin EMR | [ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md), estado **aceptada**, fecha **2026-11-27** |
| Reemplaza al ADR 0014 (EMR transitorio por CLI) | ADR 0029, encabezado «Reemplaza» |
| EMR queda prohibido en todas sus formas, junto con EC2 independiente | `CLAUDE.md`, sección «AWS y costo» |
| Las tres alternativas que se evaluaron | ADR 0029, «Alternativas evaluadas» |
| Por qué se eligió la tercera | ADR 0029, «Criterio» |
| La evidencia de la técnica S3 | las cuatro etapas en el plan físico de [`src/glue/mapreduce_sql.py`](../../src/glue/mapreduce_sql.py) y la igualdad de totales SQL/RDD en `tests/test_mapreduce_sql.py::test_sql_y_rdd_dan_los_mismos_totales` |
| El riesgo que queda abierto | ADR 0029, última consecuencia: si la evaluación exige el binario de Hadoop y no el patrón, hay que reabrir la ruta con el administrador y reemplazar este ADR |

**Las tres alternativas, en una línea cada una**, por si el acta las resume:

1. Mantener vivo el ADR 0014 y pedir al administrador que habilite EMR. Descartada: suma EC2 por
   hora más el recargo de EMR a un tope de US$ 1, y depende de un cambio de plan ajeno al equipo.
2. Presentar una operación sobre RDD de Spark y llamarla Hadoop MapReduce. Descartada: sería una
   evidencia falsa; RDD es una API de Spark, no Hadoop.
3. Ejecutar el patrón con Spark SQL en Glue y documentar la equivalencia etapa por etapa. **Elegida.**

**La equivalencia, etapa por etapa** (ADR 0029, «Criterio»):

| Etapa de MapReduce | Operador en el plan físico |
|---|---|
| `map` | `Project` / `Filter` por fila |
| `combiner` | `HashAggregate` parcial, antes del intercambio |
| `shuffle` | `Exchange hashpartitioning(producto, anio, mes)` |
| `reduce` | `HashAggregate` final |

## Lo que **no** tiene fuente y por eso va en blanco

Un acta registra una reunión que ocurrió. Estos tres datos no están en ningún archivo del
repositorio, así que **no se inventan**: los pone quien estuvo en la reunión.

| Dato | Quién lo confirma |
|---|---|
| Fecha de la reunión | Wilson y Bruno |
| Quiénes asistieron | Wilson y Bruno |
| Si se acordó algo más allá de lo que el ADR ya registra | Wilson y Bruno |

El ADR 0029 lleva fecha **2026-11-27**, que es cuando se escribió la decisión. Eso **no prueba**
que la reunión fuera ese día: es la fecha del documento, no la del acuerdo.

## Borrador del acta, con los huecos marcados

Coordinación copia esto en [actas.md](actas.md), rellena lo que está entre `<< >>` y le pone su
número de acta:

```markdown
### Acta N.º << n >> · << dd/mm/aaaa: la fecha de la reunión, no la del ADR >>

- **Tipo:** revisión de fase
- **Asistentes:** << quiénes estuvieron, de Wilson · Frank · Anghelo · Bruno >>
- **Invitados de la empresa (por cargo):** —

**Temas**

1. El informe v17 dejó de contemplar EMR: la Tabla 2.6b lo descarta porque corre sobre EC2 por
   hora y la política base de la cuenta deniega `ec2:RunInstances`, y la Tabla 2.2c define el
   módulo M5 · MapReduce como Apache Spark 3.5 en AWS Glue.
2. La excepción del ADR 0014 (crear un clúster EMR transitorio por CLI, fuera de CloudFormation)
   nunca se pudo ejecutar por ese mismo bloqueo, y seguía exigiendo una evidencia que ningún
   commit podía producir.
3. Qué evalúa la técnica S3 del curso: el patrón map / combiner / shuffle / reduce, observable en
   el plan físico de Catalyst, y no el binario que lo ejecuta.

**Acuerdos**

| N.º | Acuerdo | Responsable | Fecha límite | Commit |
|---|---|---|---|---|
| 1 | Se adopta el ADR 0029: el patrón MapReduce se ejecuta con Spark SQL en Glue. El ADR 0014 pasa a «reemplazada por 0029» y no se borra | Ingeniería de datos | << >> | ADR 0029 |
| 2 | `CLAUDE.md` pierde la excepción de EMR transitorio y la referencia a `src/mr/`; EMR queda prohibido en todas sus formas | Ingeniería de datos | << >> | ADR 0029 |
| 3 | La evidencia de S3 son las cuatro etapas en el plan físico más la igualdad de totales entre `mapreduce_sql.construir` y `mapear_reducir_rdd`; se guarda en `docs/evidencias/` cuando el job corra en Glue | Ingeniería de datos | << >> | W__ |
| 4 | Si la evaluación exige el binario de Hadoop y no el patrón, se reabre la ruta con el administrador y el ADR 0029 se reemplaza a su vez | Coordinación | << >> | — |
| << 5 >> | << cualquier acuerdo de la reunión que no esté en el ADR >> | | | |

<< Si en la reunión no se acordó nada fuera del ADR, se escribe así: «No hubo acuerdos adicionales
a los que registra el ADR 0029». Un acta puede decir eso; lo que no puede es inventar uno. >>
```

## Lo que esto no resuelve

- **No cierra BR15.** El acta la escribe Coordinación y le faltan los tres datos de arriba.
- **No hay acta previa que revisar:** [actas.md](actas.md) no tiene todavía ninguna entrada
  registrada, así que la sección «Revisión de acuerdos anteriores» de la plantilla queda vacía en
  esta primera.
