# Actas del equipo

Proyecto Costa Gas Trujillo · mantiene: Coordinación (Bruno Ordóñez Gonzales).

Una entrada por reunión, la más reciente arriba. Se registra lo que de verdad se acordó en la
reunión; un acuerdo que cambia el diseño lleva además su ADR en `docs/adr/`.

## Reglas

- **Asistentes:** solo los nombres del equipo (Wilson, Frank, Anghelo, Bruno). Las personas de la
  empresa se anotan por cargo («gerencia de planta», «tesorería»), nunca por nombre, DNI ni RUC.
- **Acuerdos:** cada uno con un responsable y una fecha límite. Si toca un commit del plan, se
  cita su ID (por ejemplo, «F06»).
- **Sin datos:** no se copian cifras de los datos reales ni contenido de `data/raw/`; se enlaza la
  evidencia en `docs/evidencias/`.
- **Seguimiento:** al empezar cada reunión se revisan los acuerdos abiertos del acta anterior y se
  marca su estado.
- **Validación ciega:** el cierre semanal (sección 9 de `docs/validacion/protocolo_ciego.md`) se
  anota aquí: tamaño de la muestra, revisadas, KPI 5, acuerdo entre revisores, pendientes y la
  declaración de que no se consultó el puntaje.

## Acuerdos abiertos

| N.º | Acuerdo | Responsable | Fecha límite | Acta | Estado |
|---|---|---|---|---|---|
| 1.3 | Guardar en `docs/evidencias/` la evidencia de la técnica S3: las cuatro etapas del plan físico y la igualdad de totales entre `mapreduce_sql.construir` y `mapear_reducir_rdd` | Ingeniería de datos (Wilson) | con la próxima corrida de Glue | N.º 1 | en curso |
| 1.4 | Si la evaluación exige el binario de Hadoop y no el patrón, reabrir la ruta con el administrador y reemplazar el ADR 0029 | Coordinación (Bruno) | antes de la entrega final | N.º 1 | en curso |

## Plantilla

Copiar este bloque al inicio del registro para cada reunión:

```markdown
### Acta N.º __ · dd/mm/aaaa

- **Tipo:** seguimiento semanal / revisión de fase / reunión con la empresa
- **Asistentes:** Wilson · Frank · Anghelo · Bruno (tachar quien no asistió)
- **Invitados de la empresa (por cargo):** —

**Revisión de acuerdos anteriores**

| N.º | Estado (cumplido / en curso / bloqueado) | Comentario |
|---|---|---|

**Temas**

1. ...

**Acuerdos**

| N.º | Acuerdo | Responsable | Fecha límite | Commit |
|---|---|---|---|---|

**Validación ciega de la semana** (si corresponde)

| Muestra | Revisadas | KPI 5 | Acuerdo entre revisores | Pendientes |
|---|---|---|---|---|

Declaración: durante la revisión no se consultó el puntaje ni la probabilidad de las alertas.
```

## Registro

### Acta N.º 1 · 28/11/2026

- **Tipo:** revisión de fase
- **Asistentes:** Wilson · Bruno
- **Invitados de la empresa (por cargo):** —
- **Material:** `docs/coordinacion/insumo_acta_emr.md`, preparado por Ingeniería de datos (PR #43).

**Revisión de acuerdos anteriores**

No hay acta anterior: esta es la primera registrada.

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
| 1 | Se adopta el [ADR 0029](../adr/0029-mapreduce-con-spark-sin-emr.md): el patrón MapReduce se ejecuta con Spark SQL en Glue. El ADR 0014 pasa a «reemplazada por 0029» y no se borra | Ingeniería de datos | cumplido el 27/11/2026 | ADR 0029 |
| 2 | `CLAUDE.md` pierde la excepción de EMR transitorio y la referencia a `src/mr/`; EMR queda prohibido en todas sus formas | Ingeniería de datos | cumplido el 27/11/2026 | ADR 0029 |
| 3 | La evidencia de la técnica S3 son las cuatro etapas en el plan físico más la igualdad de totales entre `mapreduce_sql.construir` y `mapear_reducir_rdd`; se guarda en `docs/evidencias/` cuando el job corra en Glue | Ingeniería de datos | con la próxima corrida de Glue | — |
| 4 | Si la evaluación exige el binario de Hadoop y no el patrón, se reabre la ruta con el administrador y el ADR 0029 se reemplaza a su vez | Coordinación | antes de la entrega final | — |

No hubo acuerdos adicionales a los que registra el ADR 0029.
