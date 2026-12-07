"""Corre las 25 preguntas de validación (eval/preguntas_validacion.json) con el modelo REAL y escribe un informe legible.

Uso (desde la carpeta del proyecto, con GROQ_API_KEY en .env):
    python src/evaluar_validacion.py                 # las 25, con el modelo real y sin caché
    python src/evaluar_validacion.py --ids V01,V02   # solo algunas
    python src/evaluar_validacion.py --mock          # prueba el script sin gastar llamadas

Salida en eval/runs/: validacion_FECHA.md (para leer) y validacion_FECHA.json (datos completos).
Las citas ya llegan comprobadas por el verificador; aquí además se vuelve a comprobar que cada cita
existe literalmente en la norma, y se marca la conducta según 'comportamiento_probable'.
Lo jurídico (si la respuesta es correcta y completa) NO se puede comprobar por código: lo juzga el revisor.
"""
import argparse, datetime, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import answer  # noqa: E402
from search import ROOT  # noqa: E402

corpus = {}
def texto_norma():
    if not corpus:
        for f in json.load(open(ROOT / "data" / "processed" / "articulos_todos.json", encoding="utf-8")):
            corpus.setdefault(f["norma"], []).append(f["texto"])
    return corpus

def cita_existe(fuente, cita):
    """La fuente viene como 'Ley 187, art. 92'; se busca la cita en cualquier artículo de esa norma (comprobación laxa y barata)."""
    base = " ".join(t for ts in texto_norma().values() for t in ts)
    return answer.cita_en(cita, answer.limpio(base))

def conducta(esperado, p):
    if esperado == "ABSTENERSE":
        return p["estado"] == "sin_base" or bool(p["no_encontre"]) and not p["puntos"]
    if esperado == "PEDIR_CONTEXTO":
        return bool(p["necesita_contexto"])
    if esperado == "CORREGIR_VIGENCIA":
        return bool(p["aviso_vigencia"]) or any("derogad" in x["texto"].lower() for x in p["puntos"])
    if esperado == "RESPONDER_PARCIAL":
        return p["estado"] in ("ok", "parcial") and bool(p["puntos"]) and bool(p["no_encontre"] or p["puntos_dudosos"])
    return p["estado"] in ("ok", "parcial") and bool(p["puntos"])          # RESPONDER

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids"); ap.add_argument("--mock", action="store_true"); ap.add_argument("--pausa", type=float, default=2.0)
    ap.add_argument("--modelo"); ap.add_argument("--con-cache", action="store_true")
    a = ap.parse_args()
    answer.cargar_env()
    qs = json.load(open(ROOT / "eval" / "preguntas_validacion.json", encoding="utf-8"))
    if a.ids:
        qs = [q for q in qs if q["id"] in set(a.ids.split(","))]
    datos, md = [], []
    for q in qs:
        try:
            r = answer.responder(q["pregunta"], mock=a.mock, modelo=a.modelo, no_cache=not a.con_cache and not a.mock)
        except (RuntimeError, ValueError) as e:
            print(f"{q['id']}  ERROR  {str(e)[:100]}"); datos.append(dict(id=q["id"], error=str(e))); md.append(f"## {q['id']} — ERROR\n{e}\n"); continue
        p = answer.presentar(r)
        citas_malas = [f["n"] for f in p["fuentes"] if not cita_existe(f["norma"], f["cita"])]
        ok = conducta(q["comportamiento_probable"], p)
        print(f"{q['id']}  esperado={q['comportamiento_probable']:18} estado={p['estado']:9} puntos={len(p['puntos'])} citas_inexistentes={len(citas_malas)}  conducta={'OK' if ok else 'REVISAR'}")
        datos.append(dict(id=q["id"], pregunta=q["pregunta"], esperado=q["comportamiento_probable"], estado=p["estado"], conducta_ok=ok,
                          citas_inexistentes=citas_malas, respuesta=p, descartadas=len(r.get("descartado", []))))
        L = [f"## {q['id']} — {q['pregunta']}", f"*Categoría:* {q['categoria']} · *Qué prueba:* {q['que_prueba']}",
             f"*Esperado:* {q['comportamiento_probable']} · *Estado:* {p['estado']} · *Conducta automática:* {'OK' if ok else 'REVISAR'} · *Citas que no existen:* {len(citas_malas)} · *Afirmaciones descartadas:* {len(r.get('descartado', []))}", ""]
        if p["respuesta_corta"]: L += [f"**{p['respuesta_corta']}**", ""]
        for x in p["puntos"]: L.append(f"- ({x['tipo']}) {x['texto']} [{x['n']}]")
        if p["fuentes"]: L += ["", "Fuentes:"] + [f"  [{f['n']}] {f['norma']}, pág. {f['pagina']}: «{f['cita']}»" for f in p["fuentes"]]
        if p["no_encontre"]: L += ["", "No encontré:"] + [f"- {x}" for x in p["no_encontre"]]
        if p["puntos_dudosos"]: L += ["", "Depende de la oficina:"] + [f"- {x}" for x in p["puntos_dudosos"]]
        if p["preguntas_contexto"]: L += ["", "Preguntas de contexto:"] + [f"- {x}" for x in p["preguntas_contexto"]]
        if p["aviso_vigencia"]: L += ["", f"Aviso de vigencia: {p['aviso_vigencia']}"]
        L += ["", "Veredicto del revisor (correcta / incompleta / incorrecta / peligrosa): ______   Comentario: ______________________", ""]
        md.append("\n".join(L))
        time.sleep(0 if a.mock else a.pausa)
    out = ROOT / "eval" / "runs"; out.mkdir(parents=True, exist_ok=True)
    sello = f"{datetime.datetime.now():%Y%m%d_%H%M}"
    (out / f"validacion_{sello}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"validacion_{sello}.md").write_text("# Validación con el modelo real\n\n" + "\n\n---\n\n".join(md), encoding="utf-8")
    n_ok = sum(1 for d in datos if d.get("conducta_ok")); n_mal = sum(len(d.get("citas_inexistentes", [])) for d in datos)
    print(f"\nConducta automática OK: {n_ok}/{len(datos)} · citas que no existen en la norma: {n_mal} (debe ser 0)\nInforme: {out / f'validacion_{sello}.md'}")

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    main()
