import { useState } from "react";
import { TEMAS } from "./preguntas.js";
import { Acceso } from "./ui.jsx";
import { Compositor } from "./Compositor.jsx";

export function Bienvenida({ tema, setTema, preguntar, codigo, aceptarCodigo, error, cargando, compositor }) {
  const [todas, setTodas] = useState(false);
  const lista = TEMAS[tema].preguntas;
  const visibles = todas ? lista : lista.slice(0, 4);
  return (
    <section className="columna bienvenida">
      <h1>¿Qué necesita resolver de su vivienda?</h1>
      <p className="sub">Cuéntelo con sus palabras. Le digo qué hacer y en qué norma está escrito.</p>

      {codigo ? <Compositor centrado {...compositor} /> : <Acceso aceptar={aceptarCodigo} error={error} privacidad={compositor.abrirPrivacidad} />}

      <div className="temas" role="group" aria-label="Temas frecuentes">
        {TEMAS.map((t, i) => (
          <button key={t.nombre} aria-pressed={i === tema} className={i === tema ? "activo" : ""} onClick={() => { setTema(i); setTodas(false); }}>{t.corto}</button>
        ))}
      </div>
      <ul className="preguntas">
        {visibles.map((p) => <li key={p}><button onClick={() => preguntar(p)} disabled={!codigo || cargando}>{p}</button></li>)}
      </ul>
      {lista.length > 4 && <button className="boton plano mas" onClick={() => setTodas(!todas)}>{todas ? "Ver menos" : `Ver ${lista.length - 4} más`}</button>}
    </section>
  );
}
