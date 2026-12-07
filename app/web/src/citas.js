import { TEMAS } from "./preguntas.js";

export const recorte = (t, n) => (t && t.length > n ? t.slice(0, n).trim() + "…" : t || "");
export const donde = (f) => `${f.norma}${f.pagina ? `, pág. ${f.pagina}` : ""}${f.gaceta ? ` (${f.gaceta})` : ""}`;

// «Ley 187/2026 de la Vivienda, art. 45» -> «Ley 187, art. 45»
export function etiqueta(norma) {
  const m = norma.match(/,\s*((?:art\.|DT|DF|DE|Anexo|Resuelvo).*)$/i);
  const base = (m ? norma.slice(0, m.index) : norma).split("(")[0].trim();
  const corta = base.match(/^.*?\d+/)?.[0] || base;
  return recorte(corta, 24) + (m ? `, ${recorte(m[1], 16)}` : "");
}

const limpiar = (t) => t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const VACIAS = new Set(["casa", "vivi", "cuba", "como", "pued", "teng", "tien", "quie", "para", "cuan", "dond", "cual", "debo", "debe", "hace", "hago", "esta", "este", "esto", "sobr", "desd", "pasa", "nece", "expl", "mas", "deta", "entr", "porq", "pers", "tram"]);
const raices = (t) => new Set((limpiar(t).match(/[a-z]{4,}/g) || []).map((p) => p.slice(0, 4)).filter((r) => !VACIAS.has(r)));

// Si la pregunta es una de las frecuentes, se ofrecen otras de su tema; si la escribió la persona, las que comparten palabras con ella.
export function relacionadas(pregunta) {
  const tema = TEMAS.find((t) => t.preguntas.includes(pregunta));
  if (tema) return tema.preguntas.filter((q) => q !== pregunta).slice(0, 3);
  const mias = raices(pregunta || "");
  return TEMAS.flatMap((t) => t.preguntas)
    .map((q) => ({ q, puntos: [...raices(q)].filter((r) => mias.has(r)).length }))
    .filter((x) => x.puntos > 0)
    .sort((a, b) => b.puntos - a.puntos)
    .slice(0, 3).map((x) => x.q);
}
