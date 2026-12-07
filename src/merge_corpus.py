"""Fusiona el corpus original (normas de las Gacetas 86/2026 y 62/2025) con el
extra (normas de apoyo) en data/processed/articulos_todos.json.

Esquema de registro: norma_id, norma, articulo, pagina, gaceta, texto,
pagina_impresa y, opcionalmente, derogado_por (norma que deroga el articulo).
El campo derogado_por se preserva tal cual en la fusion; los articulos con
ese campo se excluyen de la busqueda (src/search.py).

Es idempotente: siempre parte de articulos_todos_original.json, deduplica por
(norma_id, articulo) y rellena el campo pagina_impresa de los registros
originales, que no lo traian.

El desplazamiento entre pagina del PDF y pagina impresa de la Gaceta se midio
leyendo el folio impreso en la cabecera de varias paginas de cada PDF:

    Gaceta 86 Ordinaria de 2026  ->  pagina_impresa = pagina + 2888
    Gaceta 62 Ordinaria de 2025  ->  pagina_impresa = pagina + 838

IMPORTANTE (Windows): los JSON se leen tolerando UTF-8 y, si el archivo quedo
guardado en cp1252 (Windows en espanol), se reintenta con cp1252. La salida se
escribe siempre en UTF-8.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "processed"
ORIG = D / "articulos_todos_original.json"
EXTRA = D / "articulos_extra.json"
CODIGO_CIVIL = D / "articulos_codigo_civil.json"
DECRETO_308 = D / "articulos_decreto-308.json"
CODIGO_PROCESOS = D / "articulos_codigo-procesos-2021.json"
CODIGO_PENAL = D / "articulos_codigo-penal-2022.json"
CODIGO_FAMILIAS = D / "articulos_codigo-familias-2022.json"
TARIFAS = D / "articulos_tarifas.json"
ARANCELES = D / "articulos_aranceles.json"
OUT = D / "articulos_todos.json"

OFFSET = {
    "GOC-2026-O86": 2888,
    "GOC-2025-O62": 838,
}


def offset_de(gaceta: str):
    for clave, off in OFFSET.items():
        if gaceta and gaceta.startswith(clave):
            return off
    return None


def _carga(ruta: Path):
    """Lee JSON tolerando UTF-8 y, si falla, cp1252 (archivos viejos de Windows)."""
    raw = ruta.read_bytes()
    try:
        return json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return json.loads(raw.decode("cp1252"))


def main():
    if not ORIG.exists():
        raise SystemExit(f"falta {ORIG}: es la copia de seguridad del corpus original")
    base = _carga(ORIG)
    extra = _carga(EXTRA)
    codigo_civil = _carga(CODIGO_CIVIL) if CODIGO_CIVIL.exists() else []
    decreto_308 = _carga(DECRETO_308) if DECRETO_308.exists() else []
    codigo_procesos = _carga(CODIGO_PROCESOS) if CODIGO_PROCESOS.exists() else []
    codigo_penal = _carga(CODIGO_PENAL) if CODIGO_PENAL.exists() else []
    codigo_familias = _carga(CODIGO_FAMILIAS) if CODIGO_FAMILIAS.exists() else []
    tarifas = _carga(TARIFAS) if TARIFAS.exists() else []
    aranceles = _carga(ARANCELES) if ARANCELES.exists() else []
    tarifas = tarifas + aranceles
    extra = extra + codigo_civil + decreto_308 + codigo_procesos + codigo_penal + codigo_familias

    rellenados = 0
    for r in base:
        if r.get("pagina_impresa") is None:
            off = offset_de(r.get("gaceta", ""))
            if off is not None:
                r["pagina_impresa"] = r["pagina"] + off
                rellenados += 1

    reemplazadas = {r["norma_id"] for r in tarifas}
    if reemplazadas:
        base = [r for r in base if r["norma_id"] not in reemplazadas]
        extra = [r for r in extra if r["norma_id"] not in reemplazadas]

    vistos = {(r["norma_id"], str(r["articulo"])) for r in base}
    add = [r for r in extra if (r["norma_id"], str(r["articulo"])) not in vistos]
    vistos |= {(r["norma_id"], str(r["articulo"])) for r in add}
    add += [r for r in tarifas if (r["norma_id"], str(r["articulo"])) not in vistos]
    out = base + add

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    normas = {}
    for r in out:
        normas[r["norma_id"]] = normas.get(r["norma_id"], 0) + 1
    print(f"original {len(base)} + extra {len(add)} = {len(out)} registros")
    if aranceles:
        print(f"  (incluye {len(aranceles)} registros de la capa tributaria)")
    print(f"pagina_impresa rellenada en {rellenados} registros originales")
    for k in sorted(normas):
        print(f"  {k}: {normas[k]}")
    sin_pag = sum(1 for r in out if not r.get("pagina_impresa"))
    print(f"registros sin pagina_impresa: {sin_pag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())