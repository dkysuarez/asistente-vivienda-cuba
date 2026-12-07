import { Losa } from "./Losa.jsx";
import * as I from "./icons.jsx";

export function Lateral({ abierto, cerrar, chats, activo, abrir, borrar, nueva, privacidad }) {
  return (
    <>
      {abierto && <div className="velo" onClick={cerrar} />}
      <aside className={"lateral" + (abierto ? " abierto" : "")} aria-label="Menú">
        <div className="marca"><Losa size={28} /><div><strong>Trámites de vivienda</strong><span>Prototipo en revisión</span></div></div>
        <button className="lateral-btn" onClick={nueva}><I.Plus size={18} />Nueva consulta</button>
        <nav aria-label="Consultas anteriores">
          <p className="lateral-titulo">Consultas</p>
          <ul>
            {chats.map((c) => (
              <li key={c.id} className={c.id === activo ? "activo" : ""}>
                <button className="abrir-chat" onClick={() => abrir(c.id)} aria-current={c.id === activo ? "true" : undefined} title={c.titulo}>{c.titulo || "Nueva consulta"}</button>
                <button className="borrar-chat" onClick={() => borrar(c.id)} aria-label={`Borrar la consulta «${c.titulo}»`}><I.Trash size={15} /></button>
              </li>
            ))}
            {chats.length === 0 && <li className="vacio">Aquí aparecerán sus consultas</li>}
          </ul>
        </nav>
        <button className="lateral-btn tenue" onClick={privacidad}><I.Info size={17} />Privacidad y límites</button>
      </aside>
    </>
  );
}
