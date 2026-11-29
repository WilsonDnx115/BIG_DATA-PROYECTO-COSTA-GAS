# Guía de uso del portal y del tablero

Planta Trujillo de Costa Gas · sistema de control de pérdidas de GLP.
Para: **gerencia de planta, operaciones, administración y control interno**.
Mantiene: Coordinación (BR12). Estado del sistema al **28/11/2026** (sección 8).

Esta guía dice, para cada usuario, qué ve y qué decide con cada indicador. Los responsables de
cada KPI son los de la **Tabla 4.10** del informe; las acciones por color son las del
[acuerdo de los tres puntos de control](../coordinacion/puntos_de_control.md).

## 1. Tres reglas para leer cualquier pantalla

1. **Una alerta no es un robo.** Es un indicio que abre una revisión con documentos. Solo la
   revisión ciega, con un segundo registro, confirma una discrepancia, y aun así una discrepancia
   confirmada no dice quién la causó.
2. **«sin dato» no es cero.** Un mes sin cobertura, un panel vacío o una vista que falta se muestran
   como «sin dato» o «sin revisiones». Nunca se leen como 0 kg ni 0 %.
3. **Lo supuesto va etiquetado.** La merma técnica de 0.5 % es una referencia de mercado
   ([ADR 0027](../adr/0027-merma-tecnica-referencia-de-mercado.md)) y la planta no mide su stock
   físico; el KPI 1 lo dice con las etiquetas «referencia de mercado: 0.5 % (ADR 0027)» y «stock sin
   medición física». Un mes incompleto no se compara con el umbral.

En ninguna pantalla aparecen nombres, DNI ni RUC de personas: las unidades se ven por su placa
normalizada y las personas por un código seudonimizado.

## 2. Dónde está cada cosa

| Lugar | Qué tiene | Quién lo usa |
|---|---|---|
| **Portal** (`index.html`) | Iniciar sesión, subir una entrega, estado por capa (landing, Bronze, Silver, Gold), resumen de los 5 KPI y formulario de revisión | todos; la revisión, control interno |
| **Tablero web del portal** (`tablero.html`) | Los indicadores con filtros de año, mes y rol, y la bandeja de alertas | gerencia, operaciones |
| **Grafana · 01 Resumen** | Los 5 KPI del mes, sus etiquetas, la tendencia de 12 meses con el umbral del KPI 1 y la calidad de los datos | gerencia de planta |
| **Grafana · 02 Balance y unidades** | Kg comprados, vendidos y no explicados por mes; combustible y S/ por tonelada por unidad; unidades atípicas | gerencia y operaciones |
| **Grafana · 03 Bandeja de alertas** | Alertas del mes por señal, estado y grado, con su expediente | operaciones y control interno |
| **Grafana · 04 Mercado** | Precio de la plaza frente al propio, tipo de cambio del BCRP, eventos y resoluciones | gerencia |
| **Grafana · 05 Semáforo de unidades** | Unidades en rojo, ámbar y verde, con el inicio del desvío y los kg y S/ acumulados | operaciones (jefatura de planta) |
| **Grafana · 06 Revisión ciega** | Alertas pendientes en orden aleatorio, sin puntaje ni revisiones previas, con enlace al formulario | control interno |
| **Correo del semáforo** (6:30) | Unidades en rojo y ámbar del día, como máximo 50 | operaciones |

## 3. Cómo entrar

**Portal.** La dirección es la del portal publicado en CloudFront (salida `PortalUrl` del stack);
la entrega el equipo. El usuario lo crea el titular de la cuenta en Cognito: no hay
autorregistro. En el primer ingreso el portal pide una contraseña nueva de al menos 12
caracteres, con mayúsculas, minúsculas y números. La sesión dura mientras la pestaña esté abierta
y se renueva sola; al terminar, use **Cerrar sesión**.

**Grafana.** Se entra a la instancia de Grafana Cloud del proyecto con el usuario que entrega el
titular. Arriba de cada página están los filtros **Año**, **Mes**, **Producto** y **Rol**; por
defecto muestran el mes más reciente. Las páginas se refrescan cada 5 minutos.

## 4. Los cinco indicadores

Todos son mensuales y se calculan como cociente de sumas: al filtrar por producto o por rol, el
KPI se recalcula sobre lo filtrado, no se promedian porcentajes.

| KPI | Qué mide | Fórmula | Responsable (Tabla 4.10) | Dónde se ve |
|---|---|---|---|---|
| 1 | Diferencia no explicada de planta | (kg comprados − kg vendidos) ÷ kg comprados; con merma, se resta además la merma técnica de 0.5 % | gerencia de planta | 01 Resumen, 02 Balance |
| 2 | Valor de la diferencia | suma del valor en soles de la diferencia | gerencia de planta | 01 Resumen, 02 Balance |
| 3 | Compras con segundo registro coincidente | compras cuya factura coincide entre tesorería y logística ÷ compras | administración | 01 Resumen, portal |
| 4 | Combustible por tonelada | combustible (S/) ÷ (kg ÷ 1 000); kg vendidos en reparto y transportados en transporte | operaciones | 01 Resumen, 02 Balance, 05 Semáforo |
| 5 | Confirmación documental de alertas | alertas confirmadas ÷ (confirmadas + descartadas) en la revisión ciega | control interno | 01 Resumen, portal |

