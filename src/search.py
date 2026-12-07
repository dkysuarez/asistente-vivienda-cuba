"""Búsqueda sobre las normas cargadas: BM25 en Python puro + expansión con el catálogo de sinónimos.

Uso (desde la raíz del proyecto):
    python src/search.py "¿qué necesito para el desglose de mi casa?"
    python src/search.py "cuánto cobra el notario" --k 5
    python src/search.py --eval      # mide si aparecen los artículos esperados de eval/preguntas_prueba.json
"""
import argparse, csv, json, math, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data" / "processed" / "articulos_todos.json"
CATALOGO = ROOT / "data" / "catalogos" / "catalogo_sinonimos.csv"
PREGUNTAS = ROOT / "eval" / "preguntas_prueba.json"

STOP = set("""a al algo ante asi aun cada como con contra cual cuales cuando de del desde donde el ella ellas ello ellos en entre era es esa
ese eso esta este esto estoy fue ha han hay la las le les lo los mas me mi mis mucho muy ni no nos o otra otro para pero por porque que
quien se ser si sin sobre su sus tambien tengo tiene todo tu un una uno unos unas va y ya yo puedo puede pueden hacer hago quiero
necesito necesita""".split())


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def stem(t):
    """Stemmer ligero: quita plurales y algunas terminaciones; suficiente para este corpus."""
    for suf in ("mente", "ciones", "cion", "es", "s"):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            return t[: -len(suf)]
    return t


def canon(t):
    """Une formas de una misma palabra que el stemmer ligero no junta (dividir/división, notaría/notarial)."""
    if t.startswith("divid") or t in ("division", "divisiones"):
        return "dividir"
    if t.startswith("notar"):
        return "notario"
    return t


def tokens(s):
    return [canon(stem(t)) for t in re.findall(r"[a-z0-9]+", norm(s)) if t not in STOP and len(t) > 1]


# ---------------- catálogo de sinónimos ----------------
LABELS = {"Ley 187": "ley-187-2026", "Decreto 176": "decreto-176-2026", "Decreto 177": "decreto-177-2026", "Decreto 178": "decreto-178-2026",
          "Ley 175": "ley-175-2025-notariado",
          "Res. 331/2025": "res-331-2025-reglamento-notariado", "Res. 332/2025": "res-332-2025-plazos-notariales",
          "Res. 333/2025": "res-333-2025-tarifas-notariales",
          "Ley 113": "ley-113-2026", "Ley 145": "ley-145-2021-ordenamiento", "Decreto 68": "decreto-68-2022-reglamento-ley145",
          "Res. 174/2022": "res-174-2022-regulaciones-urbanisticas", "Res. 493/2021": "res-493-2021-registro-central",
          "Res. 15/2026": "res-15-2026-catastro", "Res. 16/2026": "res-16-2026-valoracion-catastral", "Res. 18/2026": "res-18-2026-inotu",
           "Res. 59/2017": "res-59-2017-mfp", "DL 51/2021": "decreto-ley-51-2021", "DL 130/2026": "decreto-ley-130-2026",
           "Código Civil": "codigo-civil-1987", "Decreto 308": "decreto-308", "Código de Procesos": "codigo-procesos-2021",
           "Código Penal": "codigo-penal-2022", "Código de las Familias": "codigo-familias-2022"}
LABEL_INV = {v: k for k, v in LABELS.items()}
_LAB = sorted(LABELS, key=len, reverse=True)
BONUS = {"sinonimo": 6.0, "relacionado": 4.0, "trampa_vigencia": 6.0, "falso_amigo": 2.5}
GENERIC = {"ley", "casa", "vivienda", "tramite", "norma", "mi", "dos"}   # no cuentan para decidir si una fila del catálogo coincide


def alt_match(alt, q, estricta=False):
    """Una alternativa del catálogo coincide si la consulta contiene suficientes de sus palabras (sin contar las genéricas).
    Si la alternativa empieza por '=' en el catálogo es estricta: cuenta TODAS sus palabras, también las genéricas
    (así 'la ley vieja' no se activa con 'La Habana Vieja')."""
    a = alt if estricta else alt - GENERIC
    if not a:
        return False
    n, hit = len(a), len(a & q)
    need = 1 if n == 1 else (2 if n == 2 else max(2, math.ceil(0.5 * n)))
    return hit >= need


def parse_refs(cell):
    out = []
    for part in cell.split(";"):
        part = part.strip()
        for lab in _LAB:
            if part.startswith(lab + " "):
                art = re.sub(r"^art\.\s*", "", part[len(lab):].strip())
                out.append((LABELS[lab], int(art) if art.isdigit() else art))
                break
    return out


def load_catalogo():
    rows = []
    if not CATALOGO.exists():
        return rows
    for r in csv.DictReader(open(CATALOGO, encoding="utf-8-sig")):
        alts = []
        for alt in re.split(r"\s/\s", r["termino_ciudadano"]):
            estricta = alt.strip().startswith("=")
            alt = re.sub(r"\(.*?\)", " ", alt.strip().lstrip("="))          # quita aclaraciones entre paréntesis
            alts.append((set(tokens(alt)), estricta))
        contexto = set(tokens(" ".join(re.findall(r"\((.*?)\)", r["termino_ciudadano"]))))   # p. ej. cuartos, cuartería, ciudadela
        rows.append(dict(alts=[a for a in alts if a[0]], norma_terms=tokens(re.sub(r"\(.*?\)", " ", r["termino_norma"])),
                         tipo=r["tipo"], refs=parse_refs(r["articulos"]), termino=r["termino_ciudadano"], contexto=contexto))
    return rows


