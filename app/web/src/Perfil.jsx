import { useEffect, useRef, useState } from "react";
import { PROVINCIAS, RESIDENCIA, ROL, VIVIENDA } from "./api.js";
import { Segmentos, I } from "./ui.jsx";

const VACIO = { provincia: "", residencia: "", rol: "", vivienda: "" };

export function Perfil({ abierto, cerrar, perfil, guardar }) {
  const ref = useRef(null);
  const [b, setB] = useState(perfil);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (abierto && !d.open) { setB(perfil); d.showModal(); }
    if (!abierto && d.open) d.close();
  }, [abierto]); // eslint-disable-line react-hooks/exhaustive-deps
  const set = (k) => (v) => setB((x) => ({ ...x, [k]: v }));

  return (
    <dialog ref={ref} className="dialogo" onClose={cerrar} onClick={(e) => { if (e.target === ref.current) cerrar(); }} aria-labelledby="perfil-t">
      <form className="dialogo-cuerpo" onSubmit={(e) => { e.preventDefault(); guardar(b); cerrar(); }}>
        <div className="dialogo-cab">
          <h2 id="perfil-t">Su perfil</h2>
          <button type="button" className="icono" onClick={cerrar} aria-label="Cerrar"><I.Close size={18} /></button>
        </div>
        <p className="dialogo-nota">Es opcional. Ayuda a afinar la respuesta (no es lo mismo vivir en Cuba que fuera, ni ser titular que heredero). Se guarda solo en este navegador y se envía con cada pregunta.</p>

        <label className="campo">
          <span>Provincia de la vivienda</span>
          <select value={b.provincia} onChange={(e) => set("provincia")(e.target.value)}>
            <option value="">Sin indicar</option>
            {PROVINCIAS.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </label>
        <div className="campo"><span id="p-res">Usted vive</span><Segmentos nombre="Dónde vive" valor={b.residencia} opciones={RESIDENCIA} onChange={set("residencia")} /></div>
        <div className="campo"><span id="p-rol">Su relación con la vivienda</span><Segmentos nombre="Relación con la vivienda" valor={b.rol} opciones={ROL} onChange={set("rol")} /></div>
        <div className="campo"><span id="p-viv">La vivienda es</span><Segmentos nombre="Tipo de vivienda" valor={b.vivienda} opciones={VIVIENDA} onChange={set("vivienda")} /></div>

        <div className="dialogo-pie">
          <button type="button" className="ghost" onClick={() => setB(VACIO)}>Borrar perfil</button>
          <span />
          <button type="button" className="secundario" onClick={cerrar}>Cancelar</button>
          <button type="submit" className="primario">Guardar</button>
        </div>
      </form>
    </dialog>
  );
}
