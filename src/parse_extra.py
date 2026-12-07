"""Parser de las normas de apoyo que faltaban en el corpus.

Genera data/processed/articulos_extra.json con el mismo esquema que
articulos_todos.json (norma_id, norma, articulo, pagina, gaceta, texto)
mas el campo pagina_impresa (la pagina de la Gaceta, no la del PDF).

Normas cubiertas:
  - Decreto-Ley 51/2021 (Registros Publicos de Bienes Inmuebles)
  - Resolucion 493/2021 MINJUS (Normas y Procedimientos del Registro Central)
  - Ley 145/2021 (Ordenamiento Territorial y Urbano)
  - Decreto 68/2022 (Reglamento de la Ley 145)
  - Resolucion 15/2026 (certificacion catastral)
  - Resolucion 16/2026 (valoracion catastral)  -> por secciones
  - Resolucion 18/2026 INOTU (usufructo, division)
  - Decreto-Ley 130/2026 (modificativo del Codigo Civil) -> articulos citados
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
BASE = Path("/home/user/workspace/normativa")
OUT = ROOT / "data" / "processed" / "articulos_extra.json"

# ---------------------------------------------------------------- limpieza

HEADER = re.compile(
    r"^(Gaceta Oficial de la Rep[úu]blica|GACETA\s+OFICIAL|\d{1,4}"
    r"|GOC-\d{4}-(?:[A-Z]+\d*|\d+-[A-Z]+\d*)|\d{2}/\d{2}/\d{4}"
    r"|\d{1,2} de \w+ de \d{4}|\d{1,2} \w+ de (?:\w+|XXX) de \d{4}"
    r"|DE LA REP[ÚU]BLICA DE CUBA|MINISTERIO DE JUSTICIA|ISSN [\d-]+"
    r"|EDICI[ÓO]N (ORDINARIA|EXTRAORDINARIA)|A[ÑN]O [CXVI]+|N[úu]mero \d+)"
)

MALAYALAM = re.compile(r"[\u0d00-\u0d7f]")

# La Resolucion 18/2026 trae la fuente con el cmap desplazado: casi todo el
# cuerpo esta codificado con un corrimiento de -29 y los caracteres acentuados
# ocupan ranuras sueltas. Se decodifica linea a linea y solo en las lineas
# afectadas (las que usan \x03 como espacio).
SPECIAL = {
    "\x03": " ",
    "¿": "fi",
    "x": "ñ",
    "y": "ó",
    "t": "í",
    "i": "á",
    "e": "É",
    "p": "é",
    "~": "ú",
    "³": "“",
    "´": "”",
    "\x83": "•",
    "=": " ",
    "-": "-",
    "À": "fl",
    "Ò": "Ú",
    "Ï": "Ó",
    "Ë": "Í",
}


def decode_line(line: str) -> str:
    out = []
    for c in line:
        if c in SPECIAL:
            out.append(SPECIAL[c])
        elif 3 <= ord(c) <= 126:
            out.append(chr(ord(c) + 29))
        else:
            out.append(c)
    return "".join(out)


def page_lines(page, decode: bool = False) -> list[str]:
    """Lineas reales del PDF (modo dict). El modo texto parte los numeros de
    articulo en tramos sueltos; el dict los conserva dentro de la linea.
    La decodificacion se hace por tramo (span): en las lineas mixtas conviven
    tramos con la fuente rota y tramos correctos."""
    tmp = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            raw = ""
            for span in line["spans"]:
                t = span["text"]
                if decode and "\x03" in t:
                    t = decode_line(t).replace("=", " ")
                elif decode:
                    t = t.replace("=", " ")
                raw += t
            if MALAYALAM.search(raw):
                continue
            # pie de pagina con el titulo corriente de la norma
            if line["bbox"][3] >= page.rect.height * 0.92:
                continue
            tmp.append((round(line["bbox"][1], 1), round(line["bbox"][0], 1), raw.rstrip()))
    tmp.sort(key=lambda t: (t[0], t[1]))
    return [t[2] for t in tmp]


def clean_page(text, decode: bool = False) -> list[str]:
    if isinstance(text, str):
        raw_lines = text.splitlines()
    else:
        raw_lines = page_lines(text, decode=decode)
        text = None
    lines = []
    for line in raw_lines:
        s = line.strip()
        if not s or HEADER.match(s):
            continue
        lines.append(line)
    return lines


def tidy(text: str) -> str:
    text = text.replace("\xad", "")
    text = re.sub(r"\s*GOC-\d{4}-(?:[A-Z]+\d*|\d+-[A-Z]+\d*)\s*", " ", text)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


# ---------------------------------------------------------------- articulos

ART = re.compile(r"^[Aa]rt[íi]culo\.?\s*(\d+)\.(?:\s*(\d+)\.?)?\s*(.*)$")
DISPO = re.compile(
    r"^DISPOSICI[ÓO]N(?:ES)?\s+(FINAL|FINALES|TRANSITORIA|TRANSITORIAS|"
    r"ESPECIAL|ESPECIALES|ADICIONAL|DEROGATORIA|COM[ÚU]N)\b",
    re.I,
)
ENCABEZADO = re.compile(r"^(CAP[ÍI]TULO|SECCI[ÓO]N|T[ÍI]TULO|ANEXO)\b")

ORD = re.compile(
    r"^(ÚNICA|[Pp]rimera|[Ss]egunda|[Tt]ercera|[Cc]uarta|[Qq]uinta|[Ss]exta|"
    r"[Ss]éptima|[Oo]ctava|[Nn]ovena|[Dd]écima)\s*:",
)
RESET = re.compile(r"^(POR CUANTO|POR TANTO|RESUELVO|HAGO SABER|"
                   r"RESOLUCI[ÓO]N\s+\d|DECRETO\b|LEY\s+No)\b", re.I)

CODIGO = {
    "FINAL": "DF", "FINALES": "DF",
    "TRANSITORIA": "DT", "TRANSITORIAS": "DT",
    "ESPECIAL": "DE", "ESPECIALES": "DE",
    "ADICIONAL": "DA", "DEROGATORIA": "DD", "COMÚN": "DC", "COMUN": "DC",
}


def parse_norm(doc, p0, p1, nid, nombre, gaceta, offset, decode=False):
    """Devuelve lista de registros. offset: pagina_impresa = pagina + offset."""
    out, cur, last = [], None, 0
    dispo_code, dispo_n = None, 0
    for pn in range(p0, p1 + 1):
        for line in clean_page(doc[pn - 1], decode=decode):
            s = line.strip()
            if ENCABEZADO.match(s):
                if cur:
                    out.append(cur)
                cur = None
                continue
            if RESET.match(s):
                dispo_code = None
            m = ART.match(s)
            if m and dispo_code is None and last <= int(m.group(1)) <= last + 4:
                if cur:
                    out.append(cur)
                last = int(m.group(1))
                rest = (m.group(2) + ". " if m.group(2) else "") + m.group(3)
                cur = dict(norma_id=nid, norma=nombre, articulo=last, pagina=pn,
                           pagina_impresa=pn + offset, gaceta=gaceta, texto=rest)
                continue
            d = DISPO.match(s)
            if d:
                if cur:
                    out.append(cur)
                cur = None
                dispo_code = CODIGO.get(d.group(1).upper(), "DX")
                dispo_n = 0
                continue
            if dispo_code:
                o = ORD.match(s)
                if o:
                    if cur:
                        out.append(cur)
                    dispo_n += 1
                    cur = dict(norma_id=nid, norma=nombre,
                               articulo=f"{dispo_code}-{dispo_n}", pagina=pn,
                               pagina_impresa=pn + offset, gaceta=gaceta,
                               texto=s[o.end():].strip())
                    continue
            if cur:
                cur["texto"] += "\n" + line
    if cur:
        out.append(cur)
    for a in out:
        a["texto"] = tidy(a["texto"])
    return out


# --------------------------------------------------- resolucion 16 por secciones

SECCION = re.compile(
    r"^(?:[IVX]+\.(?:\d+\.?)*|[IVX]+\))\s+[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 ,.'’()/%-]{4,}$"
)


def parse_secciones(doc, p0, p1, nid, nombre, gaceta, offset):
    """Resolucion 16/2026 no numera articulos: se trocea por epigrafes en
    versalitas (I. OBJETIVO, IX.2.3. ...). Los epigrafes se repiten al cambiar
    de pagina, asi que se deduplica por titulo normalizado."""
    orden, regs = [], {}

    def clave(t):
        t = re.sub(r"^[IVX]+\.?[\d.]*\)?\s*", "", t)
        return re.sub(r"[^A-ZÁÉÍÓÚÑ0-9]+", " ", t).strip()[:70]

    for pn in range(p0, p1 + 1):
        for line in clean_page(doc[pn - 1]):
            s = re.sub(r"\s+", " ", line.strip())
            if SECCION.match(s):
                k = clave(s)
                if not k:
                    continue
                if k not in regs:
                    regs[k] = dict(norma_id=nid, norma=nombre, articulo=s[:70],
                                   pagina=pn, pagina_impresa=pn + offset,
                                   gaceta=gaceta, texto="")
                    orden.append(k)
                continue
            if not orden:
                if s:
                    regs["_pre"] = dict(norma_id=nid, norma=nombre,
                                        articulo="Resuelvo", pagina=pn,
                                        pagina_impresa=pn + offset, gaceta=gaceta,
                                        texto=s)
                    orden.append("_pre")
                continue
            regs[orden[-1]]["texto"] += "\n" + line

    trozos = []
    for k in orden:
        a = regs[k]
        a["texto"] = tidy(a["texto"])
        if len(a["texto"]) < 30:
            continue
        if len(a["texto"]) <= 1600:
            trozos.append(a)
            continue
        buf, n = "", 0
        for par in [x for x in a["texto"].split("\n") if x.strip()]:
            if len(buf) + len(par) > 1400 and buf:
                n += 1
                b = dict(a)
                b["texto"] = buf.strip()
                b["articulo"] = f"{a['articulo']} ({n})"
                trozos.append(b)
                buf = ""
            buf += par + "\n"
        if buf.strip():
            n += 1
            b = dict(a)
            b["texto"] = buf.strip()
            b["articulo"] = f"{a['articulo']} ({n})" if n > 1 else a["articulo"]
            trozos.append(b)
    return trozos


# ------------------------------------------------- decreto-ley 130 (modificativo)

def parse_dl130(doc, nid, nombre, gaceta, offset):
    out, cur, last = [], None, 0
    for pn in range(1, doc.page_count + 1):
        for line in clean_page(doc[pn - 1]):
            s = line.strip()
            m = re.match(r"^[“\"]?Art[íi]culo\s+(\d+)\.(\d?)\.?\s*(.*)$", s)
            if m and 200 <= int(m.group(1)) <= 260:
                if cur:
                    out.append(cur)
                last = int(m.group(1))
                cur = dict(norma_id=nid, norma=nombre, articulo=last, pagina=pn,
                           pagina_impresa=pn + offset, gaceta=gaceta,
                           texto=m.group(3))
                continue
            if cur:
                cur["texto"] += "\n" + line
    if cur:
        out.append(cur)
    for a in out:
        a["texto"] = tidy(a["texto"]).strip("”\" ")
    return out


# ---------------------------------------------------------------- main

def main():
    piezas = []

    d51 = pymupdf.open(BASE / "gaceta90_ext2021_DL51.pdf")
    piezas += parse_norm(d51, 2, 8, "decreto-ley-51-2021",
                         "Decreto-Ley 51/2021 De los Registros Públicos de Bienes Inmuebles",
                         "GOC-2021-955-EX90 (Gaceta 90 Ext. 20/10/2021)", 761)

    r493 = pymupdf.open(BASE / "gaceta97_ext2021_res493.pdf")
    piezas += parse_norm(r493, 2, 22, "res-493-2021-registro-central",
                         "Resolución 493/2021 Normas y Procedimientos del Registro Central de la Propiedad de Bienes Inmuebles",
                         "GOC-2021-1053-EX97 (Gaceta 97 Ext. 19/11/2021)", 805)

    l145 = pymupdf.open(BASE / "ley145_ordenamiento_faolex.pdf")
    piezas += parse_norm(l145, 1, 26, "ley-145-2021-ordenamiento",
                         "Ley 145/2021 Del Ordenamiento Territorial y Urbano y la Gestión del Suelo",
                         "GOC-2022-1061-O116 (Gaceta 116, 24/11/2022)", 3394)

    d68 = pymupdf.open(BASE / "decreto_reglamento_ley145_faolex.pdf")
    piezas += parse_norm(d68, 1, 40, "decreto-68-2022-reglamento-ley145",
                         "Decreto 68/2022 Reglamento de la Ley 145 del Ordenamiento Territorial y Urbano",
                         "GOC-2022-1062-O116 (Gaceta 116, 24/11/2022)", 3419)

    # Resolucion 174/2022: viene en la misma Gaceta 116 que la Ley 145 y el
    # Decreto 68 (paginas 105-128 del PDF; pagina impresa 3498 = pdf 105).
    g116 = pymupdf.open(BASE / "g116.pdf")
    piezas += parse_norm(g116, 105, 128, "res-174-2022-regulaciones-urbanisticas",
                         "Resolución 174/2022 INOTU Regulaciones urbanísticas generales para los asentamientos humanos concentrados",
                         "GOC-2022-1066-O116 (Gaceta 116, 24/11/2022)", 3393)

    g86 = pymupdf.open(BASE / "gaceta86_2026.pdf")
    piezas += parse_norm(g86, 154, 164, "res-15-2026-catastro",
                         "Resolución 15/2026 Certificación catastral de inmuebles",
                         "GOC-2026-611-O86 (Gaceta 86, 14/10/2026)", 2888)
    sec16 = parse_secciones(g86, 165, 182, "res-16-2026-valoracion-catastral",
                             "Resolución 16/2026 Valoración catastral de los inmuebles",
                             "GOC-2026-612-O86 (Gaceta 86, 14/10/2026)", 2888)
    sec16.sort(key=lambda r: r["pagina"])
    piezas += sec16
    piezas.append(dict(norma_id="res-16-2026-valoracion-catastral",
                       norma="Resolución 16/2026 Valoración catastral de los inmuebles",
                       articulo="Anexos: tablas de coeficientes", pagina=183,
                       pagina_impresa=3071, gaceta="GOC-2026-612-O86 (Gaceta 86, 14/10/2026)",
                       texto=tidy("\n".join(clean_page(g86[pn - 1]) and
                                             "\n".join(clean_page(g86[pn - 1]))
                                             for pn in range(183, 187)))))

    r18 = pymupdf.open(BASE / "res18_2026_division_usufructo.pdf")
    piezas += parse_norm(r18, 1, 15, "res-18-2026-inotu",
                         "Resolución 18/2026 INOTU Procedimiento para construir, dividir o ampliar bienhechurías en usufructo",
                         "GOC-2026-518-O75 (Gaceta 75, 09/09/2026)", 2426, decode=True)

    dl130 = pymupdf.open(BASE / "gaceta74_2026_DL130.pdf")
    piezas += parse_dl130(dl130, "decreto-ley-130-2026",
                          "Decreto-Ley 130/2026 Modificativo del Código Civil (usufructo)",
                          "GOC-2026-493-O74 (Gaceta 74, 03/09/2026)", 2224)

    limpio, vistos = [], set()
    for a in piezas:
        if not a["texto"] or len(a["texto"]) < 25:
            continue
        key = (a["norma_id"], a["articulo"])
        if key in vistos:
            continue
        vistos.add(key)
        limpio.append(a)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(limpio, open(OUT, "w"), ensure_ascii=False, indent=1)

    from collections import defaultdict
    by = defaultdict(list)
    for a in limpio:
        by[a["norma_id"]].append(a["articulo"])
    for k, v in by.items():
        nums = [x for x in v if isinstance(x, int)]
        faltan = [n for n in range(1, max(nums) + 1) if n not in set(nums)] if nums else []
        print(f"{k}: {len(v)} registros, arts {min(nums) if nums else '-'}-"
              f"{max(nums) if nums else '-'}, huecos={faltan[:12]}")
    print("total", len(limpio), "->", OUT)


if __name__ == "__main__":
    sys.exit(main())
