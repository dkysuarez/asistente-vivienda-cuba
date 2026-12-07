import { useEffect, useMemo, useRef, useState } from "react";
import { TEMAS } from "./preguntas.js";
import { Losa } from "./Losa.jsx";

const VEREDICTOS = [
  ["correcta", "Es correcta"],
  ["incompleta", "Le falta algo"],
  ["incorrecta", "Es incorrecta"],
  ["peligrosa", "Es peligrosa"],
];
const MAX = 800;

async function llamar(ruta, cuerpo) {
  const r = await fetch(ruta, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
  let datos = {};
  try { datos = await r.json(); } catch { /* sin JSON */ }
  if (!r.ok) {
    const e = new Error(typeof datos.detail === "string" ? datos.detail : r.status === 422 ? "Esa pregunta no es válida." : `Error ${r.status}`);
    e.status = r.status;
    throw e;
  }
  return datos;
}

const guardado = (k) => { try { return sessionStorage.getItem(k) || ""; } catch { return ""; } };
const guardar = (k, v) => { try { sessionStorage.setItem(k, v); } catch { /* sin almacenamiento */ } };
const recordado = (k) => { try { return localStorage.getItem(k) || ""; } catch { return ""; } };
const recordar = (k, v) => { try { localStorage.setItem(k, v); } catch { /* sin almacenamiento */ } };

export default function App() {
  const [codigo, setCodigo] = useState(guardado("codigo"));
  const [mensajes, setMensajes] = useState([]);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [menu, setMenu] = useState(false);
  const [tema, setTema] = useState(0);
  const [servidor, setServidor] = useState(null);
  const fin = useRef(null);

  useEffect(() => { fetch("/salud").then((r) => r.json()).then(setServidor).catch(() => {}); }, []);
  useEffect(() => { if (mensajes.length || cargando) fin.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [mensajes, cargando]);

  async function enviar(texto) {
    texto = texto.trim();
    if (!texto || cargando) return;
    const previas = [];
    const ultimo = mensajes[mensajes.length - 1];
    if (ultimo?.rol === "bot" && ultimo.datos?.necesita_contexto) {
      // la persona está contestando a una pregunta del asistente: se envía también lo que dijo antes
      mensajes.filter((m) => m.rol === "yo").slice(-2).forEach((m) => previas.push(m.texto));
    }
    setError("");
    setMensajes((m) => [...m, { rol: "yo", texto }]);
    setCargando(true);
    try {
      const d = await llamar("/api/preguntar", { pregunta: texto, previas: previas.slice(-2), codigo });
      setMensajes((m) => [...m, { rol: "bot", datos: d, pregunta: texto }]);
    } catch (e) {
      if (e.status === 401) { guardar("codigo", ""); setCodigo(""); }
      setError(e.message);
      setMensajes((m) => m.slice(0, -1));
    }
    setCargando(false);
  }

  function aceptarCodigo(c) { guardar("codigo", c); setCodigo(c); setError(""); }
  function nueva() { setMensajes([]); setError(""); setMenu(false); }
  function elegirTema(i) { setTema(i); setMensajes([]); setMenu(false); }

  const vacio = mensajes.length === 0;

  return (
    <div className="app">
      <Lateral abierto={menu} cerrar={() => setMenu(false)} tema={tema} elegirTema={elegirTema} nueva={nueva} />
      <main className="principal">
        <header className="barra">
          <button className="icono solo-movil" onClick={() => setMenu(true)} aria-label="Abrir el menú"><Hamburguesa /></button>
          <span className="barra-titulo"><Losa size={22} /> Trámites de vivienda</span>
          <button className="texto" onClick={nueva}>Nueva consulta</button>
        </header>

        {servidor && !servidor.acceso_configurado && <Aviso>El servidor no tiene ACCESS_CODE. Añádelo al archivo .env y recarga la página.</Aviso>}
        {servidor?.modo_simulado && <Aviso suave>Modo simulado: estas respuestas no vienen del modelo; sirven para probar la página.</Aviso>}
        {servidor && servidor.acceso_configurado && !servidor.modo_simulado && !servidor.groq_configurada && <Aviso>Falta GROQ_API_KEY en el archivo .env.</Aviso>}

        <div className="hilo" role="log" aria-live="polite">
          <div className="columna">
            {vacio && <Bienvenida tema={tema} setTema={setTema} preguntar={enviar} bloqueado={!codigo} acceso={<Acceso aceptar={aceptarCodigo} error={error} />} />}
            {mensajes.map((m, i) =>
              m.rol === "yo" ? <Burbuja key={i} texto={m.texto} /> : <Respuesta key={i} datos={m.datos} pregunta={m.pregunta} codigo={codigo} preguntar={enviar} esUltima={i === mensajes.length - 1} />
            )}
            {cargando && <Pensando />}
            {error && <p className="error" role="alert">{error}</p>}
            <div ref={fin} />
          </div>
        </div>

        {codigo ? <Compositor enviar={enviar} cargando={cargando} /> : (!vacio && <Acceso aceptar={aceptarCodigo} error={error} />)}
      </main>
    </div>
  );
}

function Aviso({ children, suave }) { return <p className={"aviso-servidor" + (suave ? " suave" : "")} role="status">{children}</p>; }

function Hamburguesa() {
  return <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>;
}

function Lateral({ abierto, cerrar, tema, elegirTema, nueva }) {
  return (
    <>
      {abierto && <div className="velo" onClick={cerrar} />}
      <aside className={"lateral" + (abierto ? " abierto" : "")} aria-label="Menú">
        <div className="marca"><Losa size={34} /><div><strong>Trámites de vivienda</strong><span>Prototipo en revisión</span></div></div>
        <button className="nueva" onClick={nueva}><span aria-hidden="true">+</span> Nueva consulta</button>
        <nav>
          <p className="lateral-titulo">Preguntas frecuentes</p>
          <ul>
            {TEMAS.map((t, i) => (
              <li key={t.nombre}><button className={i === tema ? "activo" : ""} onClick={() => elegirTema(i)}>{t.nombre}</button></li>
            ))}
          </ul>
        </nav>
        <p className="lateral-pie">Orienta con lo que dicen las normas cargadas (Ley 187 de la Vivienda y sus reglamentos, Ley 175 del Notariado y otras). No es asesoría legal y puede equivocarse. Guardamos preguntas y valoraciones para revisarlas; no escriba su carné, dirección ni teléfono.</p>
      </aside>
    </>
  );
}

function Bienvenida({ tema, setTema, preguntar, bloqueado, acceso }) {
  const [todas, setTodas] = useState(false);
  const lista = TEMAS[tema].preguntas;
  const visibles = todas ? lista : lista.slice(0, 4);
  return (
    <section className="bienvenida">
      <Losa size={44} />
      <h1>Hola. ¿En qué le puedo ayudar con su vivienda?</h1>
      <p className="sub">Cuénteme su duda con sus palabras. Le respondo con lo que dicen las normas y le enseño de dónde sale cada cosa.</p>
      {bloqueado && acceso}
      <div className="temas" role="tablist" aria-label="Temas">
        {TEMAS.map((t, i) => (
          <button key={t.nombre} role="tab" aria-selected={i === tema} className={i === tema ? "activo" : ""} onClick={() => { setTema(i); setTodas(false); }}>{t.nombre}</button>
        ))}
      </div>
      <ul className="sugeridas">
        {visibles.map((p) => (
          <li key={p}><button onClick={() => preguntar(p)} disabled={bloqueado}>{p}</button></li>
        ))}
      </ul>
      {lista.length > 4 && <button className="mas" onClick={() => setTodas(!todas)}>{todas ? "Ver menos" : `Ver las ${lista.length - 4} restantes`}</button>}
    </section>
  );
}

function Burbuja({ texto }) { return <div className="fila yo"><p className="burbuja">{texto}</p></div>; }

function Pensando() {
  return <div className="fila bot"><Losa size={26} className="avatar" /><div className="pensando" role="status"><span /><span /><span /><em>Buscando en las normas</em></div></div>;
}

function Acceso({ aceptar, error }) {
  const [v, setV] = useState("");
  return (
    <form className="acceso" onSubmit={(e) => { e.preventDefault(); if (v.trim()) aceptar(v.trim()); }}>
      <label htmlFor="codigo">Código de acceso</label>
      <div className="acceso-fila">
        <input id="codigo" type="password" autoComplete="off" maxLength={200} value={v} onChange={(e) => setV(e.target.value)} placeholder="El que le dieron para revisar el prototipo" />
        <button type="submit" disabled={!v.trim()}>Entrar</button>
      </div>
      {error && <p className="error">{error}</p>}
    </form>
  );
}

function Compositor({ enviar, cargando }) {
  const [t, setT] = useState("");
  const ref = useRef(null);
  useEffect(() => { const e = ref.current; if (e) { e.style.height = "auto"; e.style.height = Math.min(e.scrollHeight, 180) + "px"; } }, [t]);
  function ir() { if (t.trim() && !cargando) { enviar(t); setT(""); } }
  return (
    <div className="compositor">
      <div className="caja">
        <textarea ref={ref} rows={1} maxLength={MAX} value={t} placeholder="Escriba su pregunta"
          onChange={(e) => setT(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ir(); } }} aria-label="Su pregunta" />
        <button onClick={ir} disabled={!t.trim() || cargando} aria-label="Enviar la pregunta">
          <svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 10l14-7-4 14-3-6z" fill="currentColor" /></svg>
        </button>
      </div>
      <p className="pie">{t.length > MAX - 150 ? `${t.length} de ${MAX} caracteres. ` : ""}Orientación basada en las normas cargadas; no sustituye a un abogado.</p>
    </div>
  );
}

function Respuesta({ datos: d, pregunta, codigo, preguntar, esUltima }) {
  const [abierta, setAbierta] = useState(false);
  const [resalta, setResalta] = useState(null);
  const fuentes = useRef(null);

  function verFuente(n) {
    setAbierta(true); setResalta(n);
    setTimeout(() => document.getElementById(`fuente-${d.id}-${n}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
  }

  if (d.fuera_de_alcance) {
    return <div className="fila bot"><Losa size={26} className="avatar" /><div className="respuesta"><p className="texto">{d.mensaje_alcance || "Solo puedo orientar sobre trámites de vivienda en Cuba."}</p></div></div>;
  }
  const hayBase = d.puntos.length > 0;
  const reglas = d.puntos.filter((p) => p.tipo === "regla");
  const pasos = d.puntos.filter((p) => p.tipo === "paso");

  return (
    <div className="fila bot">
      <Losa size={26} className="avatar" />
      <article className="respuesta">
        {d.apoyo_emocional && <p className="apoyo">{d.apoyo_emocional}</p>}
        {d.aviso_vigencia && <p className="vigencia"><strong>Antes de seguir:</strong> {d.aviso_vigencia}</p>}

        {hayBase ? (
          <>
            {d.respuesta_corta && <p className="corta">{d.respuesta_corta}</p>}
            {reglas.length > 0 && (
              <section>
                <h3>Lo que dice la norma</h3>
                <ul className="puntos">
                  {reglas.map((p, i) => <li key={i}>{p.texto}<Marca n={p.n} ir={verFuente} /></li>)}
                </ul>
              </section>
            )}
            {pasos.length > 0 && (
              <section>
                <h3>Qué debería hacer</h3>
                <ol className="puntos pasos">
                  {pasos.map((p, i) => <li key={i}>{p.texto}<Marca n={p.n} ir={verFuente} /></li>)}
                </ol>
              </section>
            )}
          </>
        ) : (
          !d.necesita_contexto && <p className="corta">{d.no_encontre?.[0] || "No encontré en las normas cargadas nada que responda a esto."}</p>
        )}

        {d.necesita_contexto && d.preguntas_contexto.length > 0 && (
          <section className="contexto">
            <h3>Para orientarle mejor, cuénteme</h3>
            <ul>{d.preguntas_contexto.map((q, i) => <li key={i}>{q}</li>)}</ul>
            {esUltima && <p className="nota">Escriba sus respuestas en el cuadro de abajo.</p>}
          </section>
        )}

        {(hayBase ? d.no_encontre : d.no_encontre.slice(1)).length > 0 && (
          <section className="suave">
            <h3>Lo que no pude confirmar</h3>
            <ul>{(hayBase ? d.no_encontre : d.no_encontre.slice(1)).map((x, i) => <li key={i}>{x}</li>)}</ul>
          </section>
        )}
        {d.puntos_dudosos.length > 0 && (
          <section className="suave">
            <h3>Depende de la oficina</h3>
            <ul>{d.puntos_dudosos.map((x, i) => <li key={i}>{x}</li>)}</ul>
          </section>
        )}
        {d.sugerencias.length > 0 && (
          <section className="suave">
            <h3>Para avanzar</h3>
            <ul>{d.sugerencias.map((x, i) => <li key={i}>{x}</li>)}</ul>
          </section>
        )}

        {d.fuentes.length > 0 && (
          <details className="fuentes" open={abierta} onToggle={(e) => setAbierta(e.currentTarget.open)} ref={fuentes}>
            <summary>{d.fuentes.length === 1 ? "Fuente" : `${d.fuentes.length} fuentes`}</summary>
            <ol>
              {d.fuentes.map((f) => (
                <li key={f.n} id={`fuente-${d.id}-${f.n}`} className={resalta === f.n ? "resaltada" : ""} value={f.n}>
                  <p className="donde">{f.norma}{f.pagina ? `, pág. ${f.pagina}` : ""}{f.gaceta ? ` (${f.gaceta})` : ""}</p>
                  <blockquote>{f.cita}</blockquote>
                </li>
              ))}
            </ol>
            <p className="nota">Las citas están copiadas tal cual de la norma, y el sistema comprobó que existen.</p>
          </details>
        )}

        {d.afirmaciones_descartadas > 0 && <p className="nota">Omití {d.afirmaciones_descartadas === 1 ? "una afirmación" : `${d.afirmaciones_descartadas} afirmaciones`} que no pude comprobar contra el texto de la norma.</p>}

        <Valoracion id={d.id} codigo={codigo} />
      </article>
    </div>
  );
}

function Marca({ n, ir }) {
  return <button className="marca-cita" onClick={() => ir(n)} aria-label={`Ver la fuente ${n}`}>{n}</button>;
}

function Valoracion({ id, codigo }) {
  const [v, setV] = useState("");
  const [com, setCom] = useState("");
  const [rev, setRev] = useState(recordado("revisor"));
  const [estado, setEstado] = useState("");
  const [msg, setMsg] = useState("");

  async function enviar() {
    setEstado("enviando"); setMsg("");
    try {
      recordar("revisor", rev);
      await llamar("/api/feedback", { respuesta_id: id, veredicto: v, comentario: com, revisor: rev, codigo });
      setEstado("hecho");
    } catch (e) { setEstado(""); setMsg(e.message); }
  }

  if (estado === "hecho") return <p className="gracias">Gracias. Su valoración quedó guardada.</p>;
  return (
    <div className="valoracion">
      <p>¿Le sirvió esta respuesta?</p>
      <div className="veredictos">
        {VEREDICTOS.map(([k, t]) => (
          <button key={k} className={"v-" + k + (v === k ? " activo" : "")} aria-pressed={v === k} onClick={() => setV(k)}>{t}</button>
        ))}
      </div>
      {v && (
        <div className="valoracion-form">
          <textarea rows={3} maxLength={2000} value={com} onChange={(e) => setCom(e.target.value)} placeholder="¿Qué debería decir o qué está mal? (opcional)" aria-label="Comentario" />
          <input maxLength={80} value={rev} onChange={(e) => setRev(e.target.value)} placeholder="Su nombre (opcional)" aria-label="Su nombre" />
          <button className="enviar-v" onClick={enviar} disabled={estado === "enviando"}>Guardar valoración</button>
          {msg && <p className="error">{msg}</p>}
        </div>
      )}
    </div>
  );
}
