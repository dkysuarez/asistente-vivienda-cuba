import { useEffect, useRef, useState } from "react";
import { MAX, transcribir } from "./api.js";
import { Situacion } from "./Situacion.jsx";
import * as I from "./icons.jsx";

const TIPOS = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
const extension = (m) => (m.includes("mp4") ? "m4a" : m.includes("ogg") ? "ogg" : "webm");
const reloj = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

// Dictado: graba en el navegador y el servidor lo transcribe (así funciona igual en cualquier navegador, sin depender de Google).
function useDictado({ codigo, alTexto, avisar }) {
  const [estado, setEstado] = useState("quieto"); // quieto | grabando | transcribiendo
  const [seg, setSeg] = useState(0);
  const mr = useRef(null), trozos = useRef([]), flujo = useRef(null), tic = useRef(null);
  const soportado = typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia && typeof window !== "undefined" && "MediaRecorder" in window;

  function soltar() { clearInterval(tic.current); flujo.current?.getTracks().forEach((t) => t.stop()); flujo.current = null; }
  useEffect(() => soltar, []);
  useEffect(() => { if (estado === "grabando" && seg >= 60) parar(); }, [seg, estado]);

  async function iniciar() {
    try {
      flujo.current = await navigator.mediaDevices.getUserMedia({ audio: true });
      const tipo = TIPOS.find((t) => MediaRecorder.isTypeSupported(t)) || "";
      const r = new MediaRecorder(flujo.current, tipo ? { mimeType: tipo } : undefined);
      trozos.current = [];
      r.ondataavailable = (e) => { if (e.data.size) trozos.current.push(e.data); };
      r.onstop = async () => {
        soltar();
        const mime = r.mimeType || tipo || "audio/webm";
        setEstado("transcribiendo");
        try {
          const { texto } = await transcribir(new Blob(trozos.current, { type: mime }), `voz.${extension(mime)}`, codigo);
          if (texto) alTexto(texto); else avisar("No se entendió el audio. Inténtelo otra vez.");
        } catch (e) { avisar(e.message); }
        setEstado("quieto");
      };
      mr.current = r; r.start(); setSeg(0); setEstado("grabando");
      tic.current = setInterval(() => setSeg((s) => s + 1), 1000);
    } catch { soltar(); avisar("No se pudo usar el micrófono. Revise el permiso del navegador."); }
  }
  function parar() { if (mr.current?.state === "recording") mr.current.stop(); }
  return { estado, seg, soportado, alternar: () => (estado === "grabando" ? parar() : estado === "quieto" ? iniciar() : null) };
}

export function Compositor({ enviar, cargando, codigo, avisar, centrado, enfocar, perfil, guardarPerfil, abrirPrivacidad }) {
  const [t, setT] = useState("");
  const ref = useRef(null);
  const voz = useDictado({ codigo, avisar, alTexto: (x) => setT((a) => ((a ? a.replace(/\s+$/, "") + " " : "") + x).slice(0, MAX)) });
  const grabando = voz.estado === "grabando", trans = voz.estado === "transcribiendo";
  const listo = !!t.trim() && !cargando && voz.estado === "quieto";

  useEffect(() => { const e = ref.current; if (e) { e.style.height = "auto"; e.style.height = Math.min(e.scrollHeight, 180) + "px"; } }, [t, voz.estado]);
  useEffect(() => { if (enfocar && window.matchMedia?.("(pointer: fine)").matches) ref.current?.focus(); }, [enfocar]);

  function ir() { if (listo) { enviar(t); setT(""); } }

  return (
    <div className={"compositor" + (centrado ? " centrado" : " abajo")}>
      <div className={"caja" + (grabando ? " grabando" : "")}>
        {grabando || trans ? (
          <p className="estado-voz" role="status">
            {grabando ? <><span className="punto" /> Escuchando… {reloj(voz.seg)}</> : "Pasando su voz a texto…"}
          </p>
        ) : (
          <textarea ref={ref} rows={centrado ? 2 : 1} maxLength={MAX} value={t} placeholder="Escriba su pregunta" aria-label="Su pregunta"
            onChange={(e) => setT(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); ir(); } }} />
        )}
        <div className="herramientas">
          <Situacion perfil={perfil} guardar={guardarPerfil} />
          {t.length > MAX - 150 && <span className="contador">{t.length} de {MAX}</span>}
          {voz.soportado && (
            <button type="button" className={"redondo" + (grabando ? " grabando" : "")} onClick={voz.alternar} disabled={trans}
              aria-label={grabando ? "Terminar de dictar" : "Dictar la pregunta con la voz"} title={grabando ? "Terminar" : "Dictar"}>
              {grabando ? <I.Stop size={16} /> : <I.Mic size={18} />}
            </button>
          )}
          <button type="button" className="redondo enviar" onClick={ir} disabled={!listo} aria-label="Enviar la pregunta"><I.Rayo size={18} /></button>
        </div>
      </div>
      <p className="pie">No sustituye a un abogado. No escriba su carné, dirección ni teléfono. <button type="button" onClick={abrirPrivacidad}>Qué se guarda</button></p>
    </div>
  );
}
