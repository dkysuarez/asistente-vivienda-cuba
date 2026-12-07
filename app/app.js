(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  // Todo lo que llega del servidor se pinta con textContent: nada se interpreta como HTML.
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  var codigo = $("codigo"), pregunta = $("pregunta"), enviar = $("enviar"), estado = $("estado"), resultado = $("resultado");
  codigo.value = sessionStorage.getItem("codigo") || "";
  if (localStorage.getItem("antes-visto")) $("antes").open = false;
  $("antes").addEventListener("toggle", function () { if (!$("antes").open) localStorage.setItem("antes-visto", "1"); });

  // Estado del servidor: avisa si falta configurar algo en vez de dejar al usuario sin saber qué pasa
  fetch("/salud").then(function (r) { return r.json(); }).then(function (s) {
    var b = $("banner"), msg = null, info = false;
    if (!s.acceso_configurado) msg = "El servidor no tiene ACCESS_CODE. Añade una línea ACCESS_CODE=un-código-largo al archivo .env, guárdalo y vuelve a cargar esta página.";
    else if (s.modo_simulado) { msg = "Modo simulado: estas respuestas no vienen del modelo, sirven para probar la página."; info = true; }
    else if (!s.groq_configurada) msg = "Falta GROQ_API_KEY en el archivo .env: sin ella no se pueden generar respuestas.";
    if (msg) { b.textContent = msg; b.className = "banner" + (info ? " info" : ""); b.hidden = false; }
  }).catch(function () {});

  pregunta.addEventListener("input", function () { $("contador").textContent = pregunta.value.length + " de 800"; });
  Array.prototype.forEach.call(document.querySelectorAll(".ej"), function (b) {
    b.addEventListener("click", function () { pregunta.value = b.textContent; pregunta.dispatchEvent(new Event("input")); pregunta.focus(); });
  });
  $("cambiar").addEventListener("click", function () { $("sesion").hidden = false; $("sesion-ok").hidden = true; codigo.value = ""; codigo.focus(); });

  function mensaje(txt, error) { estado.textContent = txt || ""; estado.className = "estado" + (error ? " error" : ""); }

  async function llamar(ruta, cuerpo) {
    var r = await fetch(ruta, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
    var datos = {};
    try { datos = await r.json(); } catch (e) { /* sin JSON */ }
    if (!r.ok) {
      var d = datos.detail;
      throw new Error(typeof d === "string" ? d : (r.status === 422 ? "La pregunta no es válida." : "Error " + r.status));
    }
    return datos;
  }

  enviar.addEventListener("click", async function () {
    var texto = pregunta.value.trim();
    if (!texto) { mensaje("Escribe tu pregunta primero.", true); return; }
    enviar.disabled = true; mensaje("Buscando en las normas… puede tardar unos segundos.");
    resultado.replaceChildren();
    try {
      var d = await llamar("/api/preguntar", { pregunta: texto, codigo: codigo.value });
      sessionStorage.setItem("codigo", codigo.value);
      $("sesion").hidden = true; $("sesion-ok").hidden = false;
      mensaje("");
      pintar(d, texto);
      resultado.firstChild.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (e) { mensaje(e.message, true); }
    enviar.disabled = false;
  });

  var SELLO = { ok: "Citas comprobadas", parcial: "Respuesta parcial: se omitió lo que no se pudo comprobar", sin_base: "Sin base en las normas cargadas", fuera_de_alcance: "Fuera del alcance" };

  function lista(titulo, items) {
    if (!items || !items.length) return null;
    var s = el("div", "bloque"); s.appendChild(el("h2", null, titulo));
    var ul = el("ul"); items.forEach(function (t) { ul.appendChild(el("li", null, t)); }); s.appendChild(ul); return s;
  }
  // Una afirmación (o un paso) con su fuente a un lado, como nota al margen
  function hallazgo(x, campo, numero) {
    var f = el("div", "hallazgo"), m = el("div", "margen");
    if (numero) m.appendChild(el("span", "num", String(numero)));
    m.appendChild(el("strong", null, x.fuente));
    m.appendChild(document.createTextNode("pág. " + x.pagina + (x.gaceta ? ", " + x.gaceta : "")));
    m.appendChild(el("div", "ok", "cita comprobada"));
    var c = el("div"); c.appendChild(el("p", "dice", x[campo])); c.appendChild(el("blockquote", "cita", "«" + x.cita_textual + "»"));
    f.appendChild(m); f.appendChild(c); return f;
  }
  function citado(titulo, items, campo, numerar) {
    if (!items || !items.length) return null;
    var s = el("div", "bloque"); s.appendChild(el("h2", null, titulo));
    items.forEach(function (x, i) { s.appendChild(hallazgo(x, campo, numerar ? (x.orden || i + 1) : 0)); });
    return s;
  }

  function pintar(d, texto) {
    var h = el("article", "hoja");
    var cab = el("div", "hoja-cab");
    cab.appendChild(el("p", "eco", "«" + texto + "»"));
    cab.appendChild(el("div", "sello s-" + d.estado, SELLO[d.estado] || d.estado));
    h.appendChild(cab);
    if (d.apoyo_emocional) h.appendChild(el("p", "humano", d.apoyo_emocional));
    if (d.fuera_de_alcance) h.appendChild(el("p", "humano", d.mensaje_alcance));
    if (d.aviso_vigencia) { var a = el("p", "vigencia"); a.appendChild(el("strong", null, "Vigencia. ")); a.appendChild(document.createTextNode(d.aviso_vigencia)); h.appendChild(a); }
    [d.necesita_contexto ? lista("Antes de seguir, cuéntame", d.preguntas_contexto) : null,
     citado("Lo que dice la norma", d.que_dice_la_norma, "afirmacion", false),
     citado("Pasos que marca la norma", d.pasos, "paso", true),
     lista("Sugerencias sin respaldo directo en la norma (confírmalas en la oficina)", d.sugerencias),
     lista("Puntos que dependen de la oficina", d.puntos_dudosos)].forEach(function (s) { if (s) h.appendChild(s); });
    if (d.no_encontre && d.no_encontre.length) {
      var f = el("div", "falta"); f.appendChild(el("h2", null, "Lo que no encontré"));
      var ul = el("ul"); d.no_encontre.forEach(function (t) { ul.appendChild(el("li", null, t)); }); f.appendChild(ul); h.appendChild(f);
    }
    if (d.resumen && d.estado !== "sin_base" && d.estado !== "fuera_de_alcance") {
      var r = el("p", "resumen"); r.appendChild(el("strong", null, "Resumen del asistente, sin verificar: ")); r.appendChild(document.createTextNode(d.resumen)); h.appendChild(r);
    }
    h.appendChild(el("p", "hoja-pie", "Orientación basada en las normas cargadas; no es asesoría legal. Normas consultadas: " + ((d.fuentes_consultadas || []).join("; ") || "ninguna") + "."));
    resultado.appendChild(h);
    resultado.appendChild(valoracion(d.id));
  }

  function valoracion(id) {
    var v = el("div", "valoracion"), fs = el("fieldset"), elegido = null;
    fs.appendChild(el("legend", null, "Valora esta respuesta"));
    var ops = el("div", "opciones");
    [["correcta", "Correcta", ""], ["incompleta", "Incompleta", ""], ["incorrecta", "Incorrecta", "mala"], ["peligrosa", "Peligrosa o engañosa", "mala"]].forEach(function (p) {
      var l = el("label", "opcion " + p[2]), i = el("input"); i.type = "radio"; i.name = "valoracion-" + id; i.value = p[0];
      i.addEventListener("change", function () { elegido = p[0]; });
      l.appendChild(i); l.appendChild(el("span", null, p[1])); ops.appendChild(l);
    });
    fs.appendChild(ops);
    var com = el("textarea"); com.maxLength = 2000; com.setAttribute("aria-label", "Comentario");
    com.placeholder = "¿Qué está bien, qué falta o qué es incorrecto? Si puedes, indica el artículo o la práctica que lo respalda."; fs.appendChild(com);
    var nom = el("input"); nom.type = "text"; nom.maxLength = 80; nom.setAttribute("aria-label", "Tu nombre"); nom.placeholder = "Tu nombre (opcional)"; fs.appendChild(nom);
    var fila = el("div", "acciones"), msg = el("span", "peq"), env = el("button", "principal", "Guardar valoración"); env.type = "button";
    env.addEventListener("click", async function () {
      if (!elegido) { msg.textContent = "Elige una valoración."; msg.className = "error-msg"; return; }
      env.disabled = true;
      try {
        await llamar("/api/feedback", { respuesta_id: id, veredicto: elegido, comentario: com.value, revisor: nom.value, codigo: codigo.value });
        msg.textContent = "Valoración guardada. Gracias."; msg.className = "ok-msg";
      } catch (e) { msg.textContent = e.message; msg.className = "error-msg"; env.disabled = false; }
    });
    fila.appendChild(msg); fila.appendChild(env); fs.appendChild(fila); v.appendChild(fs); return v;
  }

  $("exportar").addEventListener("click", async function (ev) {
    ev.preventDefault();
    var admin = window.prompt("Código de administrador:");
    if (!admin) return;
    var r = await fetch("/admin/exportar.csv", { headers: { "X-Admin-Code": admin } });
    if (!r.ok) { mensaje("No se pudo exportar: código incorrecto o ADMIN_CODE sin configurar.", true); return; }
    var url = URL.createObjectURL(await r.blob()), a = document.createElement("a");
    a.href = url; a.download = "revision_respuestas.csv"; document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
  });
})();
