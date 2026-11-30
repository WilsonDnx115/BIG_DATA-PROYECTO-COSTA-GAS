# Para Frank: las dos muestras de 30 no son la misma

**29/11/2026 · de Wilson (ingeniería de datos) · sobre la revisión documental del KPI 5**

Antes de firmar las 30 revisiones se contrastó el formulario del portal con
`src/models/evaluacion_base.py`. Tres desajustes ya están corregidos en la rama
`revision/puente-evidencia`; el detalle, con archivo y línea, está en
[puente_revision_documental.md](../evidencias/puente_revision_documental.md).

Queda uno que no corrijo yo, porque la decisión es tuya: **la lista que muestra el portal y la
que espera tu módulo no son la misma lista.**

* `sql/athena/vistas/v_revision_ciega.sql` → alertas con `estado_revision = 'pendiente'`, sin S8,
  ordenadas por `xxhash64` sembrado con la semana ISO.
* `evaluacion_base.priorizar` → top por `grado_evidencia` y percentil de puntaje **dentro de cada
  señal** (líneas 22 a 31), no por puntaje como decía tu mensaje; más
  `muestra_ciega` con `MUESTRA_REVISION_ALEATORIA = 10` y `SEMILLA = 42`.

`_revisiones` exige `set(r.id_alerta) <= ids` contra su propia muestra, así que si reviso las 30
del portal y no coinciden con las tuyas, el comando aborta con `Revisiones con IDs ausentes,
repetidos o desconocidos` y se pierde el lote entero.

**Qué necesito de ti, antes de revisar:** que la muestra tenga un solo origen. Dos salidas:

1. La vista se deriva de la misma función que el módulo. Mantiene un único origen de la muestra,
   en la línea del [ADR 0030](../adr/0030-un-esquema-por-tabla.md).
2. `evaluacion_base` acepta como universo la muestra de la vista. Menos código, pero la muestra
   deja de ser reproducible desde el módulo.

Me inclino por la 1, pero el módulo es tuyo.

**Un punto aparte, que te toca directamente:** el control que te impide ser revisor de tu propio
modelo no estaba funcionando. `evaluacion_base` comparaba `revisor_id` contra el literal
`"Frank Trelles"`, y el portal guarda un hash, así que ninguna comparación podía coincidir. Lo
dejé comparando también contra el hash del nombre, y fallando cerrado si no hay sal. Es decir:
hasta hoy el módulo te habría aceptado como revisor sin avisar.

**Lo que no va a pasar:** las 30 no las llena nadie más que un revisor humano distinto de ti. No
se generan, no se completan por mí ni se dan por hechas para desbloquear el KPI. Cuando la
muestra tenga un solo origen, las reviso y te aviso.
