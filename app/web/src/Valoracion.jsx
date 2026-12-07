import { useState } from "react";
import { llamar, local } from "./api.js";
import { I } from "./ui.jsx";

const PROBLEMAS = [["incompleta", "Le falta algo"], ["incorrecta", "Es incorrecta"], ["peligrosa", "Es peligrosa: seguirla puede perjudicar a alguien"]];

// Pulgar arriba guarda «correcta» al momento; pulgar abajo pide el motivo. Se puede corregir: cuenta la última valoración.
export function Valoracion({ id, codigo }) {
  const [form, setForm] = useState("");      // "" | "bien" | "mal"
  const [v, setV] = useState("");
  const [com, setCom] = useState("");
  const [rev, setRev] = useState(local("revisor"));
  const [enviando, setEnviando] = useState(false);
  const [hecho, setHecho] = useState("");    // último veredicto guardado
  const [msg, setMsg] = useState("");

  async function mandar(veredicto, comentario = "") {
    setEnviando(true); setMsg("");
    try {
      local("revisor", rev);
      await llamar("/api/feedback", { respuesta_id: id, veredicto, comentario, revisor: rev, codigo });
      setHecho(veredicto); setForm("");
    } catch (e) { setMsg(e.message); }
    setEnviando(false);
  }
  const bien = hecho === "correcta" && form !== "mal", mal = form === "mal" || (!!hecho && hecho !== "correcta");

  return (
    <>
      <div className="valora">
        <span>¿Le sirvió?</span>
        <button className={"accion" + (bien ? " activo" : "")} onClick={() => mandar("correcta")} disabled={enviando || hecho === "correcta"} aria-pressed={bien} aria-label="Sí, es correcta" title="Es correcta"><I.Up size={17} /></button>
        <button className={"accion" + (mal ? " activo" : "")} onClick={() => setForm(form === "mal" ? "" : "mal")} disabled={enviando} aria-expanded={form === "mal"} aria-label="No, tiene un problema" title="Tiene un problema"><I.Down size={17} /></button>
      </div>
      {hecho && !form && (
        <p className="gracias" role="status">Valoración guardada. Gracias.
          {hecho === "correcta" && !com && <button onClick={() => setForm("bien")}>Añadir un comentario</button>}
        </p>
      )}
      {form && (
        <form className="valora-form" onSubmit={(e) => { e.preventDefault(); mandar(form === "bien" ? "correcta" : v, com); }}>
          {form === "mal" ? (
            <fieldset>
              <legend>¿Qué problema tiene?</legend>
              {PROBLEMAS.map(([k, t]) => <label key={k}><input type="radio" name={`val-${id}`} checked={v === k} onChange={() => setV(k)} /><span>{t}</span></label>)}
            </fieldset>
          ) : <h3>Su comentario</h3>}
          <textarea rows={3} maxLength={2000} value={com} onChange={(e) => setCom(e.target.value)} aria-label="Comentario"
            placeholder={form === "mal" ? "Qué debería decir. Si puede, indique el artículo (opcional)" : "Algo que convenga añadir o precisar"} />
          <input type="text" maxLength={80} value={rev} onChange={(e) => setRev(e.target.value)} placeholder="Su nombre (opcional)" aria-label="Su nombre" />
          <div className="valora-pie">
            <button type="submit" className="boton primario" disabled={enviando || (form === "mal" ? !v : !com.trim())}>Enviar valoración</button>
            <button type="button" className="boton plano" onClick={() => { setForm(""); setMsg(""); }}>Cancelar</button>
          </div>
        </form>
      )}
      {msg && <p className="error ancho" role="alert">{msg}</p>}
    </>
  );
}
