"""Parser del segundo lote de normas: Decreto 308, Codigo de Procesos,
Codigo Penal (Ley 151/2022) y Codigo de las Familias (Ley 156/2022).

Genera un JSON por norma en data/processed/ con el mismo esquema que
articulos_todos.json (norma_id, norma, articulo, pagina, gaceta, texto,
pagina_impresa) mas el campo derogado_por (opcional).

Uso:
    python src/parse_lote2.py
"""
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "processed"

LOTE = [
    {
        "pdf": ROOT / "fuentes" / "Decreto 308.pdf",
        "norma_id": "decreto-308",
        "norma": "Decreto 308",
        "gaceta": "Gaceta Oficial",
        "derogados": set(),
    },
    {
        "pdf": ROOT / "fuentes" / "Código de Procesos 23-9-2021.pdf",
        "norma_id": "codigo-procesos-2021",
        "norma": "Codigo de Procesos (23-9-2021)",
        "gaceta": "Gaceta Oficial",
        "derogados": set(),
    },
    {
        "pdf": ROOT / "fuentes" / "goc-2022-o93_0.pdf",
        "norma_id": "codigo-penal-2022",
        "norma": "Codigo Penal (Ley 151/2022)",
        "gaceta": "GOC-2022-O93",
        "derogados": set(),
    },
    {
        "pdf": ROOT / "fuentes" / "goc-2022-o99.pdf",
        "norma_id": "codigo-familias-2022",
        "norma": "Codigo de las Familias (Ley 156/2022)",
        "gaceta": "GOC-2022-O99",
        "derogados": set(),
    },
]

ART_RE = re.compile(r"Art[ií]culo\s+(\d+(?:\.\d+)?)\b", re.IGNORECASE)


def parsear(cfg):
    doc = pymupdf.open(cfg["pdf"])
    registros = []
    actual = None
    for pno in range(doc.page_count):
        texto = doc[pno].get_text()
        for linea in texto.splitlines():
            m = ART_RE.search(linea)
            if m:
                if actual is not None:
                    registros.append(actual)
                num = m.group(1)
                art_num = int(num.split(".")[0]) if num.split(".")[0].isdigit() else num
                actual = {
                    "norma_id": cfg["norma_id"],
                    "norma": cfg["norma"],
                    "articulo": art_num,
                    "pagina": pno + 1,
                    "gaceta": cfg["gaceta"],
                    "texto": linea.strip(),
                    "pagina_impresa": None,
                }
                if str(art_num) in cfg["derogados"]:
                    actual["derogado_por"] = "pendiente de verificar"
            elif actual is not None:
                actual["texto"] += " " + linea.strip()
    if actual is not None:
        registros.append(actual)
    for r in registros:
        r["texto"] = re.sub(r"\s+", " ", r["texto"]).strip()
    out = OUT_DIR / f"articulos_{cfg['norma_id']}.json"
    out.write_text(json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{cfg['norma_id']}: {len(registros)} articulos -> {out.name}")
    return len(registros)


def main():
    total = 0
    for cfg in LOTE:
        total += parsear(cfg)
    print(f"Total: {total} articulos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())