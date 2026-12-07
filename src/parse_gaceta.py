import pymupdf, re, json, sys

PDF = "/mnt/user-data/uploads/goc-2026-o86.pdf"
NORMS = [  # (id, titulo, primera_pag, ultima_pag)  -- limites detectados por encabezado
    ("ley-187-2026", "Ley 187 de la Vivienda", 2, 45),
    ("decreto-176-2026", "Decreto 176 Reglamento General de la Ley de la Vivienda", 46, 115),
    ("decreto-177-2026", "Decreto 177 Reglamento de Propiedad Horizontal", 116, 135),
    ("decreto-178-2026", "Decreto 178 Reglamento de las Cooperativas de Viviendas", 136, 153),
]
HEADER = re.compile(r"^(Gaceta Oficial de la República|\d{4}|GOC-2026-O86|14/10/2026)\s*$")

def clean_page(t):
    lines = [l.rstrip() for l in t.splitlines()]
    return [l for l in lines if not HEADER.match(l.strip())]

def dehyphenate(text):
    # une "pala-\nbra" -> "palabra" (guion de fin de linea). Casos dudosos quedan marcados en el log.
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)

ART = re.compile(r"^Artículo\.?\s+(\d+)\.(?:(\d+)\.)?\s+(.*)$")  # exige punto tras el numero: descarta citas como "Artículo 24 de la Ley"

def parse():
    doc = pymupdf.open(PDF)
    out, issues = [], []
    for nid, titulo, p0, p1 in NORMS:
        buf, cur, last = [], None, 0
        for pn in range(p0, p1 + 1):
            for line in clean_page(doc[pn-1].get_text("text")):
                m = ART.match(line.strip())
                if m and last <= int(m.group(1)) <= last + 3:   # evita falsas citas internas
                    if cur: out.append(cur)
                    last = int(m.group(1))
                    rest = (m.group(2) + ". " if m.group(2) else "") + m.group(3)
                    cur = dict(norma_id=nid, norma=titulo, articulo=last, pagina=pn, gaceta="GOC-2026-O86 (14/10/2026)", texto=rest)
                elif cur:
                    cur["texto"] += "\n" + line
        if cur: out.append(cur)
    for a in out:
        a["texto"] = re.sub(r"[ \t]+", " ", dehyphenate(a["texto"])).strip()
    return out

if __name__ == "__main__":
    arts = parse()
    json.dump(arts, open("articulos.json", "w"), ensure_ascii=False, indent=1)
    from collections import defaultdict
    by = defaultdict(list)
    for a in arts: by[a["norma_id"]].append(a["articulo"])
    for k, v in by.items():
        gaps = [n for n in range(1, max(v)+1) if n not in set(v)]
        dups = sorted({n for n in v if v.count(n) > 1})
        print(f"{k}: {len(v)} articulos, ultimo={max(v)}, faltan={gaps[:15]}, duplicados={dups[:10]}")
