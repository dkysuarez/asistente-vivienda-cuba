import { useEffect, useState } from "react";
import { donde, etiqueta, relacionadas } from "./citas.js";
import { Valoracion } from "./Valoracion.jsx";
import { I } from "./ui.jsx";

// La cita se nombra por su norma; al pulsarla se abre el texto literal en el panel.
function Cita({ n, fuentes, abierta, ver }) {
  const f = fuentes.find((x) => x.n === n);
  if (!f) return null;
  return <> <button className={"cita" + (abierta === n ? " activa" : "")} onClick={() => ver(n)} aria-label={`Ver la cita: ${f.norma}`}>{etiqueta(f.norma)}</button></>;
}

function Apunte({ titulo, items, tono = "" }) {
  if (!items?.length) return null;
  return (
    <li>
      <strong className={tono}>{titulo}</strong>{" "}
      {items.length === 1 ? items[0] : <ul className="puntos">{items.map((x, i) => <li key={i}>{x}</li>)}</ul>}
    </li>
  );
}

async function copiar(texto) {
  try { await navigator.clipboard.writeText(texto); return true; } catch { /* cae al método antiguo */ }
  try {
    const a = document.createElement("textarea");
    a.value = texto; a.style.position = "fixed"; a.style.opacity = "0";
    document.body.appendChild(a); a.select();
    const ok = document.execCommand("copy");
    a.remove();
    return ok;
  } catch { return false; }
}

export function Respuesta({ datos: d, pregunta, codigo, preguntar, esUltima, imprimir, avisar, citaAbierta, verNorma }) {
  const [hablando, setHablando] = useState(false);
  const voz = typeof window !== "undefined" && "speechSynthesis" in window;
  useEffect(() => () => { if (voz) window.speechSynthesis.cancel(); }, [voz]);

  if (d.fuera_de_alcance) return <p className="corta">{d.mensaje_alcance || "Solo puedo orientar sobre trámites de vivienda en Cuba."}</p>;

  const reglas = d.puntos.filter((p) => p.tipo === "regla");
  const pasos = d.puntos.filter((p) => p.tipo === "paso");
  const hayBase = d.puntos.length > 0;
  const sinEncontrar = d.no_encontre || [];
  // sin base, el primer «no encontré» ya es la respuesta principal (salvo si se está pidiendo contexto)
  const noConf = hayBase || d.necesita_contexto ? sinEncontrar : sinEncontrar.slice(1);
  const hayApuntes = noConf.length || d.puntos_dudosos?.length || d.sugerencias?.length;
  const otras = esUltima && !d.necesita_contexto ? relacionadas(pregunta) : [];
  const cita = (n) => <Cita n={n} fuentes={d.fuentes} abierta={citaAbierta} ver={verNorma} />;

  function textoPlano() {
    const fu = d.fuentes.map((f) => `[${f.n}] ${donde(f)}`).join("\n");
    return [d.respuesta_corta, pasos.length ? "\nQué debería hacer:\n" + pasos.map((p, i) => `${i + 1}. ${p.texto}`).join("\n") : "",
      reglas.length ? "\nLo que dice la norma:\n" + reglas.map((p) => `• ${p.texto}`).join("\n") : "",
      fu ? `\nFuentes:\n${fu}` : "", "\nOrientación basada en las normas cargadas; no sustituye a un abogado."].filter(Boolean).join("\n");
  }
  async function alCopiar() { avisar((await copiar(textoPlano())) ? "Copiado al portapapeles" : "No se pudo copiar"); }
  function alEscuchar() {
    const s = window.speechSynthesis;
    if (hablando) { s.cancel(); setHablando(false); return; }
    s.cancel();
    const u = new SpeechSynthesisUtterance([d.respuesta_corta, ...pasos.map((p, i) => `Paso ${i + 1}. ${p.texto}`)].filter(Boolean).join(". "));
    u.lang = "es-ES"; u.rate = 0.96; u.onend = () => setHablando(false); u.onerror = () => setHablando(false);
    setHablando(true); s.speak(u);
  }

  return (
    <article className="respuesta">
      {d.apoyo_emocional && <p>{d.apoyo_emocional}</p>}
      {d.aviso_vigencia && <p className="vigencia"><strong>Antes de seguir.</strong> {d.aviso_vigencia}</p>}

      {hayBase
        ? d.respuesta_corta && <p className="corta">{d.respuesta_corta}</p>
        : !d.necesita_contexto && <p className="corta">{sinEncontrar[0] || "No encontré en las normas cargadas nada que responda a esto."}</p>}

      {pasos.length > 0 && (
        <section>
          <h2>Qué debería hacer</h2>
          <ol className="pasos">{pasos.map((p, i) => <li key={i}><span className="num">{i + 1}</span><div>{p.texto}{cita(p.n)}</div></li>)}</ol>
        </section>
      )}
      {reglas.length > 0 && (
        <section>
          <h2>Lo que dice la norma</h2>
          <ul className="puntos">{reglas.map((p, i) => <li key={i}>{p.texto}{cita(p.n)}</li>)}</ul>
        </section>
      )}
      {d.necesita_contexto && d.preguntas_contexto?.length > 0 && (
        <section>
          <h2>Para orientarle mejor, cuénteme</h2>
          <ul className="puntos">{d.preguntas_contexto.map((q, i) => <li key={i}>{q}</li>)}</ul>
        </section>
      )}
      {hayApuntes ? (
        <section>
          <h2>Tenga en cuenta</h2>
          <ul className="apuntes">
            <Apunte titulo="Sin confirmar." items={noConf} tono="duda" />
            <Apunte titulo="Depende de la oficina." items={d.puntos_dudosos} />
            <Apunte titulo="Consejo, no es norma." items={d.sugerencias} />
          </ul>
        </section>
      ) : null}

      {(d.estado === "parcial" || d.afirmaciones_descartadas > 0) && (
        <p className="parcial">Respuesta parcial: omití {d.afirmaciones_descartadas > 1 ? `${d.afirmaciones_descartadas} afirmaciones` : d.afirmaciones_descartadas === 1 ? "una afirmación" : "lo"} que no pude comprobar contra el texto de la norma.</p>
      )}

      <div className="acciones">
        {d.fuentes.length > 0 && <button className={"accion" + (citaAbierta ? " activo" : "")} onClick={() => verNorma(d.fuentes[0].n)}><I.Book size={16} />{d.fuentes.length === 1 ? "1 cita comprobada" : `${d.fuentes.length} citas comprobadas`}</button>}
        {hayBase && <button className="accion" onClick={alCopiar}><I.Copy size={16} />Copiar</button>}
        {hayBase && voz && <button className="accion" onClick={alEscuchar} aria-pressed={hablando}>{hablando ? <I.Stop size={14} /> : <I.Speaker size={16} />}{hablando ? "Detener" : "Escuchar"}</button>}
        {pasos.length > 0 && <button className="accion" onClick={() => imprimir({ pregunta, corta: d.respuesta_corta, pasos, fuentes: d.fuentes })} title="Imprimir la lista de pasos"><I.Printer size={16} />Imprimir</button>}
        <Valoracion id={d.id} codigo={codigo} />
      </div>

      {otras.length > 0 && (
        <section className="otras">
          <h2>También puede preguntar</h2>
          <ul className="preguntas">{otras.map((q) => <li key={q}><button onClick={() => preguntar(q)} disabled={!codigo}><I.Reply size={16} /><span>{q}</span></button></li>)}</ul>
        </section>
      )}
    </article>
  );
}
