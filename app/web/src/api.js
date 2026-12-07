// Acceso al servidor y almacenamiento local. Todo con try/catch: un navegador sin almacenamiento no debe romper la página.
export const MAX = 800;

export const PROVINCIAS = ["Pinar del Río", "Artemisa", "La Habana", "Mayabeque", "Matanzas", "Villa Clara", "Cienfuegos", "Sancti Spíritus",
  "Ciego de Ávila", "Camagüey", "Las Tunas", "Holguín", "Granma", "Santiago de Cuba", "Guantánamo", "Isla de la Juventud"];
export const RESIDENCIA = [["cuba", "En Cuba"], ["exterior", "En el exterior"]];
export const ROL = [["titular", "Titular"], ["heredero", "Heredero"], ["familiar", "Familiar"]];
export const VIVIENDA = [["propia", "Propia"], ["familiar", "De un familiar"]];

function falla(r, datos) {
  const e = new Error(typeof datos.detail === "string" ? datos.detail : r.status === 422 ? "Esa pregunta no es válida." : `Error ${r.status}`);
  e.status = r.status;
  return e;
}

export async function llamar(ruta, cuerpo) {
  const r = await fetch(ruta, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
  let datos = {};
  try { datos = await r.json(); } catch { /* sin JSON */ }
  if (!r.ok) throw falla(r, datos);
  return datos;
}

export async function transcribir(blob, nombre, codigo) {
  const f = new FormData();
  f.append("audio", blob, nombre);
  f.append("codigo", codigo);
  const r = await fetch("/api/transcribir", { method: "POST", body: f });
  let datos = {};
  try { datos = await r.json(); } catch { /* sin JSON */ }
  if (!r.ok) throw falla(r, datos);
  return datos;
}

export const sesion = (k, v) => {
  try { if (v === undefined) return sessionStorage.getItem(k) || ""; sessionStorage.setItem(k, v); } catch { /* sin almacenamiento */ }
  return "";
};
export const local = (k, v) => {
  try { if (v === undefined) return localStorage.getItem(k) || ""; localStorage.setItem(k, v); } catch { /* sin almacenamiento */ }
  return "";
};

export function cargarChats() {
  try {
    const c = JSON.parse(localStorage.getItem("chats") || "[]");
    // se descartan chats vacíos (la versión anterior los creaba al pulsar «Nueva consulta»)
    return Array.isArray(c) ? c.filter((x) => x && x.id && Array.isArray(x.mensajes) && x.mensajes.length) : [];
  } catch { return []; }
}
export function guardarChats(chats) {
  let lista = chats.slice(0, 25);
  while (lista.length) {
    try { localStorage.setItem("chats", JSON.stringify(lista)); return; } catch { lista = lista.slice(0, -1); }   // cuota llena: se suelta el más antiguo
  }
}

const ANTIGUO = { "residente en Cuba": "cuba", "residente en el exterior": "exterior", "vivienda propia": "propia", "vivienda familiar": "familiar" };
export function cargarPerfil() {
  try {
    const p = JSON.parse(localStorage.getItem("perfil") || "{}");
    const v = (k, ok) => { const x = ANTIGUO[p[k]] || p[k]; return ok.includes(x) ? x : ""; };
    return {
      provincia: v("provincia", PROVINCIAS), residencia: v("residencia", ["cuba", "exterior"]),
      rol: v("rol", ["titular", "heredero", "familiar"]), vivienda: v("vivienda", ["propia", "familiar"]),
    };
  } catch { return { provincia: "", residencia: "", rol: "", vivienda: "" }; }
}
export function resumenPerfil(p) {
  const r = RESIDENCIA.find(([k]) => k === p.residencia)?.[1];
  const o = ROL.find(([k]) => k === p.rol)?.[1];
  return [p.provincia, r, o].filter(Boolean).join(", ");
}
export const titular = (t) => (t.length > 44 ? t.slice(0, 44).trim() + "…" : t);
export const nuevoId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