## 5. Qué ve y qué decide cada usuario

### 5.1 Gerencia de planta · KPI 1 y KPI 2

**Qué mira:** la página **01 Resumen** al cierre de cada mes, y la **02 Balance y unidades** para
el detalle por producto.

**Qué decide:**

- **KPI 1 frente al umbral.** El umbral de referencia es **2 %** de lo comprado
  (`UMBRAL_KPI_DIF`; [puntos de control](../coordinacion/puntos_de_control.md), sección 5). El
  semáforo del panel lo pinta: verde debajo del 2 %, rojo en el 2 % o más. Con el KPI 1 en rojo, la
  gerencia revisa el balance del mes por producto en la página 02 antes de aceptar la diferencia.
- **Merma y stock.** El KPI 1 con merma descuenta una merma de referencia, no una medida, y la
  variación de stock se toma como 0 porque la planta no mide su stock físico. La referencia del
  ADR 0027 asocia una diferencia de 1.5 % a 2.5 % con instrumentación deficiente: antes de aceptar
  una merma mayor, la planta mide su stock físico ([puntos de control](../coordinacion/puntos_de_control.md), sección 5).
- **KPI 2** dice cuánto vale en soles esa diferencia. **No es una pérdida confirmada**: sirve para
  dimensionar el mes, no para atribuirlo a nadie.
- **Calidad de los datos.** La tabla de calidad de la página 01 muestra qué fuentes cumplen sus
  metas. Una métrica que depende de una fuente que incumple no se publica: el panel queda vacío
  y eso es un bloqueo de calidad, no un resultado.
- **Umbrales.** Los valores de la sección 5 de los puntos de control rigen con la conformidad de
  la gerencia, que se registra en esa misma sección y en las [actas](../coordinacion/actas.md).

### 5.2 Operaciones (jefatura de planta) · KPI 4 y semáforo

**Qué mira:** el **correo del semáforo** a las 6:30 y la página **05 Semáforo de unidades**; para
el detalle de una unidad, la página **02 Balance y unidades**.

**Qué decide, antes de cada despacho** ([puntos de control](../coordinacion/puntos_de_control.md), sección 3):

| Color | Qué significa | Qué hace la jefatura |
|---|---|---|
| Rojo | el combustible por tonelada de la unidad se aparta de su rol: \|z\| > 3.5 (`UMBRAL_Z_MAD`) | antes de cargar, verifica la orden SCOP y la guía de la unidad; si la unidad no está habilitada para GLP (S7), no se carga |
| Ámbar | el desvío empieza: el EWMA pasa su límite y el CUSUM aún no cruza el umbral (Tabla 4.8i) | despacho normal; revisa el expediente de la unidad en la semana |
| Verde | sin señales | despacho normal |

El color no acusa a nadie: dice que el consumo se aparta del historial de su propio rol. Una
unidad sin rol no es evaluable, y un semáforo vacío no es una flota limpia: puede faltar la serie
que lo alimenta.

### 5.3 Administración · KPI 3 y control antes del pago

**Qué mira:** el KPI 3 en la página **01 Resumen** o en el resumen del portal.

**Qué decide:** según la Tabla 4.10, **administración regulariza cada factura sin pareja antes del
pago**: una compra que está en tesorería y no en logística, o con kg distintos, no se paga hasta
tener el segundo registro.

El acuerdo de puntos de control (sección 2) define el control por factura, que ejecuta tesorería:

| Color | Qué hace tesorería |
|---|---|
| Verde | paga según el procedimiento habitual |
| Ámbar | paga después de revisar el documento que originó el aviso, el mismo día |
| Rojo | retiene el pago hasta tener la orden SCOP o la guía que explique la diferencia; plazo de revisión: 2 días hábiles |

Las señales de ese control son S12 (factura ausente o con más de 1 kg de diferencia entre
tesorería y logística, `TOL_KG_S12`), S2 (SCOP ausente o repetido), S3 (precio más de 5 % sobre lo
pactado), S4 (carga sobre la capacidad autorizada) y S6 (tipo de cambio que difiere del oficial en
más de 1 %).

### 5.4 Control interno · KPI 5 y revisión ciega

**Qué mira:** la página **06 Revisión ciega** para revisar, y el KPI 5 en la **01 Resumen** para
seguir el resultado. El protocolo completo está en
[protocolo_ciego.md](../validacion/protocolo_ciego.md).

**Cómo revisa una alerta:**

1. En **06 Revisión ciega**, elija el mes. La lista trae solo alertas pendientes, en un orden
   aleatorio que no cambia en la semana. No muestra puntaje, probabilidad, grado ni lo que decidió
   otro revisor: es a propósito.