# ---------------- BM25 ----------------
class Index:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.tf = [Counter(tokens(d["texto"])) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / len(docs)
        df = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.pos = {(d["norma_id"], d["articulo"]): i for i, d in enumerate(docs)}

    def score(self, weights):
        s = [0.0] * len(self.docs)
        for t, w in weights.items():
            idf = self.idf.get(t)
            if not idf:
                continue
            for i, c in enumerate(self.tf):
                f = c.get(t)
                if f:
                    s[i] += w * idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return s


_cache = {}


def _load():
    if not _cache:
        _cache["idx"] = Index(json.load(open(CORPUS, encoding="utf-8")))
        _cache["cat"] = load_catalogo()
    return _cache["idx"], _cache["cat"]


def search(query, k=8):
    """Devuelve (resultados, sinónimos_detectados). Cada resultado trae norma, artículo, página, texto y puntaje."""
    idx, cat = _load()
    q = tokens(query)
    weights = Counter(q)
    matched, boosts = [], defaultdict(float)
    qset = set(q)
    for row in cat:
        hit = [(alt, est) for alt, est in row["alts"] if alt_match(alt, qset, est)]
        if hit:
            matched.append(row)
            bonus = BONUS.get(row["tipo"], 3.0)
            if any(len(alt if est else alt - GENERIC) >= 2 and (alt if est else alt - GENERIC) <= qset for alt, est in hit):
                bonus *= 1.8                            # la frase del catálogo aparece completa en la consulta: coincidencia más fiable
            if row["tipo"] == "falso_amigo" and not (row["contexto"] & qset):
                # 'desglose' sin mención de cuartos/cuartería: casi seguro se refiere a dividir la vivienda, no a cuartos
                bonus = 1.0
                for alt, _ in hit:
                    for t in alt - row["contexto"]:
                        weights[t] *= 0.25
            if bonus > 1.0 or row["tipo"] != "falso_amigo":
                for t in row["norma_terms"]:
                    weights[t] += 0.7                   # expansión: se añade el término de la norma (no en el falso amigo sin contexto)
            for ref in row["refs"]:
                if ref in idx.pos and not idx.docs[idx.pos[ref]].get("derogado_por"):
                    boosts[ref] = max(boosts[ref], bonus)
    scores = idx.score(weights)
    for ref, b in boosts.items():
        scores[idx.pos[ref]] += b
    top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    res = []
    for i in top:
        if scores[i] <= 0:
            break
        d = idx.docs[i]
        if d.get("derogado_por"):
            continue
        ref = (d["norma_id"], d["articulo"])
        res.append(dict(norma_id=d["norma_id"], norma=d["norma"], articulo=d["articulo"], pagina=d["pagina"],
                        gaceta=d["gaceta"], score=round(scores[i], 2), via_sinonimo=ref in boosts, texto=d["texto"],
                        derogado_por=d.get("derogado_por")))
    return res, [m["termino"] for m in matched]


# ---------------- evaluación de la búsqueda ----------------
def evaluar(ks=(5, 10)):
    preguntas = json.load(open(PREGUNTAS, encoding="utf-8"))
    kmax = max(ks)
    tot = {k: [0, 0] for k in ks}          # [artículos esperados hallados, esperados totales]
    completas = {k: 0 for k in ks}
    n = 0
    print(f"{'id':5} {'tipo':18} " + " ".join(f"@{k:<3}" for k in ks) + f"  faltan en top-{kmax}")
    for q in preguntas:
        esp = [(e["norma"], e["articulo"]) for e in q["articulos_esperados"]]
        if not esp:
            continue
        n += 1
        res, _ = search(q["pregunta"], kmax)
        pos = {(r["norma_id"], r["articulo"]): i for i, r in enumerate(res)}
        celdas = []
        for k in ks:
            h = sum(1 for e in esp if pos.get(e, 99) < k)
            tot[k][0] += h
            tot[k][1] += len(esp)
            completas[k] += (h == len(esp))
            celdas.append(f"{h}/{len(esp)}")
        faltan = [f"{LABEL_INV.get(e[0], e[0])} {e[1]}" for e in esp if e not in pos]
        print(f"{q['id']:5} {q['comportamiento_esperado']:18} " + " ".join(f"{c:<4}" for c in celdas) + "  " + ", ".join(faltan))
    print(f"\nPreguntas con artículos esperados: {n}")
    for k in ks:
        print(f"top-{k}: artículos esperados hallados {tot[k][0]}/{tot[k][1]} ({100*tot[k][0]/tot[k][1]:.0f}%), "
              f"preguntas con TODOS sus artículos: {completas[k]}/{n}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("consulta", nargs="?")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--eval", action="store_true")
    a = ap.parse_args()
    if a.eval:
        evaluar()
    elif a.consulta:
        res, matched = search(a.consulta, a.k)
        print("Sinónimos detectados:", matched or "ninguno")
        for r in res:
            etiqueta = LABEL_INV.get(r["norma_id"], r["norma_id"])
            print(f"\n[{r['score']}] {etiqueta} art. {r['articulo']} (pág. {r['pagina']})" + ("  <- por sinónimo" if r["via_sinonimo"] else ""))
            print("   " + re.sub(r"\s+", " ", r["texto"])[:220] + "...")
    else:
        ap.print_help()
