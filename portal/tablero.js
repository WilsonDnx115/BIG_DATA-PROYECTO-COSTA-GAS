/*
 * Tablero Costa Gas · página de indicadores (W22, Tabla 4.10 y 4.11 del informe v18).
 *
 * Lee Gold por la función `kpis`, que acepta el **nombre** de una vista de una lista cerrada
 * (src/portal/kpis.py): el navegador nunca manda SQL. Una vista que todavía no esté desplegada
 * responde `sin_vista`, y entonces el panel lo dice; no se pinta un cero.
 *
 * Interactivo: los filtros de año, mes y rol se aplican sobre las filas ya traídas, así que
 * cambiarlos no cuesta otra consulta a Athena. El refresco sí vuelve a consultar, y es como
 * aparece una entrega nueva subida en index.html o un tipo de cambio actualizado.
 *
 * Los gráficos son SVG dibujado aquí: ninguna librería de gráficos, ningún CDN más.
 */
(function () {
  "use strict";

  var FILAS_TABLA = 50;
  // `tablero.html?entorno=demo` lee la base de la demostracion con datos sinteticos (ADR 0034).
  // Cualquier otro valor es el de la empresa.
  var ENTORNO = new URLSearchParams(window.location.search).get("entorno") === "demo" ? "demo" : "real";

  /**
   * Un panel por indicador. `vista` es el nombre que entiende la función; `campo` la columna
   * que se grafica; `grupo` la columna que separa series (producto, rol, señal).
   * Ninguna columna está inventada: salen de sql/athena/vistas/.
   */
  var PANELES = [
    { id: "kpi1", vista: "kpi_1", titulo: "KPI 1 · Diferencia no explicada de planta",
      tipo: "linea", campo: "kpi1_neto", formato: "pct", grupo: "producto",
      soloSi: "mes_completo", porQue: "un mes sin ventas registradas daría 99.5 %, que es la "
        + "merma supuesta, no una pérdida medida",
      nota: "Neto de merma técnica y cambio de stock. Solo meses con compras y ventas "
        + "registradas (`mes_completo`). `stock_es_supuesto` marca el mes sin inventario medido." },
    { id: "kpi2", vista: "kpi_2", titulo: "KPI 2 · Valor de la diferencia",
      tipo: "barras", campo: "valor_diferencia_soles", formato: "soles", grupo: "producto",
      soloSi: "mes_completo", porQue: "valorizar un mes sin ventas registradas convierte "
        + "las compras enteras en soles de diferencia",
      nota: "Los kg no explicados valorizados, solo en meses con compras y ventas registradas. "
        + "Es contexto, no una pérdida confirmada." },
    { id: "kpi3", vista: "kpi_3", titulo: "KPI 3 · Compras con segundo registro",
      tipo: "linea", campo: "kpi3_pct", formato: "pct",
      nota: "Compras cuya factura coincide con el registro de logística (S12)." },
    { id: "kpi4", vista: "kpi_4", titulo: "KPI 4 · Combustible por tonelada",
      tipo: "linea", campo: "mediana_soles_por_t", formato: "soles", grupo: "rol",
      nota: "Mediana por rol. Reparto usa kg vendidos; transporte, kg transportados." },
    { id: "kpi5", vista: "kpi_5", titulo: "KPI 5 · Confirmación documental de alertas",
      tipo: "barras", campo: "kpi5_pct", formato: "pct", ejeX: "senal",
      nota: "Confirmadas sobre revisadas, por señal. Excluye las de grado indicio." },
    { id: "semaforo", vista: "semaforo", titulo: "Semáforo de unidades",
      tipo: "conteo", campo: "semaforo", semantico: true,
      nota: "Última ventana de cada unidad. Rojo no significa robo: significa revisar." },
    { id: "cubo", vista: "cubo_unidad", titulo: "Kilogramos por rol",
      tipo: "suma", campo: "kg", grupo: "rol", formato: "kg", nivelDetalle: "0",
      nota: "Solo las filas de detalle del cubo (`nivel` = 0), para no sumar dos veces." },
    { id: "cambio", vista: "mercado", titulo: "Tipo de cambio promedio",
      tipo: "linea", campo: "tipo_cambio_promedio", formato: "cambio",
      nota: "Serie PD04640PD del BCRP. Entorno de la plaza, no una medición de la empresa." },
    { id: "plaza", vista: "mercado", titulo: "Precio mediano de la plaza",
      tipo: "linea", campo: "precio_mediano_plaza", formato: "soles",
      nota: "Precio mediano publicado en La Libertad. Entorno, no precio propio." }
  ];

  /** Columnas de la bandeja. `revisor_hash` y `nota` no se muestran: no hacen falta aquí. */
  var COLUMNAS_ALERTA = [
    ["id_alerta", "Alerta"], ["senal", "Señal"], ["tipo", "Tipo"], ["fecha", "Fecha"],
    ["unidad_id", "Unidad"], ["rol", "Rol"], ["kg", "Kg"],
    ["grado_evidencia", "Evidencia"], ["estado_revision", "Revisión"]
  ];

  var datos = {};          // vista -> respuesta de la función
  var temporizador = null;

  function $(id) { return document.getElementById(id); }

  // --- formato ---------------------------------------------------------------------------

  /** Número o `null`. Un vacío, un `null` de Athena o un texto no numérico no son cero. */
  function num(valor) {
    if (valor === null || valor === undefined) { return null; }
    var texto = String(valor).trim();
    if (!texto || texto.toLowerCase() === "null") { return null; }
    var n = Number(texto);
    return isNaN(n) ? null : n;
  }

  function miles(n, decimales) {
    return n.toLocaleString("es-PE", { minimumFractionDigits: decimales,
                                      maximumFractionDigits: decimales });
  }

  function formatear(n, formato) {
    if (n === null) { return "sin dato"; }
    if (formato === "pct") { return miles(n * 100, 1) + " %"; }
    if (formato === "soles") { return "S/ " + miles(n, 2); }
    if (formato === "cambio") { return miles(n, 4); }
    if (formato === "kg") { return miles(n, 0) + " kg"; }
    return miles(n, 0);
  }

  function periodo(fila) {
    var anio = num(fila.anio);
    var mes = num(fila.mes);
    if (anio === null || mes === null) { return null; }
    return { orden: anio * 100 + mes, etiqueta: anio + "-" + (mes < 10 ? "0" + mes : mes) };
  }

  // --- filtros ---------------------------------------------------------------------------

  function filtros() {
    return { anio: $("filtro-anio").value, mes: $("filtro-mes").value, rol: $("filtro-rol").value };
  }

  /** Aplica un filtro solo si la fila tiene esa columna: no todas las vistas tienen rol. */
  function pasa(fila, f) {
    if (f.anio && "anio" in fila && String(fila.anio) !== f.anio) { return false; }
    if (f.mes && "mes" in fila && String(fila.mes) !== f.mes) { return false; }
    if (f.rol && "rol" in fila && String(fila.rol) !== f.rol) { return false; }
    return true;
  }

  function valoresDe(columna) {
    var vistos = {};
    Object.keys(datos).forEach(function (vista) {
      (datos[vista].filas || []).forEach(function (fila) {
        var v = fila[columna];
        if (v !== null && v !== undefined && String(v).trim() !== "") { vistos[String(v)] = true; }
      });
    });
    return Object.keys(vistos).sort(function (a, b) {
      var na = Number(a), nb = Number(b);
      return (isNaN(na) || isNaN(nb)) ? a.localeCompare(b) : na - nb;
    });
  }

  /** Rellena una lista sin perder lo que el usuario tenía elegido. */
  function llenarLista(id, columna) {
    var lista = $(id);
    var elegido = lista.value;
    var valores = valoresDe(columna);
    lista.innerHTML = "";
    [""].concat(valores).forEach(function (v) {
      var opcion = document.createElement("option");
      opcion.value = v;
      opcion.textContent = v === "" ? "todos" : v;
      lista.appendChild(opcion);
    });
    lista.value = valores.indexOf(elegido) >= 0 ? elegido : "";
  }

  // --- series ----------------------------------------------------------------------------

  /** Series por grupo a lo largo de los meses: [{nombre, puntos:[{orden, etiqueta, valor}]}]. */
  function seriesPorMes(filas, panel) {
    var porGrupo = {};
    filas.forEach(function (fila) {
      var p = periodo(fila);
      var v = num(fila[panel.campo]);
      if (!p || v === null) { return; }
      var nombre = panel.grupo ? String(fila[panel.grupo] || "sin " + panel.grupo) : "valor";
      (porGrupo[nombre] = porGrupo[nombre] || []).push(
        { orden: p.orden, etiqueta: p.etiqueta, valor: v });
    });
    return Object.keys(porGrupo).sort().map(function (nombre) {
      var puntos = porGrupo[nombre].sort(function (a, b) { return a.orden - b.orden; });
      return { nombre: nombre, puntos: puntos };
    });
  }

  /** Una sola serie categórica: [{etiqueta, valor}]. */
  function serieCategorica(filas, panel) {
    if (panel.tipo === "conteo") {
      var cuenta = {};
      filas.forEach(function (fila) {
        var clave = String(fila[panel.campo] || "sin clasificar");
        cuenta[clave] = (cuenta[clave] || 0) + 1;
      });
      return Object.keys(cuenta).sort().map(function (k) {
        return { etiqueta: k, valor: cuenta[k] };
      });
    }
    if (panel.tipo === "suma") {
      var suma = {};
      filas.forEach(function (fila) {
        var v = num(fila[panel.campo]);
        if (v === null) { return; }
        var clave = String(fila[panel.grupo] || "sin " + panel.grupo);
        suma[clave] = (suma[clave] || 0) + v;
      });
      return Object.keys(suma).sort().map(function (k) {
        return { etiqueta: k, valor: suma[k] };
      });
    }
    // Sin `ejeX`: una barra por mes, sumando lo que haya en el mes (por ejemplo los dos
    // productos del KPI 2). Con `ejeX`: una barra por categoría del último mes disponible.
    if (!panel.ejeX) {
      var porMes = {};
      filas.forEach(function (fila) {
        var p = periodo(fila);
        var v = num(fila[panel.campo]);
        if (!p || v === null) { return; }
        porMes[p.etiqueta] = (porMes[p.etiqueta] || 0) + v;
      });
      return Object.keys(porMes).sort().map(function (k) {
        return { etiqueta: k, valor: porMes[k] };
      });
    }

    var ultimo = null;
    filas.forEach(function (fila) {
      var p = periodo(fila);
      if (p && (ultimo === null || p.orden > ultimo)) { ultimo = p.orden; }
    });
    var puntos = [];
    filas.forEach(function (fila) {
      var p = periodo(fila);
      var v = num(fila[panel.campo]);
      if (v === null || (ultimo !== null && (!p || p.orden !== ultimo))) { return; }
      puntos.push({ etiqueta: String(fila[panel.ejeX] || "—"), valor: v });
    });
    return puntos.sort(function (a, b) { return a.etiqueta.localeCompare(b.etiqueta); });
  }

  // --- dibujo (SVG propio) ---------------------------------------------------------------

  var ANCHO = 640, ALTO = 200, IZQ = 56, DER = 12, ARR = 12, ABA = 34;

  function svg(nodo, atributos, texto) {
    var e = document.createElementNS("http://www.w3.org/2000/svg", nodo);
    Object.keys(atributos).forEach(function (k) { e.setAttribute(k, atributos[k]); });
    if (texto !== undefined) { e.textContent = texto; }
    return e;
  }

  function lienzo() {
    var g = svg("svg", { viewBox: "0 0 " + ANCHO + " " + ALTO, class: "grafico",
                         role: "img", preserveAspectRatio: "none" });
    g.appendChild(svg("line", { x1: IZQ, y1: ALTO - ABA, x2: ANCHO - DER, y2: ALTO - ABA,
                                class: "grafico__eje" }));
    return g;
  }

  /**
   * Escala del eje. Las barras arrancan en cero, porque su altura es la que se compara y una
   * base recortada exagera la diferencia. Las líneas no: una serie como el tipo de cambio se
   * movería dentro de un pelo si el eje empezara en cero. El eje se rotula siempre, así que
   * la base se lee.
   */
  function escala(valores, desdeCero) {
    var max = Math.max.apply(null, valores), min = Math.min.apply(null, valores);
    if (desdeCero) {
      if (min > 0) { min = 0; }
      if (max < 0) { max = 0; }
    } else {
      var margen = (max - min) * 0.1;
      max += margen;
      min -= margen;
    }
    if (max === min) { max = min + 1; }
    return {
      y: function (v) { return ARR + (max - v) / (max - min) * (ALTO - ARR - ABA); },
      max: max, min: min
    };
  }

  function etiquetasY(g, esc, formato) {
    [esc.max, esc.min].forEach(function (v) {
      g.appendChild(svg("text", { x: IZQ - 6, y: esc.y(v) + 4, class: "grafico__nota",
                                  "text-anchor": "end" }, formatear(v, formato)));
    });
  }

  function dibujarLineas(series, formato) {
    var g = lienzo();
    var etiquetas = [];
    series.forEach(function (s) {
      s.puntos.forEach(function (p) {
        if (etiquetas.indexOf(p.etiqueta) < 0) { etiquetas.push(p.etiqueta); }
      });
    });
    etiquetas.sort();
    var todos = [];
    series.forEach(function (s) { s.puntos.forEach(function (p) { todos.push(p.valor); }); });
    var esc = escala(todos, false);
    var paso = etiquetas.length > 1 ? (ANCHO - IZQ - DER) / (etiquetas.length - 1) : 0;
    function x(etiqueta) { return IZQ + etiquetas.indexOf(etiqueta) * paso; }

    series.forEach(function (s, i) {
      var d = s.puntos.map(function (p, j) {
        return (j === 0 ? "M" : "L") + x(p.etiqueta).toFixed(1) + " " + esc.y(p.valor).toFixed(1);
      }).join(" ");
      g.appendChild(svg("path", { d: d, class: "grafico__linea grafico__serie--" + (i % 5 + 1) }));
      s.puntos.forEach(function (p) {
        var c = svg("circle", { cx: x(p.etiqueta).toFixed(1), cy: esc.y(p.valor).toFixed(1),
                                r: 2.5, class: "grafico__punto grafico__serie--" + (i % 5 + 1) });
        c.appendChild(svg("title", {}, s.nombre + " · " + p.etiqueta + ": "
                                       + formatear(p.valor, formato)));
        g.appendChild(c);
      });
    });
    etiquetas.forEach(function (e, i) {
      if (etiquetas.length > 8 && i % Math.ceil(etiquetas.length / 8) !== 0) { return; }
      g.appendChild(svg("text", { x: x(e), y: ALTO - ABA + 16, class: "grafico__nota",
                                  "text-anchor": "middle" }, e));
    });
    etiquetasY(g, esc, formato);
    return g;
  }

  /**
   * Color de una barra. El semáforo se pinta con su propio color, porque ahí el color **es** el
   * dato. En los demás gráficos de barras todas van del mismo color: el eje ya dice de qué es
   * cada una, y pintarlas distinto haría creer que el color significa algo.
   */
  function claseBarra(punto, i, semantico) {   // eslint-disable-line no-unused-vars
    var nombre = String(punto.etiqueta).toLowerCase();
    if (semantico && ["rojo", "ambar", "verde"].indexOf(nombre) >= 0) {
      return "grafico__barra grafico__barra--" + nombre;
    }
    return "grafico__barra grafico__serie--1";
  }

  function dibujarBarras(puntos, formato, semantico) {
    var g = lienzo();
    var esc = escala(puntos.map(function (p) { return p.valor; }), true);
    var ancho = (ANCHO - IZQ - DER) / puntos.length;
    puntos.forEach(function (p, i) {
      var y = Math.min(esc.y(p.valor), esc.y(0));
      var alto = Math.max(Math.abs(esc.y(p.valor) - esc.y(0)), 1);
      var barra = svg("rect", { x: (IZQ + i * ancho + ancho * 0.15).toFixed(1), y: y.toFixed(1),
                                width: (ancho * 0.7).toFixed(1), height: alto.toFixed(1),
                                class: claseBarra(p, i, semantico) });
      barra.appendChild(svg("title", {}, p.etiqueta + ": " + formatear(p.valor, formato)));
      g.appendChild(barra);
      // Con muchas barras las etiquetas se encimarían: se escribe una de cada tantas.
      if (puntos.length <= 8 || i % Math.ceil(puntos.length / 8) === 0) {
        g.appendChild(svg("text", { x: (IZQ + i * ancho + ancho / 2).toFixed(1), y: ALTO - ABA + 16,
                                    class: "grafico__nota", "text-anchor": "middle" }, p.etiqueta));
      }
    });
    etiquetasY(g, esc, formato);
    return g;
  }

  function leyenda(series) {
    var ul = document.createElement("ul");
    ul.className = "leyenda";
    series.forEach(function (s, i) {
      var li = document.createElement("li");
      li.className = "leyenda__item leyenda__item--" + (i % 5 + 1);
      li.textContent = s.nombre;
      ul.appendChild(li);
    });
    return ul;
  }

  // --- paneles ---------------------------------------------------------------------------

  function armarPaneles() {
    var contenedor = $("lista-paneles");
    contenedor.innerHTML = "";
    PANELES.forEach(function (panel) {
      var seccion = document.createElement("article");
      seccion.className = "panel";
      seccion.id = "panel-" + panel.id;
      seccion.innerHTML = "<h3 class=\"panel__titulo\"></h3>"
        + "<p class=\"panel__valor\" aria-live=\"polite\">—</p>"
        + "<div class=\"panel__grafico\"></div>"
        + "<p class=\"panel__nota ayuda\"></p>";
      seccion.querySelector(".panel__titulo").textContent = panel.titulo;
      seccion.querySelector(".panel__nota").textContent = panel.nota;
      contenedor.appendChild(seccion);
    });
  }

  function mensaje(respuesta) {
    if (!respuesta) { return "sin consultar"; }
    if (respuesta.estado === "sin_vista") { return "la vista no está desplegada todavía"; }
    if (respuesta.estado !== "ok") { return "la consulta terminó en " + respuesta.estado; }
    return null;
  }

  function pintarPanel(panel) {
    var seccion = $("panel-" + panel.id);
    var valor = seccion.querySelector(".panel__valor");
    var lienzoPanel = seccion.querySelector(".panel__grafico");
    lienzoPanel.innerHTML = "";

    var respuesta = datos[panel.vista];
    var problema = mensaje(respuesta);
    if (problema) { valor.textContent = "sin dato"; lienzoPanel.textContent = problema; return; }

    var filas = (respuesta.filas || []).filter(function (fila) { return pasa(fila, filtros()); });
    if (panel.nivelDetalle !== undefined) {
      filas = filas.filter(function (fila) { return String(fila.nivel) === panel.nivelDetalle; });
    }
    /*
     * `soloSi` deja fuera las filas que la vista marca como no comparables. Medido el
     * 29/11/2026 en `fact_balance_planta`: 56 de 57 meses no tienen ventas registradas, y en
     * ellos `kpi1_neto` sale 0.995 constante — que es 1 menos la merma supuesta de 0.5 %, no
     * una pérdida. Publicar ese promedio como indicador del proyecto seria presentar la falta
     * de una fuente como una medicion del negocio.
     */
    if (panel.soloSi) {
      var antes = filas.length;
      filas = filas.filter(function (fila) {
        return String(fila[panel.soloSi]).toLowerCase() === "true";
      });
      if (!filas.length) {
        valor.textContent = "sin dato";
        lienzoPanel.textContent = "ninguno de los " + antes + " meses del recorte tiene "
          + panel.soloSi.replace(/_/g, " ") + ": " + panel.porQue;
        return;
      }
    }
    if (!filas.length) { valor.textContent = "sin dato"; lienzoPanel.textContent =
      "ninguna fila cumple los filtros"; return; }

    if (panel.tipo === "linea") {
      var series = seriesPorMes(filas, panel);
      if (!series.length) { valor.textContent = "sin dato";
        lienzoPanel.textContent = "la columna no trae valores en este recorte"; return; }
      var ultimos = series.map(function (s) { return s.puntos[s.puntos.length - 1].valor; });
      valor.textContent = formatear(ultimos.reduce(function (a, b) { return a + b; }, 0)
                                    / ultimos.length, panel.formato)
        + (series.length > 1 ? " (promedio del último mes)" : " (último mes)");
      lienzoPanel.appendChild(dibujarLineas(series, panel.formato));
      if (panel.grupo) { lienzoPanel.appendChild(leyenda(series)); }
      return;
    }

    var puntos = serieCategorica(filas, panel);
    if (!puntos.length) { valor.textContent = "sin dato";
      lienzoPanel.textContent = "la columna no trae valores en este recorte"; return; }
    var total = puntos.reduce(function (a, p) { return a + p.valor; }, 0);
    valor.textContent = panel.tipo === "barras"
      ? formatear(total / puntos.length, panel.formato) + " (promedio)"
      : formatear(total, panel.formato || "entero") + " (total)";
    lienzoPanel.appendChild(dibujarBarras(puntos, panel.formato || "entero", panel.semantico));
  }

  function pintarBandeja() {
    var caja = $("tabla-alertas");
    caja.innerHTML = "";
    var respuesta = datos.alertas;
    var problema = mensaje(respuesta);
    if (problema) { caja.textContent = problema; return; }

    var filas = (respuesta.filas || []).filter(function (fila) { return pasa(fila, filtros()); });
    if (!filas.length) { caja.textContent = "ninguna alerta cumple los filtros"; return; }

    var tabla = document.createElement("table");
    tabla.className = "tabla";
    var encabezado = document.createElement("tr");
    COLUMNAS_ALERTA.forEach(function (par) {
      var th = document.createElement("th");
      th.scope = "col";
      th.textContent = par[1];
      encabezado.appendChild(th);
    });
    tabla.appendChild(encabezado);
    filas.slice(0, FILAS_TABLA).forEach(function (fila) {
      var tr = document.createElement("tr");
      COLUMNAS_ALERTA.forEach(function (par) {
        var td = document.createElement("td");
        var v = fila[par[0]];
        td.textContent = (v === null || v === undefined || String(v).trim() === "")
          ? "sin dato" : String(v);
        tr.appendChild(td);
      });
      tabla.appendChild(tr);
    });
    caja.appendChild(tabla);

    var pie = document.createElement("p");
    pie.className = "ayuda";
    pie.textContent = filas.length > FILAS_TABLA
      ? "Se muestran " + FILAS_TABLA + " de " + filas.length + " alertas del recorte."
      : filas.length + " alerta(s) en el recorte.";
    caja.appendChild(pie);
  }

  function pintar() {
    PANELES.forEach(pintarPanel);
    pintarBandeja();
  }

  // --- consulta --------------------------------------------------------------------------

  function vistas() {
    var unicas = ["alertas"];
    PANELES.forEach(function (p) {
      if (unicas.indexOf(p.vista) < 0) { unicas.push(p.vista); }
    });
    return unicas;
  }

  function pedir(vista) {
    return window.Portal.llamar("kpis", "", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ indicador: vista, entorno: ENTORNO })
    }).then(function (r) {
      return r.json().then(function (cuerpo) {
        if (!r.ok) { throw new Error(cuerpo && cuerpo.error ? cuerpo.error : "error " + r.status); }
        return cuerpo;
      });
    });
  }

  function refrescar() {
    if (!window.Portal.conectado()) { return Promise.resolve(); }
    $("boton-refrescar").disabled = true;
    $("texto-refresco").textContent = "Consultando Gold…";

    return Promise.all(vistas().map(function (vista) {
      return pedir(vista)
        .then(function (cuerpo) { datos[vista] = cuerpo; })
        // Un fallo de una vista no borra las demás: se marca y el panel lo dice.
        .catch(function (err) { datos[vista] = { estado: "error", motivo: String(err), filas: [] }; });
    })).then(function () {
      ["filtro-anio", "filtro-mes", "filtro-rol"].forEach(function (id) {
        llenarLista(id, id.replace("filtro-", ""));
      });
      pintar();
      $("boton-refrescar").disabled = false;
      $("texto-refresco").textContent = "Última consulta: "
        + new Date().toLocaleTimeString("es-PE");
    });
  }

  function programarRefresco() {
    clearInterval(temporizador);
    var segundos = Number($("filtro-refresco").value);
    if (!segundos) { return; }
    temporizador = setInterval(function () {
      if (!document.hidden) { refrescar(); }   // una pestaña oculta no gasta consultas
    }, segundos * 1000);
  }

  // --- arranque --------------------------------------------------------------------------

  function arrancar() {
    if ($("franja-demo")) { $("franja-demo").hidden = ENTORNO !== "demo"; }
    armarPaneles();
    ["filtro-anio", "filtro-mes", "filtro-rol"].forEach(function (id) {
      $(id).addEventListener("change", pintar);
    });
    $("filtro-refresco").addEventListener("change", programarRefresco);
    $("boton-refrescar").addEventListener("click", function () { refrescar(); });

    document.addEventListener("portal:sesion", function (evento) {
      if (evento.detail && evento.detail.conectado) {
        refrescar();
        programarRefresco();
      } else {
        clearInterval(temporizador);
        datos = {};
      }
    });
    if (window.Portal && window.Portal.conectado()) { refrescar(); programarRefresco(); }
  }

  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", arrancar); }
  else { arrancar(); }
})();
