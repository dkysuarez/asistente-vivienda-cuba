"""Divide en artículos la Gaceta Ordinaria 62 de 2025: Ley 175 del Notariado y Resolución 331/2025 (Reglamento),
más registros citables de las disposiciones finales, el plazo (Res. 332, Anexo I fila 11) y la tarifa (Res. 333, fila 14)."""
import pymupdf, re, json
PDF = "/mnt/user-data/uploads/goc-2025-o62_0_3.pdf"
G = "GOC-2025-O62 (07/07/2025)"
HEADER = re.compile(r"^(Gaceta Oficial de la República|\d{3,4}|GOC-2025-O62|07/07/2025)\s*$")
ART = re.compile(r"^Artículo\.?\s+(\d+)\.(?:(\d+)\.?)?\s+(.*)$")   # tolera erratas como "Artículo. 11.1" y "Artículo 11.1 Control"
clean = lambda t: re.sub(r"[ \t]+", " ", re.sub(r"(\w)-\n(\w)", r"\1\2", t))
doc = pymupdf.open(PDF)
pages = [p.get_text("text") for p in doc]

def parse(p0, p1, nid, nombre):
    out, cur, last = [], None, 0
    for pn in range(p0, p1 + 1):
        for line in pages[pn-1].splitlines():
            l = line.rstrip()
            if HEADER.match(l.strip()): continue
            m = ART.match(l.strip())
            if m and last <= int(m.group(1)) <= last + 3:      # descarta citas internas tipo "Artículo 24 de la Ley"
                if cur: out.append(cur)
                last = int(m.group(1))
                cur = dict(norma_id=nid, norma=nombre, articulo=last, pagina=pn, gaceta=G,
                           texto=(m.group(2) + ". " if m.group(2) else "") + m.group(3))
            elif cur: cur["texto"] += "\n" + l
    if cur: out.append(cur)
    for a in out: a["texto"] = clean(a["texto"]).strip()
    return out

def extra(nid, nombre, art, pag, txt):
    return dict(norma_id=nid, norma=nombre, articulo=art, pagina=pag, gaceta=G, texto=re.sub(r"\s+", " ", clean(txt)).strip())

if __name__ == "__main__":
    ley  = parse(2, 59, "ley-175-2025-notariado", "Ley 175 Del Notariado")
    r331 = parse(61, 98, "res-331-2025-reglamento-notariado", "Resolución 331/2025 Reglamento de la Ley del Notariado")
    json.dump(ley + r331, open("articulos_notariado.json", "w"), ensure_ascii=False, indent=1)
    for nm, lst in (("Ley 175", ley), ("Res 331", r331)):
        n = [a["articulo"] for a in lst]
        print(nm, len(lst), "artículos; faltan:", [x for x in range(1, max(n)+1) if x not in set(n)])
