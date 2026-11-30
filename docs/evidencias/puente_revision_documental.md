# Lo que impedía cargar una revisión hecha en el portal

**Fecha de la medición:** 29/11/2026 · **Procedencia:** lectura del código en `main` a
`7355878`, sin corridas de AWS · **Capa:** Gold, tabla `costagas_gold.revision_alerta`

Frank pidió la revisión documental ciega de 30 alertas para cerrar el KPI 5 y la precisión
documental. Antes de hacerla se contrastó lo que **escribe** el formulario contra lo que **lee**
`src/models/evaluacion_base.py`. Los cuatro desajustes de abajo se midieron leyendo el código,
no suponiendo; tres están corregidos en este cambio y el cuarto no se puede corregir sin una
decisión del autor del módulo.

## 1. El formulario rechazaba uno de los tres estados del protocolo

`src/portal/revision.py` declaraba `ESTADOS = ("confirmada", "descartada")`, mientras el DDL
(`sql/athena/ddl/gold_revision_alerta.sql`) y el protocolo
([protocolo_ciego.md](../validacion/protocolo_ciego.md)) cuentan tres, con `sin_concluir` para
la alerta sin segundo registro. Una decisión `sin_concluir` recibía `estado no valido`.

**Consecuencia medida:** de las tres salidas posibles del protocolo, el formulario aceptaba dos.
**Corregido:** el estado existe en `revision.py`, en `portal/app.js` y en el formulario de
`portal/index.html`.

## 2. No se guardaba la referencia de evidencia que el módulo exige

`evaluacion_base._revisiones` levanta `Toda decisión requiere revisor distinto del autor y
referencia de evidencia` si algún `evidencia_ref` llega vacío. La tabla no tenía esa columna: lo
más parecido era `nota`, y era **opcional** (`revision.py` la dejaba en `None`).

**Consecuencia medida:** un lote entero de revisiones correctas podía ser rechazado al cargarlo,
después de hecho el trabajo.
**Corregido:** `evidencia_ref` es columna de la tabla y campo obligatorio en `confirmada` y
`descartada`; en `sin_concluir` queda nula, porque no es una decisión.

## 3. Nada convertía la tabla al CSV que el módulo lee

El formulario escribe `(id_alerta, estado, causa, nivel_evidencia, evidencia_ref, nota,
revisor_hash, revisado_en)`; `evaluacion_base --revisiones` espera
`(id_alerta, confirmada, revisor_id, evidencia_ref)`. No existía ninguna pieza que tradujera una
en la otra, en `src/`, `sql/` ni `tests/`.

**Corregido:** `src/models/revisiones_csv.py`. Traduce `estado` a `confirmada` —`sin_concluir`
queda **nulo**, no `False`, porque el módulo cuenta como terminadas solo las no nulas— y se queda
con la última revisión de cada alerta, igual que `v_alerta`, ya que la tabla es de solo
inserciones ([ADR 0019](../adr/0019-revision-alerta-solo-inserciones.md)).

## 4. El control de autoría pasaba en silencio

`evaluacion_base` comparaba `revisor_id` contra el literal de `--autor-modelo`. El portal guarda
`revisor_hash` seudonimizado, así que la comparación **nunca** podía coincidir: la barrera que
impide que el autor del modelo valide su propio modelo aprobaba a cualquiera, incluido el autor.

**Corregido:** se compara contra el nombre y contra su hash. Sin `SEUDONIMO_SAL` el control falla
cerrado, porque no se puede verificar al autor.

## Lo que queda abierto: son dos muestras distintas de 30

Esto **no** se corrigió, porque elegir cuál manda es una decisión de diseño del autor del módulo.

* `sql/athena/vistas/v_revision_ciega.sql` toma las alertas con `estado_revision = 'pendiente'`,
  excluye S8 y las ordena con un `xxhash64` sembrado con la semana ISO.
* `evaluacion_base.priorizar` y `muestra_ciega` construyen la suya desde `fact_alerta`: el top no
  es por puntaje, sino por `grado_evidencia` y luego percentil de puntaje **dentro de cada
  señal**, más `MUESTRA_REVISION_ALEATORIA = 10` con `SEMILLA = 42`.

`_revisiones` exige `set(r.id_alerta) <= ids` contra su propia muestra. Si las dos listas no
coinciden, aborta con `Revisiones con IDs ausentes, repetidos o desconocidos` y se pierde el lote
completo. **Mientras esto no se resuelva, revisar las 30 que muestra el portal puede no servir
para la línea base.**

Las dos salidas posibles: que la vista se derive de la misma función que el módulo, o que
`evaluacion_base` acepte la muestra de la vista como universo. La primera mantiene un solo origen
de la muestra ([ADR 0030](../adr/0030-un-esquema-por-tabla.md)); la segunda es menos código.
Decide Frank, que es el autor de `evaluacion_base.py`.

## Estado de la línea base

`docs/evidencias/linea_base_tecnica.json` sigue en
`pendiente_datos_reales_y_validacion_documental`, con las cinco métricas en `null`. No cambia con
este arreglo: pasa a `medido_con_evidencia_documental` solo cuando exista la revisión firmada por
una persona distinta del autor. **Este cambio no aporta ninguna revisión**, solo deja que una
revisión real se pueda cargar.

## Cómo repetir la medición

```
python -m pytest tests/test_revisiones_puente.py -q
```

Las doce pruebas cubren los cuatro puntos: que `sin_concluir` se acepta, que una decisión sin
referencia no pasa ni en el formulario ni en el INSERT, que la conversión traduce los tres
estados y se queda con la última fila, y que el autor no puede firmar ni con su hash.

---

## 5. La función no tenía la sal (medido en el portal, 29/11/2026)

Con el formulario ya desplegado, el primer envío real respondió:

```
No se registró: falta SEUDONIMO_SAL: el revisor no se guarda en claro
```

`revisor_hash` leía **solo** la variable de entorno, y la sal no se versiona ni viaja en la
plantilla (3.8.4), así que en AWS nunca estaba. El rol del portal ya tenía
`ssm:GetParameter` sobre `/costagas/seudonimo/sal` (`stack.yaml`, líneas 1199-1200) y el
parámetro existe como `SecureString`: lo que faltaba era usarlo.

**Corregido:** la sal sale de `limpieza.obtener_sal()`, el mismo camino que los clientes de
Silver —entorno en local, Parameter Store en AWS—, y si no hay ninguna de las dos la revisión
no se guarda, en vez de guardar al revisor en claro.

**Consecuencia medida:** hasta este arreglo, **ninguna** revisión podía registrarse en el portal
desplegado. El formulario corregido en el punto 1 y 2 era condición necesaria pero no suficiente.
