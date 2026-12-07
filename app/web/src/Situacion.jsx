import { useEffect, useRef, useState } from "react";
import { PROVINCIAS, RESIDENCIA, ROL, VIVIENDA, resumenPerfil } from "./api.js";
import * as I from "./icons.jsx";

const VACIO = { provincia: "", residencia: "", rol: "", vivienda: "" };
const CAMPOS = [
  ["provincia", "La vivienda está en", PROVINCIAS.map((p) => [p, p])],
  ["residencia", "Yo vivo", RESIDENCIA],
  ["rol", "Soy", ROL],
  ["vivienda", "La vivienda es", VIVIENDA],
];

// El perfil, dentro del cuadro de escribir. Cada cambio se guarda al momento.
export function Situacion({ perfil, guardar }) {
  const [abierto, setAbierto] = useState(false);
  const ref = useRef(null), boton = useRef(null);
  useEffect(() => {
    if (!abierto) return undefined;
    const fuera = (e) => { if (!ref.current?.contains(e.target)) setAbierto(false); };
    const tecla = (e) => { if (e.key === "Escape") { setAbierto(false); boton.current?.focus(); } };
    document.addEventListener("pointerdown", fuera);
    document.addEventListener("keydown", tecla);
    return () => { document.removeEventListener("pointerdown", fuera); document.removeEventListener("keydown", tecla); };
  }, [abierto]);

  return (
    <div className="situacion" ref={ref}>
      <button ref={boton} type="button" className={"situacion-btn" + (abierto ? " activo" : "")} onClick={() => setAbierto(!abierto)} aria-expanded={abierto}>
        <I.Home size={16} /><span>{resumenPerfil(perfil) || "Mi situación"}</span><I.ChevronDown size={14} />
      </button>
      {abierto && (
        <div className="globo" role="group" aria-label="Mi situación">
          <h2>Mi situación</h2>
          <p>Opcional. Ayuda a que la respuesta sea para su caso. Se guarda en este navegador y se envía con cada pregunta.</p>
          {CAMPOS.map(([k, texto, opciones]) => (
            <label key={k}>
              <span>{texto}</span>
              <select value={perfil[k]} onChange={(e) => guardar({ ...perfil, [k]: e.target.value })}>
                <option value="">Sin indicar</option>
                {opciones.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
              </select>
            </label>
          ))}
          <div className="globo-pie">
            <button type="button" className="boton plano" onClick={() => guardar(VACIO)}>Borrar</button>
            <button type="button" className="boton primario" onClick={() => { setAbierto(false); boton.current?.focus(); }}>Listo</button>
          </div>
        </div>
      )}
    </div>
  );
}
