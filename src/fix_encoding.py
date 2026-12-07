"""Convierte a UTF-8 los JSON y CSV del proyecto que quedaron guardados en
cp1252/latin-1 (típico de Windows en español cuando se usa open() sin
encoding="utf-8").

Recorre:
    data/processed/*.json
    data/fichas/*.json
    data/catalogos/*.csv
    eval/*.json
    eval/runs/*.json

Para cada archivo:
  - Intenta decodificar en UTF-8. Si funciona, no lo toca.
  - Si falla, decodifica en cp1252 (fallback latin-1) y lo reescribe en UTF-8.
  - Guarda una copia del original como <nombre>.cp1252.bak.

Uso:
    python src/fix_encoding.py            # convierte y hace backup
    python src/fix_encoding.py --dry-run  # solo informa, no escribe
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARPETAS = [
    ROOT / "data" / "processed",
    ROOT / "data" / "fichas",
    ROOT / "data" / "catalogos",
    ROOT / "eval",
    ROOT / "eval" / "runs",
]


def intenta_utf8(ruta: Path):
    raw = ruta.read_bytes()
    try:
        return raw.decode("utf-8"), None, raw
    except UnicodeDecodeError as e:
        return None, e, raw


def intenta_cp1252(raw: bytes):
    for enc in ("cp1252", "latin-1"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return None, None


def es_json(ruta: Path) -> bool:
    return ruta.suffix.lower() == ".json"


def es_csv(ruta: Path) -> bool:
    return ruta.suffix.lower() == ".csv"


def main() -> int:
    dry = "--dry-run" in sys.argv
    convertidos, ya_ok, errores = 0, 0, 0
    for carpeta in CARPETAS:
        if not carpeta.exists():
            continue
        for ruta in sorted(carpeta.rglob("*")):
            if not ruta.is_file():
                continue
            if not (es_json(ruta) or es_csv(ruta)):
                continue
            texto, err, raw = intenta_utf8(ruta)
            if err is None:
                ya_ok += 1
                continue
            texto2, enc = intenta_cp1252(raw)
            if texto2 is None:
                print(f"ERROR  {ruta.relative_to(ROOT)}: no se pudo decodificar ({err})")
                errores += 1
                continue
            print(f"CONV   {ruta.relative_to(ROOT)}: {enc} -> utf-8")
            if dry:
                convertidos += 1
                continue
            # backup y reescritura
            shutil.copy2(ruta, ruta.with_suffix(ruta.suffix + ".cp1252.bak"))
            if es_json(ruta):
                # re-serializamos para garantizar JSON válido y UTF-8
                try:
                    datos = json.loads(texto2)
                except json.JSONDecodeError as e:
                    print(f"ERROR  {ruta.relative_to(ROOT)}: JSON inválido tras decodificar ({e})")
                    errores += 1
                    continue
                with open(ruta, "w", encoding="utf-8") as f:
                    json.dump(datos, f, ensure_ascii=False, indent=1)
            else:
                with open(ruta, "w", encoding="utf-8", newline="") as f:
                    f.write(texto2)
            convertidos += 1
    print()
    print(f"archivos ya en UTF-8: {ya_ok}")
    print(f"archivos convertidos: {convertidos}")
    print(f"errores: {errores}")
    return 1 if errores else 0


if __name__ == "__main__":
    raise SystemExit(main())