"""Parser de la Resolucion 332/2025 (plazos del servicio notarial) y de la
Resolucion 333/2025 (tarifas notariales), ambas en la Gaceta 62 Ordinaria de
2025. Reemplaza los pocos registros que habia de estas dos normas por el
articulado y los anexos completos.

Salida: data/processed/articulos_tarifas.json

Nombres de articulo:
    Resuelvo-Primero ... Resuelvo-Noveno
    DF               (disposiciones finales)
    Anexo-I-fila-11  (plazos por documento, Anexo I de la Res. 332)
    Anexo-II         (indicadores de eficiencia)
    Anexo-Unico-fila-14  (tarifa por acto, Anexo Unico de la Res. 333)
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
def _localiza(nombres):
    for c in ("fuentes", "data/raw", "data/fuentes", "."):
        for n in nombres:
            if (ROOT / c / n).exists():
                return ROOT / c / n
    raise SystemExit(f"falta {nombres[0]}: colócalo en fuentes/ (es la Gaceta Ordinaria 62 de 2025, goc-2025-o62*.pdf)")


BASE = _localiza(["gaceta62_2025_notariado.pdf", "d7106a8c-gaceta62_2025.pdf", "gaceta62_2025.pdf", "goc-2025-o62_0_3.pdf", "goc-2025-o62.pdf"])
OUT = ROOT / "data" / "processed" / "articulos_tarifas.json"

OFFSET = 838          # pagina_impresa = pagina + 838 (Gaceta 62 de 2025)
GACETA = "GOC-2025-O62 (Gaceta 62, 07/07/2025)"

N332 = "res-332-2025-plazos-notariales"
T332 = "Resolución 332/2025 Plazos para la prestación del servicio notarial"
N333 = "res-333-2025-tarifas-notariales"
T333 = "Resolución 333/2025 Tarifas por los servicios notariales"

HEADER = re.compile(
    r"^(Gaceta Oficial de la Rep[úu]blica|\d{1,4}|GOC-\d{4}-[A-Z]+\d*|\d{2}/\d{2}/\d{4}"
    r"|DE LA REP[ÚU]BLICA DE CUBA|MINISTERIO DE JUSTICIA|ISSN [\d-]+"
    r"|EDICI[ÓO]N (ORDINARIA|EXTRAORDINARIA)|A[ÑN]O [CXVI]+|N[úu]mero \d+)"
)
ORD = re.compile(r"^(ÚNICA|PRIMERA|SEGUNDA|TERCERA|CUARTA|QUINTA|SEXTA|SÉPTIMA|OCTAVA|"
                 r"NOVENA|DÉCIMA|PRIMERO|SEGUNDO|TERCERO|CUARTO|QUINTO|SEXTO|SÉPTIMO|"
                 r"OCTAVO|NOVENO|DÉCIMO|Ú?ND[ÉE]CIMO|D[ÚU]OD[ÉE]CIMO|"
                 r"DECIMOTERCERO|DECIMOCUARTO|DECIMOQUINTO|DECIMOSEXTO)\s*:")
DISPO = re.compile(r"^DISPOSICI[ÓO]N(?:ES)?\s+FINAL(?:ES)?$", re.I)


def page_lines(page):
    out = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            txt = "".join(s["text"] for s in line["spans"]).rstrip()
            if line["bbox"][3] >= page.rect.height * 0.92:
                continue
            out.append((round(line["bbox"][1], 1), round(line["bbox"][0], 1), txt))
    out.sort(key=lambda t: (t[0], t[1]))
    return [t[2] for t in out]


def clean(page):
    return [ln.strip() for ln in page_lines(page)
            if ln.strip() and not HEADER.match(ln.strip())]


def tidy(s):
    s = s.replace("\xad", "")
    s = re.sub(r"(\w)-\n(\w)", r"\1\2", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{2,}", "\n", s)
    return s.strip()


# --------------------------------------------------------------- cuerpo

def body(doc, p0, p1, nid, nombre):
    """Articulado PRIMERO..NOVENO y disposiciones finales."""
    lineas = []
    for pn in range(p0, p1 + 1):
        lineas += [(pn, ln) for ln in clean(doc[pn - 1])]

    ini = next((i for i, (_, ln) in enumerate(lineas) if ln.startswith("RESUELVO")), None)
    if ini is None:
        return []
    lineas = lineas[ini + 1:]

    out, cur, clave, en_dispo = [], None, None, False
    for pn, ln in lineas:
        s = ln.strip()
        if re.match(r"^(POR TANTO|NOTIF[ÍI]QUESE|PUBL[ÍI]QUESE|ARCH[ÍI]VESE|DADA en|"
                    r"Oscar|Ministro)", s):
            if s.startswith(("NOTIF", "PUBL", "ARCH", "DADA en", "Oscar")):
                break
            continue
        if DISPO.match(s):
            if cur:
                out.append(cur)
            cur = dict(norma_id=nid, norma=nombre, articulo="DF", pagina=pn,
                       pagina_impresa=pn + OFFSET, gaceta=GACETA,
                       texto="DISPOSICIONES FINALES")
            clave, en_dispo = "DF", True
            continue
        m = ORD.match(s)
        if m and not en_dispo:
            if cur:
                out.append(cur)
            clave = "Resuelvo-" + m.group(1).capitalize()
            cur = dict(norma_id=nid, norma=nombre, articulo=clave, pagina=pn,
                       pagina_impresa=pn + OFFSET, gaceta=GACETA,
                       texto=s[m.end():].strip())
            continue
        if cur:
            cur["texto"] += "\n" + ln
    if cur:
        out.append(cur)
    for a in out:
        a["texto"] = tidy(a["texto"])
    return out


# --------------------------------------------------------------- anexos

NUM = re.compile(r"^(\d+(?:\.\d+)?)\.?\s*(.*)$")
PRECIO = re.compile(r"^[\d\s.,]+$")


def norm_precio(c):
    c = (c or "").strip().replace(" ", "")
    return c


def _lineas_celda(page, bbox):
    """Líneas de una celda con su posición vertical: [(y_centro, texto)]."""
    palabras = page.get_text("words", clip=pymupdf.Rect(bbox))
    filas = {}
    for x0, y0, x1, y1, w, *_ in palabras:
        filas.setdefault(round((y0 + y1) / 2 / 3), []).append((x0, w, (y0 + y1) / 2))
    out = []
    for k in sorted(filas):
        ws = sorted(filas[k])
        out.append((sum(w[2] for w in ws) / len(ws), " ".join(w[1] for w in ws)))
    return out


def _emparejar(desc_lineas, val_lineas):
    """Cada importe se une a la línea de descripción más cercana en vertical; las líneas sin importe continúan la anterior.
    Así 'a) Para personas naturales' recibe 175.00 y 'b) Para personas jurídicas' recibe 2 500.00, en vez de pegar todas las cifras."""
    asignado = {}
    for yv, v in val_lineas:
        i = min(range(len(desc_lineas)), key=lambda k: abs(desc_lineas[k][0] - yv))
        asignado.setdefault(i, []).append(v)
    items, actual = [], None
    for i, (_, t) in enumerate(desc_lineas):
        if i in asignado:
            actual = [t, asignado[i]]
            items.append(actual)
        elif actual is not None:
            actual[0] += " " + t
        else:
            actual = [t, []]
            items.append(actual)
    return [f"{t} — {' / '.join(v)}" if v else t for t, v in items]


def anexo_tabla(doc, paginas, nid, nombre, prefijo):
    """Convierte una tabla de dos columnas (concepto, valor) en registros.
    Cada fila numerada abre un registro; las filas a), b), c) se le suman."""
    out, cur, seccion = [], None, None
    for pn in paginas:
        page = doc[pn - 1]
        tabs = page.find_tables()
        if not tabs.tables:
            continue
        tabla = tabs.tables[0]
        for fi, row in enumerate(tabla.extract()):
            celdas = [(c or "").replace("\n", " ").strip() for c in row]
            if not any(celdas):
                continue
            desc = celdas[0]
            val = celdas[1] if len(celdas) > 1 else ""
            multi = "\n" in (row[1] or "") if len(row) > 1 else False
            if multi:
                bb = tabla.rows[fi].cells
                lineas_d, lineas_v = _lineas_celda(page, bb[0]), _lineas_celda(page, bb[1])
                piezas = _emparejar(lineas_d, lineas_v)
                desc = "; ".join(piezas)
                val = ""                                            # los importes ya van junto a su línea
            if desc.lower().startswith(("actos notariales", "documentos protocolizables")):
                continue
            m = NUM.match(desc)
            es_sub = re.match(r"^[a-z]\)", desc) is not None
            if m and not es_sub:
                n = m.group(1)
                # fila de cabecera de seccion: numero seguido de titulo corto y sin valor
                if cur:
                    out.append(cur)
                cuerpo = m.group(2).strip()
                # el precio a veces queda dentro de la celda de la descripcion
                pegado = re.search(r"\s(\d[\d\s]*[.,]\d{2})$", cuerpo)
                if not val and pegado:
                    cuerpo = cuerpo[:pegado.start()].strip()
                    val = pegado.group(1)
                cur = dict(norma_id=nid, norma=nombre,
                           articulo=f"{prefijo}{n}", pagina=pn,
                           pagina_impresa=pn + OFFSET, gaceta=GACETA,
                           texto=f"{n}. {cuerpo}".strip())
                if val:
                    cur["texto"] += f" — {norm_precio(val)}"
                continue
            if not es_sub and val == "" and len(desc) < 40 and not m:
                seccion = desc          # ESCRITURAS, ACTAS, ...
                if cur:
                    out.append(cur)
                cur = None
                continue
            if cur is None:
                continue
            if desc and not NUM.match(desc):
                # puede traer el precio pegado al final de la descripcion
                cur["texto"] += f"; {desc}"
                if val:
                    cur["texto"] += f" — {norm_precio(val)}"
    if cur:
        out.append(cur)
    for a in out:
        a["texto"] = tidy(re.sub(r"\s*;\s*", "; ", a["texto"])).replace("— —", "—")
    return out


def anexo_plazos(doc, paginas, nid, nombre):
    """Anexo I de la Res. 332: numero, documento, plazo (3 columnas)."""
    out, seccion = [], "Documentos protocolizables"
    for pn in paginas:
        page = doc[pn - 1]
        tabs = page.find_tables()
        if not tabs.tables:
            continue
        for row in tabs.tables[0].extract():
            celdas = [(c or "").replace("\n", " ").strip() for c in row]
            if not any(celdas):
                continue
            if len(celdas) >= 3:
                num, desc, plazo = celdas[0], celdas[1], celdas[2]
            elif len(celdas) == 2:
                num, desc, plazo = "", celdas[0], celdas[1]
            else:
                continue
            if not num and not plazo:
                if desc:
                    seccion = desc
                continue
            if not num:
                continue
            if desc.lower().startswith("documentos no protocolizables"):
                seccion = "Documentos no protocolizables"
            pref = "Anexo-I-noprotocolizable-fila-" if "no protocolizables" in seccion \
                else "Anexo-I-fila-"
            out.append(dict(norma_id=nid, norma=nombre,
                            articulo=f"{pref}{num}", pagina=pn,
                            pagina_impresa=pn + OFFSET, gaceta=GACETA,
                            texto=tidy(f"{seccion}, fila {num}: {desc} — {plazo}")))
    return out


def anexo_texto(doc, pn, nid, nombre, articulo, desde=None):
    lineas = clean(doc[pn - 1])
    txt = "\n".join(lineas)
    if desde and desde in txt:
        txt = txt.split(desde, 1)[1]
    return [dict(norma_id=nid, norma=nombre, articulo=articulo, pagina=pn,
                 pagina_impresa=pn + OFFSET, gaceta=GACETA, texto=tidy(txt))]


def main():
    doc = pymupdf.open(BASE)
    piezas = []

    piezas += body(doc, 99, 100, N332, T332)
    piezas += anexo_plazos(doc, [101, 102], N332, T332)
    piezas += anexo_texto(doc, 103, N332, T332, "Anexo-II", desde="ANEXO II")
    a3 = anexo_texto(doc, 104, N332, T332, "Anexo-III", desde="ANEXO III")
    for r in a3:                                                    # la misma página trae el comienzo de la Resolución 333: se corta ahí
        r["texto"] = r["texto"].split("RESOLUCIÓN 333", 1)[0].strip()
    piezas += a3

    piezas += body(doc, 104, 107, N333, T333)
    piezas += anexo_tabla(doc, [107, 108, 109, 110, 111], N333, T333, "Anexo-Unico-fila-")

    limpio, vistos = [], set()
    for a in piezas:
        if not a["texto"] or len(a["texto"]) < 15:
            continue
        k = (a["norma_id"], a["articulo"])
        if k in vistos:
            continue
        vistos.add(k)
        limpio.append(a)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(limpio, open(OUT, "w"), ensure_ascii=False, indent=1)

    for nid in (N332, N333):
        regs = [r for r in limpio if r["norma_id"] == nid]
        print(f"{nid}: {len(regs)} registros")
        for r in regs[:4]:
            print("   ", r["articulo"], "|", r["texto"][:90].replace("\n", " "))
    print("total", len(limpio), "->", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
