"""Parsea la capa tributaria del coste de una escritura de división.

Hasta la v4 el corpus tenía la tarifa notarial (Resolución 333/2025) pero no
los impuestos que se pagan aparte. Este script añade:

  1) Ley 113 "Del Sistema Tributario", versión actualizada publicada en la
     Gaceta Oficial Extraordinaria 1 de 2026 (GOC-2026-ES1):
       - Artículos 215 a 223 (Título VI, Impuesto sobre Documentos).
       - Anexo 4 completo: cuantías del Impuesto sobre Documentos, con las dos
         columnas Grupo 1 / Grupo 2.
       - Disposición Especial SEGUNDA del Decreto-Ley 21/2020, que define quién
         es Grupo 1 y quién es Grupo 2.
  2) Resolución 59/2017 del Ministerio de Finanzas y Precios: precios de la
     certificación catastral (la que exige la Resolución 15/2026 art. 16).

Salida: data/processed/articulos_aranceles.json

    python src/parse_aranceles.py

IMPORTANTE (Windows): el JSON de salida se escribe en UTF-8 explicito. Sin
encoding="utf-8", Python usa el locale del sistema (cp1252 en Windows en
espanol) y falla o corrompe comillas tipograficas, guiones largos y otros
caracteres no representables.
"""
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "articulos_aranceles.json"

def localiza(nombre: str) -> Path:
    """Busca el PDF en las carpetas habituales del proyecto."""
    for carpeta in ("fuentes", "data/raw", "data/fuentes", "."):
        ruta = ROOT / carpeta / nombre
        if ruta.exists():
            return ruta
    raise SystemExit(
        f"falta {nombre}: colócalo en fuentes/ (o en data/raw/). "
        "Los dos PDF están incluidos en el zip de la entrega, carpeta fuentes/."
    )


PDF_LEY113 = localiza("ley113_tributario_ES1_2026.pdf")
PDF_RES59 = localiza("res59_2017_mfp.pdf")

NORMA113 = "Ley 113/2012 Del Sistema Tributario (versión actualizada)"
NORMA59 = "Resolución 59/2017 del MFP (precios de la certificación catastral)"
GACETA113 = "GOC-2026-ES1 (Gaceta Extraordinaria 1 de 12/01/2026)"
GACETA59 = "Resolución 59/2017, MFP (documento oficial del Ministerio de Finanzas y Precios)"

RUIDO = re.compile(
    r"^(Gaceta Oficial de la República|GOC-2026-ES1|Ministerio de Finanzas y Precios|Ministra|\d{1,3}|\d{2}/\d{2}/\d{4})$"
)
CORTE = re.compile(r"^(TÍTULO|TITULO|CAPÍTULO|CAPITULO|SECCIÓN|SECCION|ANEXO|LIBRO|DISPOSICI)")
ART = re.compile(r"^Art[íi]culo\s+(\d+)\.\s*(.*)$")

# Caracteres corruptos de la capa de texto de este PDF: la tilde se sustituye
# por otra letra con forma parecida ("pśblico", "jurķdico", "trįmites",
# "cuantķas", "ń"). Se mapean a la vocal correcta para que el JSON quede
# limpio y las citas del modelo ("público") coincidan al verificar.
TRANSLATE = str.maketrans({
    "į": "a", "ķ": "i", "ś": "u", "ń": "n",
    "Į": "A", "Ķ": "I", "Ś": "U", "Ń": "N",
})


def limpia_pagina(texto: str) -> list[str]:
    out = []
    for ln in texto.split("\n"):
        ln = ln.strip()
        if not ln or RUIDO.match(ln):
            continue
        out.append(ln)
    return out


def junta(lineas: list[str]) -> str:
    """Une líneas en un párrafo, respetando los incisos a) b) c)."""
    partes = []
    for ln in lineas:
        if re.match(r"^[a-z]\)\s", ln) or re.match(r"^\d+\.\s", ln):
            partes.append("\n" + ln)
        else:
            partes.append(" " + ln)
    txt = "".join(partes).strip()
    txt = re.sub(r"[ \t]+", " ", txt)
    return txt


def extrae_articulos(doc, paginas, desde, hasta):
    """Devuelve [(num, texto, pagina)] para los artículos desde..hasta."""
    lineas = []
    for p in paginas:
        for ln in limpia_pagina(doc[p - 1].get_text()):
            lineas.append((p, ln))

    res = []
    actual, buf, pag_art = None, [], None
    for p, ln in lineas:
        m = ART.match(ln)
        if m:
            num = int(m.group(1))
            if actual is not None and desde <= actual <= hasta:
                res.append((actual, junta(buf), pag_art))
            if desde <= num <= hasta:
                actual, buf, pag_art = num, [m.group(2)], p
            else:
                actual, buf, pag_art = None, [], None
            continue
        if actual is None:
            continue
        if CORTE.match(ln):
            if desde <= actual <= hasta:
                res.append((actual, junta(buf), pag_art))
            actual, buf, pag_art = None, [], None
            continue
        buf.append(ln)
    if actual is not None and desde <= actual <= hasta:
        res.append((actual, junta(buf), pag_art))
    return res


def precio(txt: str) -> str:
    txt = (txt or "").replace("\n", " ").strip()
    txt = re.sub(r"\s+", " ", txt)
    return txt


