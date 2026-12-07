"""Comprueba que cada fila de data/fichas/medidas_desglose.json sale de una
norma del corpus y que la cita esta literalmente en el articulo citado.

Si la cita no aparece, la fila se marca como FALLA: eso significa que el dato
no se puede sostener y hay que corregirlo o moverlo a "pendientes".

    python src/verifica_ficha.py           # solo comprueba
    python src/verifica_ficha.py --write   # ademas corrige pagina_impresa

IMPORTANTE (Windows): los JSON se leen tolerando UTF-8 y, si el archivo quedo
guardado en cp1252, se reintenta con cp1252. La ficha, si se reescribe, va en
UTF-8.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data" / "processed" / "articulos_todos.json"
FICHA = ROOT / "data" / "fichas" / "medidas_desglose.json"


def _carga(ruta: Path):
    raw = ruta.read_bytes()
    try:
        return json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return json.loads(raw.decode("cp1252"))


def norm(s: str) -> str:
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def main() -> int:
    corpus = _carga(CORPUS)
    ficha = _carga(FICHA)
    idx = {(r["norma_id"], str(r["articulo"])): r for r in corpus}

    fallas = 0
    for req in ficha["requisitos"]:
        reg = idx.get((req["norma_id"], str(req["articulo"])))
        if reg is None:
            print(f"FALLA  {req['id']}: no existe {req['norma_id']} art. {req['articulo']}")
            fallas += 1
            continue
        if norm(req["cita"]) not in norm(reg["texto"]):
            print(f"FALLA  {req['id']}: la cita no esta en {req['norma_id']} art. {req['articulo']}")
            print(f"       buscado: {req['cita'][:90]}")
            fallas += 1
            continue
        pag = reg.get("pagina_impresa") or reg["pagina"]
        if req.get("pagina_impresa") != pag:
            if "--write" in sys.argv:
                req["pagina_impresa"] = pag
            print(f"aviso  {req['id']}: pagina {req.get('pagina_impresa')} -> {pag}")
        print(f"OK     {req['id']}  {req['norma']} art. {req['articulo']}  pag. {pag}")

    for p in ficha["pendientes"]:
        print(f"pend.  {p['id']}  {p['requisito']}  [{p['estado']}]")

    if "--write" in sys.argv:
        with open(FICHA, "w", encoding="utf-8") as f:
            json.dump(ficha, f, ensure_ascii=False, indent=1)
        print("ficha actualizada")

    print()
    print(f"{len(ficha['requisitos']) - fallas}/{len(ficha['requisitos'])} filas verificadas")
    return 1 if fallas else 0


if __name__ == "__main__":
    raise SystemExit(main())