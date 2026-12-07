"""Parser del Codigo Civil de Cuba (Ley 59 de 1987).

Genera data/processed/articulos_codigo_civil.json con el mismo esquema que
articulos_todos.json (norma_id, norma, articulo, pagina, gaceta, texto,
pagina_impresa) mas el campo derogado_por para los articulos derogados por el
Decreto-Ley 130/2026 (arts. 470 y 473).

Uso:
    python src/parse_codigo_civil.py
"""
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "fuentes" / "Ley 59-87 Codigo Civil cubano.pdf"
OUT = ROOT / "data" / "processed" / "articulos_codigo_civil.json"

NORMA_ID = "codigo-civil-1987"
NORMA = "Codigo Civil de la Republica de Cuba (Ley 59 de 1987)"
DEROGADOS = {"470", "473"}  # derogados por Disposicion Final Primera del DL 130/2026

ART_RE = re.compile(r"Art[ií]culo\s+(\d+(?:\.\d+)?)\b", re.IGNORECASE)


def main():
    doc = pymupdf.open(PDF)
    registros = []
    actual = None
    for pno in range(doc.page_count):
        page = doc[pno]
        texto = page.get_text()
        for linea in texto.splitlines():
            m = ART_RE.search(linea)
            if m:
                if actual is not None:
                    registros.append(actual)
                num = m.group(1)
                actual = {
                    "norma_id": NORMA_ID,
                    "norma": NORMA,
                    "articulo": int(num.split(".")[0]) if num.split(".")[0].isdigit() else num,
                    "pagina": pno + 1,
                    "gaceta": "Gaceta Oficial 1987",
                    "texto": linea.strip(),
                    "pagina_impresa": None,
                }
                if str(actual["articulo"]) in DEROGADOS:
                    actual["derogado_por"] = "Decreto-Ley 130/2026"
            elif actual is not None:
                actual["texto"] += " " + linea.strip()
        # fin de pagina: no cerramos el articulo, sigue en la siguiente
    if actual is not None:
        registros.append(actual)

    # limpieza basica del texto
    for r in registros:
        r["texto"] = re.sub(r"\s+", " ", r["texto"]).strip()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Generados {len(registros)} articulos en {OUT}")
    print(f"Derogados marcados: {sum(1 for r in registros if r.get('derogado_por'))}")


if __name__ == "__main__":
    raise SystemExit(main())
