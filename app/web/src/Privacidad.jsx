import { useEffect, useRef } from "react";
import { I } from "./ui.jsx";

export function Privacidad({ abierto, cerrar }) {
  const ref = useRef(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (abierto && !d.open) d.showModal();
    if (!abierto && d.open) d.close();
  }, [abierto]);
  return (
    <dialog ref={ref} className="dialogo" onClose={cerrar} onClick={(e) => { if (e.target === ref.current) cerrar(); }} aria-labelledby="priv-t">
      <div className="dialogo-cuerpo">
        <div className="dialogo-cab">
          <h2 id="priv-t">Privacidad y límites</h2>
          <button type="button" className="redondo" onClick={cerrar} aria-label="Cerrar"><I.Close size={18} /></button>
        </div>
        <h3>Qué puede hacer</h3>
        <p>Orienta con lo que dicen las normas cargadas (Ley 187 de la Vivienda y sus reglamentos, Ley 175 del Notariado y otras). No es asesoría legal y puede equivocarse.</p>
        <h3>Qué se guarda</h3>
        <p>Guardamos las preguntas y las valoraciones para revisarlas. Su historial de consultas y «Mi situación» se guardan en este navegador; su situación se envía con cada pregunta.</p>
        <h3>Qué sale de aquí</h3>
        <p>El texto de su pregunta (o su voz, si dicta) se envía a servicios externos de inteligencia artificial. No escriba su carné, dirección ni teléfono.</p>
      </div>
    </dialog>
  );
}
