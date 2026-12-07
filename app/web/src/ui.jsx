import { useRef, useState } from "react";
import { Losa } from "./Losa.jsx";
import * as I from "./icons.jsx";

export function useToast() {
  const [t, setT] = useState(null);
  const reloj = useRef(null);
  function avisar(texto, accion) {
    clearTimeout(reloj.current);
    setT({ texto, accion });
    reloj.current = setTimeout(() => setT(null), accion ? 6000 : 2400);
  }
  return { toast: t, avisar, cerrar: () => setT(null) };
}

export function Toast({ toast, cerrar }) {
  if (!toast) return null;
  return (
    <div className="toast" role="status">
      <span>{toast.texto}</span>
      {toast.accion && <button onClick={() => { toast.accion.hacer(); cerrar(); }}>{toast.accion.texto}</button>}
    </div>
  );
}

export function Aviso({ children, suave }) {
  return <p className={"aviso-servidor" + (suave ? " suave" : "")} role="status">{children}</p>;
}

export function Acceso({ aceptar, error, privacidad }) {
  const [v, setV] = useState("");
  return (
    <form className="acceso" onSubmit={(e) => { e.preventDefault(); if (v.trim()) aceptar(v.trim()); }}>
      <label htmlFor="codigo">Código de acceso</label>
      <div className="acceso-fila">
        <input id="codigo" type="password" autoComplete="off" maxLength={200} value={v} onChange={(e) => setV(e.target.value)} placeholder="El que le dieron para probar" />
        <button type="submit" className="boton primario" disabled={!v.trim()}>Entrar</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {privacidad && <p className="pie">Prototipo en revisión. <button type="button" onClick={privacidad}>Qué se guarda</button></p>}
    </form>
  );
}

// La losa da un cuarto de vuelta mientras se busca.
export function Pensando() {
  return <div className="pensando" role="status"><Losa size={24} /><span>Buscando en las normas…</span></div>;
}

export { I };
