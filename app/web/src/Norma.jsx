import { useEffect, useRef } from "react";
import { recorte } from "./citas.js";
import { I } from "./ui.jsx";

// Panel con las citas de una respuesta: al lado en escritorio, desde abajo en el móvil.
export function Norma({ datos, n, cerrar, preguntar }) {
  const panel = useRef(null), boton = useRef(null);

  useEffect(() => {
    const antes = document.activeElement;
    boton.current?.focus({ preventScroll: true });
    return () => { if (antes?.isConnected) antes.focus({ preventScroll: true }); };
  }, []);
  useEffect(() => {
    const tecla = (e) => { if (e.key === "Escape") cerrar(); };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [cerrar]);
  useEffect(() => {
    const p = panel.current, el = p?.querySelector(`[data-f="${n}"]`);
    if (el) p.scrollTo({ top: el.offsetTop - 8, behavior: "smooth" });
  }, [n, datos]);

  return (
    <>
      <div className="velo-norma" onClick={cerrar} />
      <aside className="norma" aria-label="Citas de la respuesta">
        <header className="norma-cab">
          <h2>Dónde lo dice</h2>
          <button ref={boton} className="redondo" onClick={cerrar} aria-label="Cerrar"><I.Close size={18} /></button>
        </header>
        <div className="norma-lista" ref={panel}>
          {datos.fuentes.map((f) => {
            const punto = datos.puntos.find((p) => p.n === f.n);
            return (
              <article key={f.n} data-f={f.n} className={"fuente" + (f.n === n ? " activa" : "")}>
                <h3>{f.norma}</h3>
                {(f.gaceta || f.pagina) && <p className="lugar">{[f.gaceta, f.pagina ? `pág. ${f.pagina}` : ""].filter(Boolean).join(", ")}</p>}
                <blockquote>{f.cita}</blockquote>
                {punto && preguntar && <button className="boton secundario" onClick={() => preguntar(`Sobre esto: ${recorte(punto.texto, 300)} ¿Puede explicarlo con más detalle?`)}>Explicármelo mejor</button>}
              </article>
            );
          })}
          <p className="pista">Las citas están copiadas tal cual de la norma y el sistema comprobó que existen.</p>
        </div>
      </aside>
    </>
  );
}
