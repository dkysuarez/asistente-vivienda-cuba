import { useEffect, useRef, useState } from "react";
import { cargarChats, cargarPerfil, guardarChats, llamar, local, nuevoId, sesion, titular } from "./api.js";
import { Losa } from "./Losa.jsx";
import { Lateral } from "./Lateral.jsx";
import { Bienvenida } from "./Bienvenida.jsx";
import { Compositor } from "./Compositor.jsx";
import { Respuesta } from "./Respuesta.jsx";
import { Norma } from "./Norma.jsx";
import { Privacidad } from "./Privacidad.jsx";
import { Imprimible } from "./Imprimible.jsx";
import { Acceso, Aviso, Pensando, Toast, useToast, I } from "./ui.jsx";

export default function App() {
  const [codigo, setCodigo] = useState(sesion("codigo"));
  const [chats, setChats] = useState(cargarChats);
  const [activo, setActivo] = useState(null);
  const [cargandoEn, setCargandoEn] = useState(null);   // id de la consulta que espera respuesta
  const [errorAcceso, setErrorAcceso] = useState("");
  const [menu, setMenu] = useState(false);
  const [tema, setTema] = useState(0);
  const [servidor, setServidor] = useState(null);
  const [perfil, setPerfil] = useState(cargarPerfil);
  const [verPrivacidad, setVerPrivacidad] = useState(false);
  const [norma, setNorma] = useState(null);             // { datos, n }: respuesta y cita abiertas en el panel
  const [impresion, setImpresion] = useState(null);
  const { toast, avisar, cerrar } = useToast();
  const hilo = useRef(null);

  const cargando = cargandoEn !== null;
  const esperaAqui = cargando && cargandoEn === activo;
  const chat = chats.find((c) => c.id === activo);
  const mensajes = chat?.mensajes ?? [];
  const vacio = mensajes.length === 0;

  useEffect(() => { fetch("/salud").then((r) => r.json()).then(setServidor).catch(() => {}); }, []);
  useEffect(() => { guardarChats(chats); }, [chats]);
  useEffect(() => { setNorma(null); }, [activo, mensajes.length]);

  // Al enviar se baja hasta la pregunta; al llegar la respuesta, la pregunta queda arriba y se lee desde el principio.
  useEffect(() => {
    const el = hilo.current;
    if (!el) return;
    const ult = mensajes[mensajes.length - 1];
    if (!ult) { el.scrollTop = 0; return; }
    if (ult.rol === "yo" || esperaAqui) { el.scrollTo({ top: el.scrollHeight, behavior: "smooth" }); return; }
    const nodo = el.querySelector(`[data-m="${Math.max(0, mensajes.length - 2)}"]`);
    if (nodo) el.scrollTo({ top: nodo.getBoundingClientRect().top - el.getBoundingClientRect().top + el.scrollTop - 24, behavior: "smooth" });
  }, [mensajes.length, esperaAqui, activo]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!impresion) return undefined;
    const fin = () => setImpresion(null);
    window.addEventListener("afterprint", fin, { once: true });
    const t = setTimeout(() => window.print(), 60);
    return () => { clearTimeout(t); window.removeEventListener("afterprint", fin); };
  }, [impresion]);

  const editar = (id, fn) => setChats((cs) => cs.map((c) => (c.id === id ? { ...c, mensajes: fn(c.mensajes) } : c)));

  async function ejecutar(id, texto, previas) {
    setCargandoEn(id); setErrorAcceso("");
    try {
      const d = await llamar("/api/preguntar", { pregunta: texto, previas, codigo, perfil });
      editar(id, (ms) => [...ms, { rol: "bot", datos: d, pregunta: texto }]);
    } catch (e) {
      if (e.status === 401) { sesion("codigo", ""); setCodigo(""); setErrorAcceso(e.message); }
      editar(id, (ms) => [...ms, { rol: "error", texto: e.message, pregunta: texto, previas }]);
    }
    setCargandoEn(null);
  }

  function enviar(texto) {
    texto = texto.trim();
    if (!texto || cargando) return;
    const previas = [];
    const ult = mensajes[mensajes.length - 1];
    // si la persona contesta a una pregunta del asistente, se envía también lo que dijo antes
    if (ult?.rol === "bot" && ult.datos?.necesita_contexto) mensajes.filter((m) => m.rol === "yo").slice(-2).forEach((m) => previas.push(m.texto));
    const msg = { rol: "yo", texto };
    let id = activo;
    if (!id) { id = nuevoId(); setChats((cs) => [{ id, titulo: titular(texto), mensajes: [msg] }, ...cs]); setActivo(id); }
    else editar(id, (ms) => [...ms, msg]);
    ejecutar(id, texto, previas.slice(-2));
  }

  function reintentar(m) {
    editar(activo, (ms) => ms.filter((x) => x !== m));
    ejecutar(activo, m.pregunta, m.previas);
  }

  function borrarChat(id) {
    const i = chats.findIndex((c) => c.id === id), c = chats[i];
    setChats((cs) => cs.filter((x) => x.id !== id));
    if (activo === id) setActivo(null);
    avisar("Consulta borrada", { texto: "Deshacer", hacer: () => setChats((cs) => { const n = [...cs]; n.splice(Math.min(i, n.length), 0, c); return n; }) });
  }

  function aceptarCodigo(c) { sesion("codigo", c); setCodigo(c); setErrorAcceso(""); }
  function guardarPerfil(p) { setPerfil(p); local("perfil", JSON.stringify(p)); }
  const nueva = () => { setActivo(null); setMenu(false); setErrorAcceso(""); };
  const abrirPrivacidad = () => { setMenu(false); setVerPrivacidad(true); };
  const compositor = { enviar, cargando, codigo, avisar, perfil, guardarPerfil, abrirPrivacidad, enfocar: true };

  return (
    <div className="app">
      <Lateral abierto={menu} cerrar={() => setMenu(false)} chats={chats} activo={activo} abrir={(id) => { setActivo(id); setMenu(false); }} borrar={borrarChat} nueva={nueva} privacidad={abrirPrivacidad} />
      <main className="hoja">
        <header className="barra">
          <button className="redondo" onClick={() => setMenu(true)} aria-label="Abrir el menú"><I.Menu size={20} /></button>
          <span className="barra-marca"><Losa size={20} /> Trámites de vivienda</span>
          <button className="redondo" onClick={nueva} aria-label="Nueva consulta"><I.Plus size={20} /></button>
        </header>

        {servidor && !servidor.acceso_configurado && <Aviso>El servidor no tiene ACCESS_CODE. Añádelo al archivo .env y recarga la página.</Aviso>}
        {servidor?.modo_simulado && <Aviso suave>Modo simulado: estas respuestas no vienen del modelo; sirven para probar la página.</Aviso>}
        {servidor && servidor.acceso_configurado && !servidor.modo_simulado && !servidor.groq_configurada && <Aviso>Falta GROQ_API_KEY en el archivo .env.</Aviso>}

        <div className="hilo" ref={hilo} role="log" aria-live="polite">
          {vacio ? (
            <Bienvenida tema={tema} setTema={setTema} preguntar={enviar} codigo={codigo} aceptarCodigo={aceptarCodigo} error={errorAcceso} cargando={cargando} compositor={compositor} />
          ) : (
            <div className="columna">
              {mensajes.map((m, i) => (
                <div className={"fila " + (m.rol === "yo" ? "yo" : "bot")} key={`${activo}-${i}`} data-m={i}>
                  {m.rol === "yo" && <p className="burbuja">{m.texto}</p>}
                  {m.rol === "bot" && <Respuesta datos={m.datos} pregunta={m.pregunta} codigo={codigo} preguntar={enviar} esUltima={i === mensajes.length - 1} imprimir={setImpresion} avisar={avisar}
                    citaAbierta={norma?.datos === m.datos ? norma.n : null} verNorma={(n) => setNorma({ datos: m.datos, n })} />}
                  {m.rol === "error" && (
                    <div className="falla" role="alert">
                      <p>{m.texto}</p>
                      {i === mensajes.length - 1 && codigo && <button className="boton secundario" onClick={() => reintentar(m)} disabled={cargando}><I.Retry size={15} />Reintentar</button>}
                    </div>
                  )}
                </div>
              ))}
              {esperaAqui && <div className="fila bot"><Pensando /></div>}
            </div>
          )}
        </div>

        {!vacio && (codigo
          ? <Compositor key={activo} {...compositor} />
          : <div className="abajo"><Acceso aceptar={aceptarCodigo} error={errorAcceso} /></div>)}
      </main>

      {norma && <Norma datos={norma.datos} n={norma.n} cerrar={() => setNorma(null)} preguntar={codigo && !cargando ? enviar : null} />}
      <Privacidad abierto={verPrivacidad} cerrar={() => setVerPrivacidad(false)} />
      <Toast toast={toast} cerrar={cerrar} />
      <Imprimible datos={impresion} />
    </div>
  );
}