2. Compare el expediente (orden SCOP, factura, unidad, kg, fecha) con un **segundo registro**
   independiente: factura, guía, registro de tesorería o nota de crédito.
3. Haga clic en el `id_alerta`: abre el **formulario de revisión** del portal con la alerta cargada.
4. Marque el **estado** (confirmada o descartada), la **causa** (digitación, pago tardío, entrega
   parcial, nota de crédito, sustracción confirmada o sin explicar) y el **nivel de evidencia**
   (Tabla 4.8f): 1 indicio, 2 descuadre confirmado con factura, pago y orden SCOP, 3 pérdida
   atribuida, verificada en campo. «Sustracción confirmada» solo se acepta en el nivel 3.
5. Escriba una nota breve con los documentos comparados, sin datos personales, y registre.

El revisor no se escribe: el sistema lo toma de la sesión. Cada envío agrega una fila; una
corrección es un envío nuevo, nunca una edición. Si falta el segundo registro, la alerta no se
registra y queda pendiente. Quien revisa no puede ser quien escribió el detector.

**Qué decide:** el **KPI 5** dice qué parte de las alertas revisadas se confirmó con documentos. Las
pendientes no cuentan. El seguimiento semanal lo escribe `python -m src.reportes.kpi5` en
`docs/evidencias/kpi5/`, y el cierre de cada semana se anota en las
[actas](../coordinacion/actas.md) con la declaración de que no se consultó el puntaje.

### 5.5 Otras áreas

**Comercial** actúa antes de la siguiente entrega a un cliente con las señales S5 (volumen del mes
mayor que la capacidad registrada del cliente) y S10 (precio más de 10 % bajo la mediana del
canal), según la sección 4 de los puntos de control.

## 6. Tareas del día a día

**Subir una entrega** (portal, sección «Subir entrega»): elija el archivo y pulse **Subir**. La
barra muestra el avance; el archivo va directo a `landing/` y el sistema lo lleva a Bronze, Silver
y Gold.

**Ver si una entrega ya llegó** (portal, «Estado por capa»): muestra la hora de cada capa y se
actualiza cada 10 segundos mientras la pestaña está visible. Lo que la función no informa se dice,
no se pinta en verde.

**Ver el KPI de un mes** (Grafana 01 o tablero web): elija año y mes arriba. Si un indicador dice
«sin dato», el mes no tiene cobertura en su fuente.

## 7. Qué no hace el sistema

- No señala personas: las alertas apuntan a facturas, órdenes y unidades, con códigos seudonimizados.
- No decide pagos ni despachos: da el color y la evidencia; la decisión es de la persona responsable.
- No convierte una alerta en sanción: solo la revisión documental confirma una discrepancia.

## 8. Estado del sistema al 28/11/2026

| Parte | Estado | Evidencia |
|---|---|---|
| Inicio de sesión del portal | funciona en el portal publicado | [portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md) |
| Subida, estado, KPI y revisión desde el portal publicado | **no funcionan**: las funciones responden 403; la corrección (ADR 0032) está probada en local y sin desplegar | [portal_403_url_de_funcion.md](../evidencias/portal_403_url_de_funcion.md); `PLAN.md`, W22 |
| Páginas de Grafana | escritas y versionadas en `dashboards/grafana/`; **la cuenta de Grafana Cloud no está creada** | [pedido_al_titular.md](../coordinacion/pedido_al_titular.md), punto 2 |
| Página 06 Revisión ciega | en `main`; la vista `v_revision_ciega` **ya está desplegada** y su consulta corrió en Athena (1 295 B, sin puntaje ni probabilidad en la respuesta) | [consultas_tablero_medidas.md](../evidencias/consultas_tablero_medidas.md), segunda medición |
| KPI 4 y semáforo | **bloqueados por calidad**: las 287 filas de `fact_unidad_mes` salieron con `calidad_fuente_bloqueada` | [corrida_gold_2026-11-28.md](../evidencias/corrida_gold_2026-11-28.md) |
| Página 04 Mercado | sin dato hasta que corran los extractores externos | [README del tablero](../../dashboards/grafana/README.md) |
| Control previo al pago por factura | **no implementado**: no existe la función en `src/controles/` | `src/controles/` contiene `jwt.py` y `plantillas/` |
| Correo del semáforo a las 6:30 | la plantilla del texto existe y está probada; **la función que lo envía no existe** | `src/controles/plantillas/semaforo.py`, `tests/test_plantilla_semaforo.py` |

Esta guía se actualiza cuando cambie una fila de la sección 8.

## 9. A quién acudir

| Para | Acudir a |
|---|---|
| Crear o recuperar un usuario del portal o de Grafana | el titular de la cuenta |
| El portal o una página no cargan | Ingeniería de datos (Wilson) |
| Una cifra no cuadra con un documento | Coordinación (Bruno), que la lleva a la revisión documental |
| Cambiar un umbral | la gerencia, con su conformidad en los [puntos de control](../coordinacion/puntos_de_control.md) |
