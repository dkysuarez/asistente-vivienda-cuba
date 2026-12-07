"""Capa de acceso al LLM con cache en disco y fallback entre proveedores.

Cache:
  - Clave = hash de (mensajes, modelo_primario). Cambiar el prompt o el modelo invalida.
  - Ubicacion: data/cache/llm/<clave>.json
  - Desactivar con LLM_CACHE=0 o --no-cache.

Proveedores:
  - groq   (defecto, modelo GROQ_MODEL o --modelo)
  - gemini (fallback, modelo GEMINI_MODEL)
  - Orden configurable con LLM_PROVIDER: "auto" (defecto), "groq", "gemini".

Comportamiento:
  - Carga ROOT/.env al importar (UTF-8 con/sin BOM, UTF-16 con/sin BOM, latin-1).
  - Si GROQ_API_KEY falta, se salta Groq.
  - Si GEMINI_API_KEY falta, se salta Gemini.
  - Si ambos faltan, error claro.
  - Si Groq da 429, reintenta una vez a los 5s antes de pasar a Gemini.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache" / "llm"

GROQ_BASE = "https://api.groq.com/openai/v1"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELO_GROQ = "llama-3.3-70b-versatile"
MODELO_GEMINI = "gemini-2.0-flash"
TIMEOUT = 60


def _cargar_env():
    """Lee ROOT/.env detectando UTF-8 (con o sin BOM), UTF-16 (con o sin BOM) y latin-1.
    Si el archivo está guardado en UTF-16 sin BOM (típico de PowerShell), lo detecta por los bytes nulos."""
    f = ROOT / ".env"
    if not f.exists():
        return
    raw = f.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        texto = raw.decode("utf-16")
    elif b"\x00" in raw[:200]:
        try:
            texto = raw.decode("utf-16-le")
        except UnicodeDecodeError:
            texto = raw.decode("utf-16-be")
    else:
        try:
            texto = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = raw.decode("latin-1")
    texto = texto.replace("\x00", "")
    for line in texto.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = re.sub(r"^export\s+", "", k.strip()).strip()
        v = v.strip().strip('"').strip("'").strip()
        if k and v and not os.environ.get(k):
            os.environ[k] = v


def _cfg(nombre, defecto=""):
    return (os.environ.get(nombre) or defecto).strip()


def _cache_activo():
    return _cfg("LLM_CACHE", "1") not in ("0", "false", "no")


def _proveedor_cfg():
    return _cfg("LLM_PROVIDER", "auto").lower()


def _clave(mensajes, modelo):
    payload = json.dumps({"m": mensajes, "modelo": modelo}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


def _leer(clave):
    ruta = CACHE_DIR / f"{clave}.json"
    if not ruta.exists():
        return None
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return None


def _escribir(clave, datos):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (CACHE_DIR / f"{clave}.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def _modelo_cache(modelo_arg):
    if _proveedor_cfg() == "gemini":
        return modelo_arg or _cfg("GEMINI_MODEL", MODELO_GEMINI)
    return modelo_arg or _cfg("GROQ_MODEL") or _cfg("GROQ_MODEL_PLANNER", MODELO_GROQ)


# ---------------- Groq ----------------
def _groq(mensajes, modelo):
    clave = _cfg("GROQ_API_KEY")
    if not clave:
        raise RuntimeError("GROQ_API_KEY vacía")
    razona = modelo.startswith("openai/gpt-oss")
    cuerpo = {"model": modelo, "messages": mensajes, "temperature": 0.1,
              "max_completion_tokens": 6000 if razona else 1800,
              "response_format": {"type": "json_object"}}
    if razona:
        cuerpo["reasoning_effort"] = "low"
    base = _cfg("GROQ_BASE_URL", GROQ_BASE).rstrip("/")
    req = urllib.request.Request(base + "/chat/completions",
                                 data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"Authorization": f"Bearer {clave}",
                                          "Content-Type": "application/json",
                                          "User-Agent": "asistente-legal-cuba/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            datos = json.loads(r.read().decode("utf-8"))
        contenido = (datos["choices"][0]["message"].get("content") or "").strip()
        if not contenido:
            raise RuntimeError("Groq devolvió respuesta vacía")
        return contenido
    except urllib.error.HTTPError as e:
        cuerpo_err = e.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Groq {e.code}: {cuerpo_err}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Groq sin conexión: {e.reason}") from e


def _groq_con_reintento(mensajes, modelo):
    try:
        return _groq(mensajes, modelo)
    except RuntimeError as e:
        if isinstance(e.__cause__, urllib.error.HTTPError) and e.__cause__.code == 429:
            time.sleep(5)
            return _groq(mensajes, modelo)
        raise


# ---------------- Gemini ----------------
def _gemini(mensajes, modelo):
    clave = _cfg("GEMINI_API_KEY")
    if not clave:
        raise RuntimeError("GEMINI_API_KEY vacía")
    sistema = ""
    partes = []
    for m in mensajes:
        if m["role"] == "system":
            sistema = m["content"]
        else:
            partes.append({"text": m["content"]})
    cuerpo = {
        "contents": [{"role": "user", "parts": partes}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 2048,
            "responseMimeType": "application/json",
        },
    }
    if sistema:
        cuerpo["systemInstruction"] = {"parts": [{"text": sistema}]}
    url = f"{GEMINI_BASE}/models/{modelo}:generateContent"
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "x-goog-api-key": clave,
                                          "User-Agent": "asistente-legal-cuba/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            datos = json.loads(r.read().decode("utf-8"))
        try:
            contenido = datos["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError):
            raise RuntimeError(f"Gemini sin texto: {json.dumps(datos)[:300]}")
        if not contenido:
            raise RuntimeError("Gemini devolvió respuesta vacía")
        return contenido
    except urllib.error.HTTPError as e:
        cuerpo_err = e.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Gemini {e.code}: {cuerpo_err}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Gemini sin conexión: {e.reason}")


# ---------------- API pública ----------------
def consultar(mensajes, modelo=None, usar_cache=None):
    """Devuelve (contenido, proveedor). Proveedor: "cache", "groq" o "gemini"."""
    _cargar_env()
    usar_cache = _cache_activo() if usar_cache is None else usar_cache
    modelo_id = _modelo_cache(modelo)
    clave = _clave(mensajes, modelo_id)
    if usar_cache:
        cache = _leer(clave)
        if cache:
            return cache["respuesta"], "cache"
    orden = _proveedor_cfg()
    if orden == "groq":
        proveedores = [("groq", _groq_con_reintento, _modelo_cache(modelo))]
    elif orden == "gemini":
        proveedores = [("gemini", _gemini, _modelo_cache(modelo))]
    else:
        proveedores = [
            ("groq", _groq_con_reintento, _modelo_cache(modelo)),
            ("gemini", _gemini, _modelo_cache(modelo)),
        ]
    errores = []
    for nombre, fn, mod in proveedores:
        try:
            contenido = fn(mensajes, mod)
            if usar_cache:
                _escribir(clave, {"respuesta": contenido, "proveedor": nombre,
                                  "modelo": mod, "fecha": time.time()})
            return contenido, nombre
        except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError, json.JSONDecodeError) as e:
            errores.append(f"{nombre}: {e}")
    raise RuntimeError("Todos los proveedores fallaron: " + " | ".join(errores))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("== Diagnóstico ==")
    print("ROOT:          ", ROOT)
    print("GROQ_API_KEY:  ", "OK" if _cfg("GROQ_API_KEY") else "FALTA")
    print("GEMINI_API_KEY:", "OK" if _cfg("GEMINI_API_KEY") else "FALTA")
    print("LLM_PROVIDER:  ", _proveedor_cfg())
    print("GROQ_MODEL:    ", _cfg("GROQ_MODEL") or "(no definido; se usará GROQ_MODEL_PLANNER)")
    print("GROQ_MODEL_PLANNER:", _cfg("GROQ_MODEL_PLANNER", "(no definido)"))
    print("GROQ_MODEL_ROUTER: ", _cfg("GROQ_MODEL_ROUTER", "(no definido)"))
    print("GEMINI_MODEL:  ", _cfg("GEMINI_MODEL", MODELO_GEMINI))
    print("LLM_CACHE:     ", "activo" if _cache_activo() else "desactivado")
    n = len(list(CACHE_DIR.glob("*.json"))) if CACHE_DIR.exists() else 0
    print(f"Entradas en caché: {n}  ({CACHE_DIR})")
    if not _cfg("GROQ_API_KEY") and not _cfg("GEMINI_API_KEY"):
        print("\n[AVISO] No hay ninguna clave configurada. Añade GROQ_API_KEY y/o GEMINI_API_KEY al .env.")
    elif not _cfg("GEMINI_API_KEY"):
        print("\n[AVISO] Sin GEMINI_API_KEY. Si Groq te da 429, no habrá fallback.")
    elif not _cfg("GROQ_API_KEY"):
        print("\n[AVISO] Sin GROQ_API_KEY. Se usará Gemini directamente.")