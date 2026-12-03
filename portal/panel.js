/*
 * Portal Costa Gas · subida de entregas, estado por capa y resumen de KPI.
 *
 * B12: sube el archivo a landing/ con una URL prefirmada y muestra el recorrido por las capas,
 *      refrescando solo mientras la pestaña está visible.
 * B13: pinta los cinco KPI desde la función `kpis`.
 *
 * Se apoya en Portal.llamar() de app.js (B11), que pone el token y renueva la sesión. Aquí no
 * hay claves ni URL fijas: todas salen de config.js, que genera el despliegue.
 *
 * Tres reglas que este archivo respeta y conviene no romper al editarlo:
 *   - un indicador sin dato se muestra como «sin dato», nunca como cero;
 *   - el archivo va del navegador a S3 directamente, con PUT a la URL prefirmada: no pasa por
 *     ninguna función, así que un Excel grande no toca el límite de carga de Lambda;
 *   - lo que la función de estado no informa se dice, en vez de pintar una capa en verde.
 */
(function () {
  "use strict";

  var REFRESCO_MS = 10000;        // el estado se repinta cada 10 s (index.html lo anuncia así)
  var ESPERA_TRAS_SUBIR_MS = 2000;
  var CIFRADO = "AES256";         // la URL se firma con ServerSideEncryption=AES256

  var temporizador = null;
  var subiendo = false;

  // Modo demostración (ADR 0034). `entorno` viaja en cada llamada: las funciones eligen el prefijo
  // y la base. Arranca siempre en los datos de la empresa.
  var entorno = "real";
  var goldVisto = null;           // última escritura de Gold ya mostrada, para no repetir consultas
  var OCULTAS_EN_DEMO = ["modelo", "kpis", "revision"];

  function $(id) { return document.getElementById(id); }

  function texto(nodo, valor) { if (nodo) { nodo.textContent = valor; } }

  function pedir(funcion, cuerpo) {
    return window.Portal.llamar(funcion, "", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ entorno: entorno }, cuerpo || {}))
    }).then(function (r) {
      return r.json().then(function (datos) {
        if (!r.ok) { throw new Error(datos && datos.error ? datos.error : "error " + r.status); }
        return datos;
      });
    });
  }

  // --- 1 · subir la entrega (B12) --------------------------------------------------------

  /** PUT del archivo a la URL prefirmada, con progreso. No lleva el token: la URL ya autoriza. */
  function subirArchivo(url, archivo, alAvanzar) {
    return new Promise(function (resolver, rechazar) {
      var peticion = new XMLHttpRequest();
      peticion.open("PUT", url, true);
      peticion.setRequestHeader("x-amz-server-side-encryption", CIFRADO);
      peticion.upload.onprogress = function (e) {
        if (e.lengthComputable) { alAvanzar(Math.round((e.loaded / e.total) * 100)); }
      };
      peticion.onload = function () {
        if (peticion.status >= 200 && peticion.status < 300) { resolver(); }
        else { rechazar(new Error("S3 respondió " + peticion.status)); }
      };
      peticion.onerror = function () { rechazar(new Error("no se pudo subir el archivo")); };
      peticion.send(archivo);
    });
  }

  /** Pide el permiso de un archivo y lo sube. Devuelve la respuesta de la función firmar. */
  function cargarUno(archivo, posicion, total) {
    var barra = $("progreso-subida");
    var aviso = $("texto-subida");
    var cuenta = total > 1 ? " (" + (posicion + 1) + " de " + total + ")" : "";
    barra.value = 0;
    texto(aviso, "Pidiendo permiso de carga para " + archivo.name + cuenta + "…");
    return pedir("firmar", { nombre: archivo.name }).then(function (datos) {
      return subirArchivo(datos.url, archivo, function (pct) {
        barra.value = pct;
        texto(aviso, "Subiendo " + archivo.name + cuenta + "… " + pct + " %");
      }).then(function () { return datos; });
    });
  }

  function alSubir(evento) {
    evento.preventDefault();
    if (subiendo) { return; }

    var campo = $("campo-archivo");
    var archivos = Array.prototype.slice.call(campo.files || []);
    if (!archivos.length) { texto($("texto-subida"), "Elige al menos un archivo."); return; }

    var barra = $("progreso-subida");
    var aviso = $("texto-subida");
    subiendo = true;
    barra.hidden = false;
    $("entorno").disabled = true;         // el destino no cambia a mitad de una entrega

    // De uno en uno: una entrega son varios libros y el orden en que llegan queda a la vista.
    archivos.reduce(function (cadena, archivo, i) {
      return cadena.then(function () { return cargarUno(archivo, i, archivos.length); });
    }, Promise.resolve())
      .then(function (datos) {
        texto(aviso, "Listo: " + (archivos.length > 1 ? archivos.length + " archivos en " : "")
                     + (archivos.length > 1 ? datos.clave.replace(/[^/]*$/, "") : datos.clave)
                     + ". El pipeline los recoge por evento; el estado de abajo se actualiza solo.");
        campo.value = "";
        // Da tiempo a que la Lambda de ingesta escriba su manifiesto antes de releer.
        setTimeout(refrescarEstado, ESPERA_TRAS_SUBIR_MS);
      })
      .catch(function (err) {
        texto(aviso, "No se pudo subir: " + err.message);
      })
      .then(function () {
        subiendo = false;
        barra.hidden = true;
        $("entorno").disabled = false;
      });
  }

  // --- 2 · estado por capa (B12) ---------------------------------------------------------

  function ultimaFecha(cargas) {
    var fechas = Object.keys(cargas || {}).sort();
    return fechas.length ? fechas[fechas.length - 1] : null;
  }

  // Los modificadores son los que ya define estilos.css: lista (verde), en-curso (ámbar), fallo (rojo).
  var CLASE_ESTADO = { ok: "capa--lista", aviso: "capa--en-curso", error: "capa--fallo" };

  function filaCapa(capa, titulo, detalle, estado) {
    var li = document.createElement("li");
    li.className = "capa" + (CLASE_ESTADO[estado] ? " " + CLASE_ESTADO[estado] : "");
    li.setAttribute("data-capa", capa);

    var nombre = document.createElement("span");
    nombre.className = "capa__nombre";
    nombre.textContent = titulo;

    var valor = document.createElement("span");
    valor.className = "capa__hora";
    valor.textContent = detalle;

    li.appendChild(nombre);
    li.appendChild(valor);
    return li;
  }

  function tablasConControl(calidad) {
    var nombres = Object.keys(calidad || {});
    var conError = nombres.filter(function (t) { return calidad[t] && calidad[t].error; });
    return { total: nombres.length, conError: conError.length };
  }

  function pintarEstado(datos) {
    var lista = $("lista-capas");
    if (!lista) { return; }
    lista.textContent = "";

    var fecha = ultimaFecha(datos.cargas_por_fecha);
    var control = tablasConControl(datos.calidad_silver);

    lista.appendChild(filaCapa("landing", "Landing",
      "la función de estado no lo informa", "sin dato"));

    lista.appendChild(filaCapa("bronze", "Bronze",
      datos.archivos_en_manifiesto
        ? datos.archivos_en_manifiesto + " archivos en el manifiesto"
          + (fecha ? " · última carga " + fecha : "")
        : "sin archivos en el manifiesto",
      datos.archivos_en_manifiesto ? "ok" : "sin dato"));

    lista.appendChild(filaCapa("silver", "Silver",
      control.total
        ? control.total + " tablas con control"
          + (control.conError ? " · " + control.conError + " ilegibles" : "")
        : "sin controles de calidad",
      control.total ? (control.conError ? "aviso" : "ok") : "sin dato"));

    lista.appendChild(filaCapa("gold", "Gold",
      "lo escribe el job de Glue; esta función no lo consulta", "sin dato"));

    if (control.total) {
      lista.appendChild(filaCapa("detalle", "Tablas de Silver",
        Object.keys(datos.calidad_silver).sort().join(", "), "ok"));
    }
  }

  // --- 2a · recorrido en vivo de la demostración (ADR 0034) -------------------------------

  function hora(iso) { return new Date(iso).toLocaleTimeString("es-PE"); }

  /**
   * Cada capa está al día si se escribió después que la anterior. La comparación es con la capa
   * previa y no con el reloj: así el portal dice «procesando» mientras falte un paso, y nunca pinta
   * en verde un Gold que es de la entrega anterior.
   */
  function pasosDemo(avance) {
    var orden = [["landing", "Landing"], ["bronze", "Bronze"], ["silver", "Silver"], ["gold", "Gold"]];
    var previa = null;
    var alDia = true;
    return orden.map(function (par) {
      var t = avance && avance[par[0]] ? Date.parse(avance[par[0]]) : null;
      alDia = alDia && t !== null && (previa === null || t >= previa);
      var paso = { capa: par[0], titulo: par[1], alDia: alDia,
                   detalle: t === null ? "sin archivos"
                     : (alDia ? "al día · " + hora(avance[par[0]]) : "procesando… última: " + hora(avance[par[0]])) };
      if (t !== null) { previa = previa === null ? t : Math.max(previa, t); }
      return paso;
    });
  }

  function pintarEstadoDemo(datos) {
    var lista = $("lista-capas");
    if (!lista) { return; }
    var pasos = pasosDemo(datos.avance);
    lista.textContent = "";
    pasos.forEach(function (p) {
      var sinArchivos = p.detalle === "sin archivos";
      lista.appendChild(filaCapa(p.capa, p.titulo, p.detalle,
        p.alDia ? "ok" : (sinArchivos ? "sin dato" : "aviso")));
    });
    var gold = pasos[pasos.length - 1];
    var marca = datos.avance && datos.avance.gold;
    if (!gold.alDia) {
      texto($("demo-estado"), "El pipeline está procesando la entrega: Gold tarda unos 5 minutos. "
        + (goldVisto ? "Lo de abajo es el resultado de la entrega anterior." : ""));
    }
    if (marca && marca !== goldVisto) { refrescarDemo(marca, gold.alDia); }
  }

  var SENALES = {
    S2: "Compra sin SCOP o con SCOP repetido", S3: "Precio de compra sobre lo habitual",
    S5: "Volumen sobre la capacidad del cliente", S6: "Tipo de cambio distinto del oficial",
    S7: "Unidad no habilitada con actividad", S9: "Combustible atípico",
    S10: "Precio de venta bajo su mediana", S11: "Cierre sin medición física",
    S12: "Factura que no cuadra entre logística y tesorería"
  };

  function tablaDeAlertas(filas) {
    var columnas = [["senal", "Señal"], ["motivo", "Motivo"], ["factura_id", "Factura"],
                    ["fecha", "Fecha"], ["kg", "Kg"], ["grado_evidencia", "Evidencia"]];
    var tabla = document.createElement("table");
    tabla.className = "tabla";
    var cabeza = document.createElement("tr");
    columnas.forEach(function (c) {
      var th = document.createElement("th");
      th.scope = "col";
      th.textContent = c[1];
      cabeza.appendChild(th);
    });
    tabla.appendChild(cabeza);
    filas.forEach(function (f) {
      var tr = document.createElement("tr");
      columnas.forEach(function (c) {
        var td = document.createElement("td");
        var v = f[c[0]];
        td.textContent = (v === null || v === undefined || String(v).trim() === "") ? "sin dato" : String(v);
        tr.appendChild(td);
      });
      tabla.appendChild(tr);
    });
    return tabla;
  }

  /** Alertas por señal y semáforo de unidades de la base de la demostración. */
  function refrescarDemo(marca, alDia) {
    return Promise.all([pedir("kpis", { indicador: "alertas" }), pedir("kpis", { indicador: "semaforo" })])
      .then(function (r) {
        if (entorno !== "demo") { return; }
        var alertas = r[0], unidades = r[1];
        if (alertas.estado !== "ok" || unidades.estado !== "ok") {
          texto($("demo-estado"), "No se pudo leer Gold: "
            + (alertas.motivo || unidades.motivo || "la consulta no terminó"));
          return;                          // sin marcar como visto: se vuelve a intentar
        }
        goldVisto = marca;
        var caja = $("demo-resumen");
        caja.textContent = "";
        caja.appendChild(tarjetaKpi("Alertas", String(alertas.n_filas), "en la bandeja de la demostración"));
        var cuenta = { rojo: 0, ambar: 0, verde: 0 };
        unidades.filas.forEach(function (f) { cuenta[f.semaforo] = (cuenta[f.semaforo] || 0) + 1; });
        var rojas = unidades.filas.filter(function (f) { return f.semaforo === "rojo"; });
        caja.appendChild(tarjetaKpi("Unidades en rojo", String(cuenta.rojo),
          rojas.length ? rojas.map(function (f) {
            return f.unidad_id + " · desvío desde " + f.periodo_inicio + " · "
              + Math.round(Number(f.kg_acumulados)).toLocaleString("es-PE") + " kg";
          }).join(" / ") : cuenta.verde + " en verde, " + cuenta.ambar + " en ámbar"));
        var porSenal = {};
        alertas.filas.forEach(function (f) { porSenal[f.senal] = (porSenal[f.senal] || 0) + 1; });
        Object.keys(porSenal).sort(function (a, b) { return Number(a.slice(1)) - Number(b.slice(1)); })
          .forEach(function (s) { caja.appendChild(tarjetaKpi(s, String(porSenal[s]), SENALES[s] || "")); });
        $("demo-alertas").textContent = "";
        if (alertas.filas.length) { $("demo-alertas").appendChild(tablaDeAlertas(alertas.filas)); }
        if (alDia) {
          texto($("demo-estado"), "Gold al día (" + hora(marca) + "). "
            + (alertas.n_filas ? "El sistema encontró " + alertas.n_filas + " alertas en la entrega."
                               : "Sin alertas: la historia cargada no tiene anomalías."));
        }
      })
      .catch(function (err) { texto($("demo-estado"), "No se pudo leer Gold: " + err.message); });
  }

  /** Muestra solo lo que corresponde al entorno elegido. La revisión firma alertas reales: en la
      demostración no aparece. */
  function aplicarEntorno() {
    var demo = entorno === "demo";
    var conectado = window.Portal.conectado();
    $("franja-demo").hidden = !demo;
    $("demo").hidden = !(demo && conectado);
    OCULTAS_EN_DEMO.forEach(function (id) { $(id).hidden = demo || !conectado; });
  }

  function alCambiarEntorno(evento) {
    entorno = evento.target.value === "demo" ? "demo" : "real";
    goldVisto = null;
    texto($("texto-subida"), "");
    $("lista-capas").textContent = "";
    $("demo-resumen").textContent = "";
    $("demo-alertas").textContent = "";
    texto($("demo-estado"), "Consultando…");
    aplicarEntorno();
    refrescarEstado();
  }

  function refrescarEstado() {
    if (!window.Portal.conectado()) { return Promise.resolve(); }
    var pedido = entorno;
    return pedir("estado", {})
      .then(function (datos) {
        if (pedido !== entorno) { return; }       // cambió de entorno mientras respondía
        if (pedido === "demo") { pintarEstadoDemo(datos); } else { pintarEstado(datos); }
      })
      .catch(function (err) {
        var lista = $("lista-capas");
        if (lista) {
          lista.textContent = "";
          lista.appendChild(filaCapa("error", "Estado",
            "no se pudo leer: " + err.message, "error"));
        }
      });
  }

  // --- 2b · modelo S12 del último entrenamiento (W13) ------------------------------------

  /**
   * Lo que midió el último `--modo entrenar`, no un conteo de filas.
   *
   * La regla que manda aquí: **que un modelo se entrene no significa que se use**. Si el RF no
   * supera a la regla S2+S6 no se promueve y el detector sigue con la regla. La tarjeta dice
   * eso primero, antes que cualquier número, para que nadie lea las métricas de un modelo
   * descartado como si estuviera en producción.
   *
   * Las cifras son las de la evaluación **hacia adelante** (`matriz_acumulada`): la del
   * entrenamiento mide sobre lo que el modelo ya vio y siempre sale mejor de lo que es.
   */
  function pct(valor) {
    return (valor === null || valor === undefined) ? "sin dato"
      : (Number(valor) * 100).toFixed(1).replace(".", ",") + " %";
  }

  function pintarModelo(datos) {
    var caja = $("lista-modelo");
    var estado = $("modelo-estado");
    var nota = $("modelo-nota");
    if (!caja) { return; }
    caja.textContent = "";

    if (!datos || datos.estado === "sin_entrenamiento") {
      texto(estado, datos && datos.motivo ? datos.motivo : "todavía no hay ningún entrenamiento");
      texto(nota, "");
      return;
    }

    var vigente = datos.promovido === true;
    texto(estado, "Corrida " + (datos.corrida || "—") + " · "
      + (vigente ? "promovido: el detector usa el modelo"
                 : "no promovido: el detector sigue con la regla S2+S6"));

    caja.appendChild(tarjetaKpi("Precisión", pct(datos.precision),
      "sobre la ventana " + ((datos.ventana && datos.ventana.inicio) || "—")
      + " a " + ((datos.ventana && datos.ventana.fin) || "—")));
    caja.appendChild(tarjetaKpi("Recuperación", pct(datos.recall),
      datos.meses_evaluados ? datos.meses_evaluados + " meses evaluados" : ""));
    caja.appendChild(tarjetaKpi("PR-AUC", datos.pr_auc === null || datos.pr_auc === undefined
      ? "sin dato" : Number(datos.pr_auc).toFixed(3).replace(".", ","),
      "ponderada por mes"));
    caja.appendChild(tarjetaKpi("Aciertos y falsos",
      (datos.tp === null || datos.tp === undefined) ? "sin dato" : datos.tp + " / " + datos.fp,
      "verdaderos positivos / falsos positivos"));
    caja.appendChild(tarjetaKpi("Entrenamiento",
      (datos.n_entrenamiento || "sin dato") + "",
      datos.n_validacion ? datos.n_validacion + " de validación" : ""));

    texto(nota, datos.motivo_usa_regla
      ? "Motivo: " + datos.motivo_usa_regla
        + ". Una alerta del modelo no es un robo confirmado."
      : "Una alerta del modelo no es un robo confirmado.");
  }

  function refrescarModelo() {
    if (!window.Portal.conectado()) { return Promise.resolve(); }
    return pedir("estado", {})
      .then(function (d) { pintarModelo(d && d.modelo_s12); })
      .catch(function (err) {
        texto($("modelo-estado"), "no se pudo leer: " + err.message);
      });
  }

  // --- 3 · resumen de KPI (B13) ----------------------------------------------------------

  var KPIS = [
    { id: "kpi_1", titulo: "KPI 1 · Diferencia no explicada" },
    { id: "kpi_2", titulo: "KPI 2 · Valor de la diferencia" },
    { id: "kpi_3", titulo: "KPI 3 · Compras con segundo registro" },
    { id: "kpi_4", titulo: "KPI 4 · Combustible por tonelada" },
    { id: "kpi_5", titulo: "KPI 5 · Confirmación documental" }
  ];

  function tarjetaKpi(titulo, valor, nota) {
    var div = document.createElement("div");
    div.className = "kpi";

    var t = document.createElement("span");
    t.className = "kpi__nombre";
    t.textContent = titulo;

    var v = document.createElement("strong");
    v.className = "kpi__valor";
    v.textContent = valor;

    div.appendChild(t);
    div.appendChild(v);

    if (nota) {
      var n = document.createElement("span");
      n.className = "kpi__nota";
      n.textContent = nota;
      div.appendChild(n);
    }
    return div;
  }

  /** Una respuesta sin filas o sin vista es «sin dato»: nunca un cero. */
  function resumirKpi(datos) {
    if (!datos || datos.estado === "sin_vista") { return { valor: "sin dato", nota: "la vista todavía no está desplegada" }; }
    if (datos.estado !== "ok") { return { valor: "sin dato", nota: datos.motivo || datos.estado }; }
    if (!datos.n_filas) { return { valor: "sin dato", nota: "la vista no devolvió filas" }; }
    return { valor: datos.n_filas + " filas", nota: "en " + datos.vista };
  }

  function refrescarKpis() {
    var caja = $("lista-kpis");
    if (!caja || !window.Portal.conectado()) { return Promise.resolve(); }
    caja.textContent = "";

    return Promise.all(KPIS.map(function (k) {
      return pedir("kpis", { indicador: k.id })
        .then(function (datos) { return { k: k, r: resumirKpi(datos) }; })
        .catch(function (err) { return { k: k, r: { valor: "sin dato", nota: err.message } }; });
    })).then(function (resultados) {
      resultados.forEach(function (x) {
        caja.appendChild(tarjetaKpi(x.k.titulo, x.r.valor, x.r.nota));
      });
    });
  }

  // --- 4 · refresco automático -----------------------------------------------------------

  function visible() {
    return document.visibilityState !== "hidden";
  }

  function arrancarRefresco() {
    detenerRefresco();
    refrescarEstado();
    refrescarKpis();
    refrescarModelo();
    temporizador = setInterval(function () {
      // Con la pestaña oculta no se consulta: cada llamada a `kpis` es una consulta de Athena.
      if (visible() && window.Portal.conectado()) { refrescarEstado(); }
    }, REFRESCO_MS);
  }

  function detenerRefresco() {
    if (temporizador) { clearInterval(temporizador); temporizador = null; }
  }

  function arrancar() {
    var formulario = $("form-subir");
    if (formulario) { formulario.addEventListener("submit", alSubir); }
    Array.prototype.forEach.call(document.querySelectorAll('input[name="entorno"]'), function (r) {
      r.addEventListener("change", alCambiarEntorno);
      if (r.value === "real") { r.checked = true; }     // el navegador puede recordar la otra opción
    });

    document.addEventListener("portal:sesion", function (e) {
      aplicarEntorno();           // app.js acaba de mostrar u ocultar todas las secciones
      if (e.detail && e.detail.conectado) { arrancarRefresco(); } else { detenerRefresco(); }
    });
    document.addEventListener("visibilitychange", function () {
      if (visible() && window.Portal.conectado()) { refrescarEstado(); }
    });

    if (window.Portal && window.Portal.conectado()) { aplicarEntorno(); arrancarRefresco(); }
  }

  window.PortalPanel = {
    refrescarEstado: refrescarEstado,
    refrescarKpis: refrescarKpis,
    refrescarModelo: refrescarModelo,
    resumirKpi: resumirKpi,
    ultimaFecha: ultimaFecha,
    pasosDemo: pasosDemo
  };

  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", arrancar); }
  else { arrancar(); }
})();