def arregla(txt: str) -> str:
    """Repara tres defectos de la capa de texto del PDF oficial.

    - Tildes corruptas: "pśblico", "jurķdico", "trįmites", "cuantķas", "ń".
    - La ligadura "fi" sale desplazada: "certifci ación", "superfci ie",
      "ofci ial", "defni itiva".
    - Las palabras partidas al final de línea quedan con guion y espacio:
      "obligacio- nes", "extran- jeras".
    """
    txt = txt.translate(TRANSLATE)
    txt = re.sub(r"fci\s+([aeiouáéíóú])", r"fic\1", txt)
    txt = re.sub(r"fsi\s+([aeiouáéíóú])", r"fis\1", txt)
    txt = re.sub(r"\bdefni\s+", "defini", txt)
    txt = re.sub(r"(?<=[a-záéíóúñ])-\s+(?=[a-záéíóúñ])", "", txt)
    txt = txt.replace("fijaciónde", "fijación de")
    txt = re.sub(r"[ \t]+", " ", txt)
    return txt


def extrae_anexo4(doc, paginas):
    """Anexo 4: numerales con sus incisos y las cuantías de cada grupo."""
    numerales = []          # [(num, titulo, [lineas], pagina)]
    actual = None
    for p in paginas:
        for tabla in doc[p - 1].find_tables().tables:
            for fila in tabla.extract():
                celdas = [(c or "").replace("\n", " ").strip() for c in fila]
                if not any(celdas):
                    continue
                num, desc, g1, g2 = (celdas + ["", "", "", ""])[:4]
                if desc.lower().startswith("documentos gravados") or num.lower() == "documentos gravados":
                    continue
                if g1.lower().startswith("grupo"):
                    continue
                num = num.strip()
                if re.fullmatch(r"\d{1,2}", num):
                    if actual:
                        numerales.append(actual)
                    titulo = desc
                    c1, c2 = precio(g1), precio(g2)
                    if c1 and c2:
                        titulo += f" — Grupo 1: {c1} | Grupo 2: {c2}"
                    elif c1:
                        titulo += f" — Grupo 1: {c1}"
                    elif c2:
                        titulo += f" — Grupo 2: {c2}"
                    actual = {"num": int(num), "titulo": titulo, "lineas": [], "pagina": p}
                    continue
                if actual is None:
                    continue
                texto = desc
                if not texto:
                    continue
                c1, c2 = precio(g1), precio(g2)
                if c1 or c2:
                    if c1 and c2:
                        texto += f" — Grupo 1: {c1} | Grupo 2: {c2}"
                    elif c1:
                        texto += f" — Grupo 1: {c1}"
                    else:
                        texto += f" — Grupo 2: {c2}"
                actual["lineas"].append(texto)
    if actual:
        numerales.append(actual)
    return numerales


def main() -> int:
    doc = pymupdf.open(PDF_LEY113)
    regs = []

    # 1) Artículos 215 a 223 del Título VI (Impuesto sobre Documentos)
    for num, texto, pag in extrae_articulos(doc, [37, 38], 215, 223):
        regs.append({
            "norma_id": "ley-113-2026",
            "norma": NORMA113,
            "articulo": num,
            "pagina": pag,
            "pagina_impresa": pag,
            "gaceta": GACETA113,
            "texto": texto,
        })

    # 2) Disposición Especial SEGUNDA del Decreto-Ley 21/2020 (Grupo 1 / Grupo 2)
    txt100 = doc[99].get_text()
    i = txt100.find("SEGUNDA: A los efectos")
    j = txt100.find("DISPOSICIONES FINALES")
    if i > 0 and j > i:
        grupo = junta(limpia_pagina(txt100[i:j]))
        regs.append({
            "norma_id": "ley-113-2026",
            "norma": NORMA113,
            "articulo": "DE-SEGUNDA",
            "pagina": 100,
            "pagina_impresa": 100,
            "gaceta": GACETA113,
            "texto": grupo,
        })

    # 3) Anexo 4 completo
    for n in extrae_anexo4(doc, range(83, 96)):
        cuerpo = [n["titulo"]] + n["lineas"]
        regs.append({
            "norma_id": "ley-113-2026",
            "norma": NORMA113,
            "articulo": f"Anexo 4-numeral-{n['num']}",
            "pagina": n["pagina"],
            "pagina_impresa": n["pagina"],
            "gaceta": GACETA113,
            "texto": "\n".join(cuerpo),
        })

    # 4) Resolución 59/2017 del MFP: precios de la certificación catastral
    d59 = pymupdf.open(PDF_RES59)
    crudo = "\n".join(d59[p].get_text() for p in range(d59.page_count))
    crudo = crudo.replace("\f", "\n")
    bloques = re.split(r"\n(?=(?:PRIMERO|SEGUNDO|TERCERO):)", crudo)
    orden = ["PRIMERO", "SEGUNDO", "TERCERO"]
    for bloque in bloques:
        bloque = bloque.strip()
        if not bloque:
            continue
        clave = bloque[:12].split(":")[0]
        if clave not in orden:
            continue
        lineas = [ln for ln in limpia_pagina(bloque) if ln]
        texto = junta(lineas)
        pag = 1 if clave == "PRIMERO" else (3 if clave == "TERCERO" else 2)
        regs.append({
            "norma_id": "res-59-2017-mfp",
            "norma": NORMA59,
            "articulo": clave,
            "pagina": pag,
            "pagina_impresa": pag,
            "gaceta": GACETA59,
            "texto": texto,
        })

    for r in regs:
        r["texto"] = arregla(r["texto"])

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(regs, f, ensure_ascii=False, indent=1)

    normas = {}
    for r in regs:
        normas[r["norma_id"]] = normas.get(r["norma_id"], 0) + 1
    print(f"{len(regs)} registros -> {OUT.name}")
    for k, v in sorted(normas.items()):
        print(f"  {k}: {v}")
    vacios = [r for r in regs if len(r["texto"]) < 40]
    for r in vacios:
        print(f"  AVISO texto corto: {r['norma_id']} {r['articulo']}: {r['texto']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())