"""Parser único para Decreto 308, Código Civil, Código de Procesos, Código Penal y Código de las Familias.
Sustituye a parse_lote2.py y parse_codigo_civil.py (que partían el texto en CADA mención "Artículo N", incluso las citas internas).

Reglas que corrigen los fallos del corpus anterior:
  1. Un artículo empieza SOLO si la línea empieza por "Artículo N." (con punto: "Artículo 1.", "1.1.", "1.-"), y N es mayor que el último
     artículo abierto y no lo supera en más de MAX_SALTO. Así una cita como "el artículo 25 de este Decreto" nunca abre un artículo.
  2. Los encabezados (CAPÍTULO, SECCIÓN, TÍTULO, LIBRO, DISPOSICIONES...) cierran el artículo y no se pegan a su texto.
  3. Cabeceras y pies de la Gaceta fuera; el folio impreso (número de 4 cifras de la cabecera) va a pagina_impresa.
  4. Guiones de corte de palabra: "refe-ridos", "pre-sente". Se unen solo si la palabra unida existe en el vocabulario del corpus
     (o si el guion está al final de línea y lo que sigue empieza en minúscula). "teórico-práctico" y "Decreto-Ley" no se tocan.
  5. Notas del Código Civil actualizado ("MODIFICADO por...", "NOTA. ...") van a `modificado_por`, no al texto del artículo.
  6. Artículos derogados: campo `derogado_por` (Civil 470 y 473, Decreto-Ley 130/2026).
Al final imprime un informe: registros, último artículo, huecos y duplicados. Si hay huecos, revisarlos antes de usar el corpus.

Uso:  python src/parse_codigos.py            (PDFs en fuentes/)      python src/parse_codigos.py --verbose
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "processed"
MAX_SALTO = 8

NORMAS = [
    dict(nid="decreto-308", norma="Decreto 308/2012 Reglamento de la Ley 113 Del Sistema Tributario", gaceta="Decreto 308/2012",
         pdf=["Decreto 308.pdf", "Decreto_308.pdf"], salida="articulos_decreto-308.json", derogados={}, sin_nulos=True),
    dict(nid="codigo-civil-1987", norma="Código Civil de la República de Cuba (Ley 59 de 1987, versión actualizada)",
         gaceta="Código Civil, versión actualizada al 8/06/2023",
         pdf=["Ley 59-87 Codigo Civil cubano.pdf", "Ley_59-87_Codigo_Civil_cubano.pdf"], salida="articulos_codigo_civil.json",
         derogados={"60": "Ley 156/2022 Código de las Familias, Disposición Final Vigesimotercera",
                    "470": "Decreto-Ley 130/2026", "473": "Decreto-Ley 130/2026"},
         rangos_derogados=[("448-465", 448, 465, "Decreto-Ley 263/2008 Del contrato de seguro, Disposición Final Tercera"),
                           ("542-544", 542, 544, "Ley 156/2022 Código de las Familias, Disposición Final Vigesimotercera")]),
    dict(nid="codigo-procesos-2021", norma="Código de Procesos (Ley 141/2021)", gaceta="GOC-2021-O138 (07/12/2021)",
         pdf=["goc-2021-o138.-ley-141-2021-codigo-de-procesos.pdf", "goc-2021-o138.pdf"], salida="articulos_codigo-procesos-2021.json", derogados={}),
    dict(nid="codigo-penal-2022", norma="Código Penal (Ley 151/2022)", gaceta="GOC-2022-O93",
         pdf=["goc-2022-o93_0.pdf", "goc-2022-o93.pdf"], salida="articulos_codigo-penal-2022.json", derogados={}),
    dict(nid="codigo-familias-2022", norma="Código de las Familias (Ley 156/2022)", gaceta="GOC-2022-O99",
         pdf=["goc-2022-o99.pdf"], salida="articulos_codigo-familias-2022.json", derogados={}),
]

CABECERA = re.compile(
    r"^(GACETA OFICIAL|DE LA REP[ÚU]BLICA DE CUBA|MINISTERIO DE JUSTICIA|ISSN [\d-]+|EDICI[ÓO]N [A-ZÁÉÍÓÚ]+|"
    r"\d{1,2}(?:ro\.)? de \w+ de \d{4}|Ley \d+/\d{4} .*\(GOC-.*\))$")
FOLIO = re.compile(r"^\d{3,4}$")
ART = re.compile(r"^(?:ART[IÍ]CULO|Art[íi]culo)\.?\s*(\d+)(?:\.(\d+))?\s*(?:\.-|\.|-)\s*(.*)$")
ENCABEZADO = re.compile(r"^(?:(?:CAP[ÍI]TULO|SECCI[ÓO]N|T[ÍI]TULO|LIBRO|PARTE|ANEXO)\b.{0,40}|DISPOSICI[ÓO]N(?:ES)?\s+[A-ZÁÉÍÓÚ ]+)$")
ANOTACION = re.compile(r"^(?:MODIFICAD[OA]|ADICIONAD[OA]|DEROGAD[OA]|SUSTITUID[OA]|INCORPORAD[OA]|NOTA\.)\b")
CORRECCIONES_DECRETO_308 = {"e n-mascarar": "enmascarar", "l e-vantada": "levantada", "domi-ciliadas": "domiciliadas", "remitir-la": "remitirla"}
PALABRA = re.compile(r"(?<![-\w])[a-záéíóúñü]{4,}(?![-\w])")


def localiza(nombres):
    for c in ("fuentes", "data/raw", "data/fuentes", "."):
        for n in nombres:
            if (ROOT / c / n).exists():
                return ROOT / c / n
    raise SystemExit(f"falta el PDF {nombres[0]}: colócalo en fuentes/")


def vocabulario(extra_textos):
    """Palabras (sin guiones pegados) de todo el corpus ya existente y de los propios PDFs: sirve para decidir si 'refe-ridos' es 'referidos'."""
    voc = set()
    todos = OUT_DIR / "articulos_todos.json"
    if todos.exists():
        for r in json.loads(todos.read_text(encoding="utf-8")):
            voc.update(PALABRA.findall(r["texto"].lower()))
    for t in extra_textos:
        voc.update(PALABRA.findall(t.lower()))
    return voc


def desguiona(texto, voc):
    texto = texto.replace("\xad", "")
    def fin_linea(m):
        izq, der = m.group(1), m.group(2)
        return izq + der                                    # guion al final de línea + minúscula: es un corte de palabra
    texto = re.sub(r"([A-Za-záéíóúñü])-\s*\n\s*([a-záéíóúñü])", lambda m: m.group(1) + m.group(2), texto)
    def interno(m):
        unida = (m.group(1) + m.group(2)).lower()
        izq_ok, der_ok = m.group(1).lower() in voc, m.group(2).lower() in voc
        return m.group(1) + m.group(2) if (unida in voc or (not izq_ok and not der_ok)) else m.group(0)
    texto = re.sub(r"(?<![-\w])([A-Za-záéíóúñü]{2,})-([a-záéíóúñü]{2,})(?![-\w])", interno, texto)
    return texto


def texto_sin_espacios_nulos(page):
    """El PDF del Decreto 308 trae, junto a cada guion de corte, un espacio de ancho cero ('rec i-procidad', 'Trib utaria').
    pymupdf lo cuenta como espacio real; aquí se descartan los espacios cuyo ancho es casi nulo y se conservan los reales."""
    lineas = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            chars = [c for s in l["spans"] for c in s["chars"]]
            lineas.append("".join(c["c"] for c in chars if c["c"] != " " or (c["bbox"][2] - c["bbox"][0]) > 0.3))
    return "\n".join(lineas)


def reparar_espacios(texto, voc):
    """El PDF del Decreto 308 tiene la capa de texto dañada: 'rec i-procidad', 'funci o-nes', 'Trib utaria' (un espacio suelto dentro de la palabra).
    Se repara solo cuando la palabra completa existe en el vocabulario y ninguno de los trozos es una palabra por sí solo."""
    def conocida(w):
        return w.lower() in voc
    def r1(m):                                                 # fragmento + letra suelta + guion + resto: ese patrón no existe en texto normal
        a, b, c = m.group(1), m.group(2), m.group(3)
        if len(a) == 1 and (a + b + c).lower() not in voc:
            return m.group(0)
        return a + b + c
    texto = re.sub(r"\b([A-Za-záéíóúñ]{1,})[ \n]([a-záéíóúñ])-[ \n]*([a-záéíóúñ]{2,})\b", r1, texto)
    def r2(m):                                                 # dos fragmentos que no son palabras y juntos sí
        a, b = m.group(1), m.group(2)
        return a + b if (a + b).lower() in voc and not conocida(a) and len(a) >= 4 else m.group(0)
    texto = re.sub(r"\b([A-Za-záéíóúñ]{3,})[ \n]([a-záéíóúñ]{3,})\b", r2, texto)
    for mal, bien in CORRECCIONES_DECRETO_308.items():         # los pocos casos que ninguna regla general resuelve con seguridad
        texto = texto.replace(mal, bien)
    return texto


def paginas(pdf, sin_nulos=False):
    doc = pymupdf.open(pdf)
    return [texto_sin_espacios_nulos(doc[i]) if sin_nulos else doc[i].get_text("text") for i in range(len(doc))]


def parsear(cfg, voc_extra=None):
    pdf = localiza(cfg["pdf"])
    pags = paginas(pdf, cfg.get("sin_nulos", False))
    voc = voc_extra
    regs, cur, last, anot = [], None, 0, False
    ignorados = []
    for pno, texto in enumerate(pags, 1):
        lineas = [l.strip() for l in texto.splitlines()]
        folio = next((int(l) for l in lineas[:12] + lineas[-4:] if FOLIO.match(l) and int(l) > 99), None) if "Gaceta" in cfg["gaceta"] or "GOC" in cfg["gaceta"] else None
        for s in lineas:
            if not s or CABECERA.match(s) or FOLIO.match(s):
                continue
            s = re.sub(r"\(\s+(\w+)\s+\)", r"(\1)", s)
            s = re.sub(r"^(ART[IÍ]CULO\s+\d+)\s+(\d+\.)", r"\1.\2", s)          # "ARTÍCULO 304 1." -> "ARTÍCULO 304.1."
            rango = re.search(r"art[íi]culos?\s+(?:del\s+)?(\d+)\s+(?:al|a)\s+(\d+)", s, re.I) if re.match(r"^(DEROGAD|ART[IÍ]CULOS)", s) else None
            if rango and int(rango.group(2)) > last:
                last = int(rango.group(2))                    # bloque de artículos derogados: no hay texto, pero la numeración salta
            m = ART.match(s)
            if m:
                n = int(m.group(1))
                if last < n <= last + MAX_SALTO:
                    if cur:
                        regs.append(cur)
                    last, anot = n, False
                    sub = (m.group(2) + ". ") if m.group(2) else ""
                    cur = dict(norma_id=cfg["nid"], norma=cfg["norma"], articulo=n, pagina=pno, pagina_impresa=folio,
                               gaceta=cfg["gaceta"], texto=(sub + m.group(3)).strip())
                    continue
                ignorados.append((pno, s[:60]))             # cita o numeración fuera de secuencia: sigue siendo texto del artículo
            s_enc = re.sub(r"^\(MODIFICAD[OA]\)\s*", "", s)
            if ENCABEZADO.match(s_enc) and (s_enc.isupper() or s.startswith(("Título", "Capítulo"))) and len(s) < 70 and last:
                if cur:
                    regs.append(cur)
                cur, anot = None, False
                continue
            if cur is None:
                continue
            if ANOTACION.match(s) or anot:
                anot = True
                cur["modificado_por"] = (cur.get("modificado_por", "") + " " + s).strip()
                continue
            cur["texto"] += "\n" + s
    if cur:
        regs.append(cur)
    for etiqueta, desde, hasta, quien in cfg.get("rangos_derogados", []):
        pag = next((r["pagina"] for r in regs if r["articulo"] == desde - 1), None)
        regs.append(dict(norma_id=cfg["nid"], norma=cfg["norma"], articulo=etiqueta, pagina=pag, pagina_impresa=None, gaceta=cfg["gaceta"],
                         texto=f"Artículos {desde} a {hasta} (derogados).", derogado_por=quien))
    for r in regs:
        r["texto"] = re.sub(r"[ \t]+", " ", desguiona(reparar_espacios(r["texto"], voc) if cfg.get("sin_nulos") else r["texto"], voc))
        r["texto"] = re.sub(r"\s*\n\s*", " ", r["texto"]).strip()
        if r.get("modificado_por"):
            r["modificado_por"] = re.sub(r"\s+", " ", r["modificado_por"])
        d = cfg["derogados"].get(str(r["articulo"]))
        if d:
            r["derogado_por"] = d
    return regs, " ".join(pags), ignorados


def informe(cfg, regs, verbose=False):
    nums = [r["articulo"] for r in regs if isinstance(r["articulo"], int)]
    mx = max(nums)
    cubiertos = set(nums)
    for _, d, h, _ in cfg.get("rangos_derogados", []):
        cubiertos |= set(range(d, h + 1))
    huecos = [n for n in range(1, mx + 1) if n not in cubiertos]
    dups = sorted({n for n in nums if nums.count(n) > 1})
    con_guion = sum(1 for r in regs if re.search(r"[a-záéíóú]-[a-záéíóú]", r["texto"]))
    cortos = [r["articulo"] for r in regs if len(r["texto"]) < 25]
    print(f"{cfg['nid']}: {len(regs)} registros, último art. {mx}, huecos={huecos[:25]}{'...' if len(huecos) > 25 else ''}, "
          f"duplicados={dups[:10]}, con guion restante={con_guion}, textos cortos={cortos[:10]}, derogados={[r['articulo'] for r in regs if r.get('derogado_por')]}")
    return huecos


def main():
    verbose = "--verbose" in sys.argv
    textos = [" ".join(paginas(localiza(c["pdf"]), c.get("sin_nulos", False))) for c in NORMAS]
    voc = vocabulario(textos)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hay_huecos = False
    for cfg in NORMAS:
        regs, _, ignorados = parsear(cfg, voc)
        (OUT_DIR / cfg["salida"]).write_text(json.dumps(regs, ensure_ascii=False, indent=1), encoding="utf-8")
        if informe(cfg, regs, verbose):
            hay_huecos = True
        if verbose:
            for p, l in ignorados[:8]:
                print(f"    [fuera de secuencia] pág. {p}: {l}")
    print("Hecho. Siguiente paso: python src/merge_corpus.py")
    return 1 if hay_huecos else 0


if __name__ == "__main__":
    raise SystemExit(main())
