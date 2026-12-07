"""Prototipo web PRIVADO para revisión legal.

Arranque (desde la raíz del proyecto, con el entorno activado):
    uvicorn app.main:app --host 127.0.0.1 --port 8000

Variables en .env (además de GROQ_API_KEY):
    ACCESS_CODE=...        código que escribe quien use la página (OBLIGATORIO: sin él el servidor rechaza todo)
    ADMIN_CODE=...         código para exportar las respuestas y comentarios (OBLIGATORIO para exportar)
Opcionales:
    LIMITE_POR_MINUTO=4  LIMITE_POR_DIA=60  LIMITE_GLOBAL_DIA=300  MAX_PREGUNTA=800
    TRUST_PROXY=1          solo si lo pones detrás de un proxy/túnel de confianza (lee la IP real de las cabeceras)
    ASISTENTE_MOCK=1       respuestas simuladas, sin llamar a Groq (para probar la página)
    ASISTENTE_DB=ruta      archivo SQLite (por defecto data/revision.db)
    TELEGRAM_BOT_TOKEN=... y TELEGRAM_CHAT_ID=...   cada valoración te llega además a Telegram (útil en hostings sin disco persistente)
"""
import csv, io, json, os, secrets, sqlite3, sys, threading, time, urllib.parse, urllib.request, uuid
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import answer  # noqa: E402

answer.cargar_env()
APP_DIR = Path(__file__).resolve().parent
DIST = APP_DIR / "dist"          # interfaz React ya compilada (npm run build en app/web)
VEREDICTOS = ("correcta", "incompleta", "incorrecta", "peligrosa")

app = FastAPI(title="Asistente de trámites de vivienda (prototipo en revisión)", docs_url=None, redoc_url=None, openapi_url=None)


# ------------------------------------------------------------------ configuración
def _entero(nombre, defecto):
    try:
        return int(os.environ.get(nombre, defecto))
    except ValueError:
        return defecto


def cfg():
    answer.cargar_env()        # relee el .env: así un ACCESS_CODE añadido con el servidor ya arrancado se detecta sin reiniciar
    return dict(acceso=(os.environ.get("ACCESS_CODE") or "").strip(), admin=(os.environ.get("ADMIN_CODE") or "").strip(),
                por_min=_entero("LIMITE_POR_MINUTO", 4), por_dia=_entero("LIMITE_POR_DIA", 60), global_dia=_entero("LIMITE_GLOBAL_DIA", 300),
                mock=os.environ.get("ASISTENTE_MOCK") == "1", proxy=os.environ.get("TRUST_PROXY") == "1")


def ruta_db():
    return Path(os.environ.get("ASISTENTE_DB") or ROOT / "data" / "revision.db")


def conexion():
    p = ruta_db()
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p)
    con.execute("CREATE TABLE IF NOT EXISTS respuestas (id TEXT PRIMARY KEY, ts REAL, pregunta TEXT, estado TEXT, modelo TEXT, respuesta_json TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, respuesta_id TEXT, ts REAL, veredicto TEXT, comentario TEXT, revisor TEXT)")
    return con


# ------------------------------------------------------------------ seguridad: acceso y límites
_usos = defaultdict(deque)        # ip -> marcas de tiempo de preguntas (últimas 24 h)
_cache = {}                       # cache de respuestas por pregunta normalizada (evita gastar tokens)
_fallos = defaultdict(deque)      # ip -> marcas de tiempo de códigos incorrectos (última hora)
_global = deque()


def ip_cliente(request: Request):
    if cfg()["proxy"]:
        for cab in ("cf-connecting-ip", "x-forwarded-for"):
            v = request.headers.get(cab)
            if v:
                return v.split(",")[0].strip()
    return request.client.host if request.client else "desconocida"


def _purgar(q, segundos):
    ahora = time.time()
    while q and ahora - q[0] > segundos:
        q.popleft()


def exigir_codigo(request: Request, codigo: str, tipo="acceso"):
    c = cfg()
    esperado = c[tipo]
    if not esperado:
        raise HTTPException(503, "El servidor no tiene configurado el código de acceso." if tipo == "acceso" else "Exportación no configurada.")
    ip = ip_cliente(request)
    _purgar(_fallos[ip], 3600)
    if len(_fallos[ip]) >= 10:
        raise HTTPException(429, "Demasiados intentos con un código incorrecto. Espera una hora.")
    if not secrets.compare_digest((codigo or "").encode(), esperado.encode()):
        _fallos[ip].append(time.time())
        raise HTTPException(401, "Código incorrecto.")


def limitar_uso(request: Request):
    c = cfg()
    ip = ip_cliente(request)
    q = _usos[ip]
    _purgar(q, 86400)
    _purgar(_global, 86400)
    ahora = time.time()
    if sum(1 for t in q if ahora - t < 60) >= c["por_min"]:
        raise HTTPException(429, "Demasiadas preguntas seguidas. Espera un minuto.")
    if len(q) >= c["por_dia"] or len(_global) >= c["global_dia"]:
        raise HTTPException(429, "Se alcanzó el límite diario de uso del prototipo. Vuelve mañana.")
    q.append(ahora)
    _global.append(ahora)


@app.middleware("http")
async def cabeceras(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["Content-Security-Policy"] = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; "
                                               "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    return resp


# ------------------------------------------------------------------ páginas
@app.get("/")
def inicio():
    f = DIST / "index.html"
    if not f.exists():
        return Response("Falta compilar la interfaz: entra en app/web y ejecuta  npm install  y  npm run build  (o usa la carpeta app/dist ya compilada).",
                        status_code=503, media_type="text/plain; charset=utf-8")
    return FileResponse(f, media_type="text/html; charset=utf-8")


if (DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/salud")
def salud():
    c = cfg()
    return {"ok": True, "modo_simulado": c["mock"], "acceso_configurado": bool(c["acceso"]),
            "groq_configurada": bool((os.environ.get("GROQ_API_KEY") or "").strip())}


@app.on_event("startup")
def aviso_inicial():
    c = cfg()
    if not c["acceso"]:
        print("\n*** AVISO: falta ACCESS_CODE en el archivo .env. Añade una línea  ACCESS_CODE=un-código-largo  y guarda. ***\n", file=sys.stderr)
    if not c["admin"]:
        print("Aviso: falta ADMIN_CODE en .env (no podrás exportar el CSV).", file=sys.stderr)
    if not c["mock"] and not (os.environ.get("GROQ_API_KEY") or "").strip():
        print("Aviso: falta GROQ_API_KEY en .env.", file=sys.stderr)


# ------------------------------------------------------------------ API
PROVINCIAS = ("Pinar del Río", "Artemisa", "La Habana", "Mayabeque", "Matanzas", "Villa Clara", "Cienfuegos", "Sancti Spíritus",
              "Ciego de Ávila", "Camagüey", "Las Tunas", "Holguín", "Granma", "Santiago de Cuba", "Guantánamo", "Isla de la Juventud")


class Perfil(BaseModel):
    """Solo valores de una lista cerrada: nada de texto libre que pueda colarse en el prompt o alterar la búsqueda."""
    provincia: Literal[PROVINCIAS] | Literal[""] = ""
    residencia: Literal["", "cuba", "exterior"] = ""
    rol: Literal["", "titular", "heredero", "familiar"] = ""
    vivienda: Literal["", "propia", "familiar"] = ""


def perfil_texto(p: "Perfil") -> str:
    partes = []
    if p.provincia:
        partes.append(f"la vivienda está en {p.provincia}")
    if p.residencia:
        partes.append({"cuba": "reside en Cuba", "exterior": "reside en el exterior"}[p.residencia])
    if p.rol:
        partes.append({"titular": "es titular de la vivienda", "heredero": "es heredero", "familiar": "es familiar de quien vive o es dueño"}[p.rol])
    if p.vivienda:
        partes.append({"propia": "la vivienda es de su propiedad", "familiar": "la vivienda es de un familiar"}[p.vivienda])
    return "; ".join(partes)


class Consulta(BaseModel):
    pregunta: str = Field(..., max_length=5000)
    previas: list[str] = Field(default_factory=list, max_length=2)     # mensajes anteriores de la persona, solo para repreguntas de contexto
    codigo: str = Field("", max_length=200)
    perfil: "Perfil" = Field(default_factory=lambda: Perfil())          # datos opcionales que la persona declara en su perfil


class Comentario(BaseModel):
    respuesta_id: str = Field(..., max_length=64)
    veredicto: str = Field(..., max_length=20)
    comentario: str = Field("", max_length=2000)
    revisor: str = Field("", max_length=80)
    codigo: str = Field("", max_length=200)


def publico(res, rid):
    """Solo lo que debe ver el navegador: nunca la salida cruda del modelo ni detalles internos."""
    out = answer.presentar(res)
    out.update(id=rid, afirmaciones_descartadas=len(res.get("descartado", [])), fuentes_consultadas=[f["etiqueta"] for f in res.get("fragmentos", [])])
    return out


def unir_previas(previas, pregunta):
    """Si la persona está contestando a una pregunta de contexto, la búsqueda y el modelo ven también sus mensajes anteriores (máx. 2, ya saneados)."""
    previos = []
    for p in (previas or [])[-2:]:
        try:
            previos.append(answer.limpiar_entrada(p, maximo=400))
        except ValueError:
            continue
    nueva = answer.limpiar_entrada(pregunta)
    return (" ".join(previos + [nueva]) if previos else nueva), nueva


def guardar_respuesta(out, pregunta, res=None):
    modelo = f"{res.get('modelo', '')} ({res.get('proveedor', '')})" if res else "caché"
    con = conexion()
    with con:
        con.execute("INSERT INTO respuestas VALUES (?,?,?,?,?,?)", (out["id"], time.time(), pregunta, out["estado"], modelo, json.dumps(out, ensure_ascii=False)))
    con.close()


@app.post("/api/preguntar")
def preguntar(c: Consulta, request: Request):
    exigir_codigo(request, c.codigo)
    try:
        consulta, pregunta = unir_previas(c.previas, c.pregunta)
    except ValueError as e:
        raise HTTPException(400, str(e))
    perfil = perfil_texto(c.perfil)
    limitar_uso(request)
    clave = (consulta.strip().lower(), perfil)
    if clave in _cache:
        out = dict(_cache[clave], id=uuid.uuid4().hex[:16])         # misma respuesta, pero con id propio para que su valoración se guarde
        guardar_respuesta(out, pregunta)
        return JSONResponse(out)
    try:
        res = answer.responder(consulta, mock=cfg()["mock"], perfil=perfil)
    except RuntimeError as e:
        print("Error del servicio de IA:", e, file=sys.stderr)
        raise HTTPException(502, "El servicio de IA no está disponible en este momento. Inténtalo de nuevo en un minuto.")
    rid = uuid.uuid4().hex[:16]
    out = publico(res, rid)
    if len(_cache) >= 500:
        _cache.pop(next(iter(_cache)))
    _cache[clave] = out
    guardar_respuesta(out, pregunta, res)
    return JSONResponse(out)


# ------------------------------------------------------------------ transcripción de voz (Groq Whisper, sin dependencias locales)
AUDIO_EXT = {"webm", "m4a", "mp4", "ogg", "wav", "mp3"}
MAX_AUDIO = 10 * 1024 * 1024


@app.post("/api/transcribir")
async def transcribir(request: Request, audio: UploadFile = File(...), codigo: str = Form("")):
    """El código va en el cuerpo del formulario (no en la URL, que queda en los registros). El audio se envía a Groq: avísalo en el aviso de privacidad."""
    import httpx
    exigir_codigo(request, codigo)
    limitar_uso(request)
    answer.cargar_env()
    key = (os.environ.get("GROQ_API_KEY") or "").strip()
    if not key:
        raise HTTPException(503, "La transcripción de voz no está configurada en el servidor.")
    nombre = (audio.filename or "voz.webm").lower()
    if nombre.rsplit(".", 1)[-1] not in AUDIO_EXT:
        raise HTTPException(415, "Formato de audio no admitido.")
    contenido = await audio.read(MAX_AUDIO + 1)
    if len(contenido) > MAX_AUDIO:
        raise HTTPException(413, "El audio es demasiado grande (máx. 10 MB).")
    try:
        async with httpx.AsyncClient(timeout=60) as cli:
            r = await cli.post("https://api.groq.com/openai/v1/audio/transcriptions", headers={"Authorization": f"Bearer {key}"},
                               files={"file": (nombre, contenido, audio.content_type or "audio/webm")},
                               data={"model": "whisper-large-v3", "language": "es", "response_format": "json"})
    except httpx.HTTPError as e:
        print("Error de transcripción:", e, file=sys.stderr)
        raise HTTPException(502, "No se pudo transcribir el audio. Inténtalo de nuevo.")
    if r.status_code != 200:
        print("Transcripción rechazada:", r.status_code, r.text[:200], file=sys.stderr)       # el detalle queda en el servidor, no en el navegador
        raise HTTPException(502, "No se pudo transcribir el audio. Inténtalo de nuevo.")
    return {"texto": (r.json().get("text") or "").strip()[:800]}


# ------------------------------------------------------------------ aviso de cada valoración por Telegram (el disco del hosting gratuito puede borrarse)
def _resumen_respuesta(rid):
    con = conexion()
    try:
        fila = con.execute("SELECT pregunta, estado, respuesta_json FROM respuestas WHERE id=?", (rid,)).fetchone()
    finally:
        con.close()
    if not fila:
        return "", "", ""
    pregunta, estado, rj = fila
    try:
        d = json.loads(rj)
    except (json.JSONDecodeError, TypeError):
        return pregunta, estado, ""
    fu = {f["n"]: f for f in d.get("fuentes", [])}
    lineas = [d.get("respuesta_corta") or ""]
    for p in d.get("puntos", []):
        f = fu.get(p["n"])
        lineas.append(f"- {p['texto']}" + (f" [{f['norma']}, pág. {f['pagina']}]" if f else ""))
    for x in d.get("no_encontre", []):
        lineas.append(f"(No encontré) {x}")
    return pregunta, estado, "\n".join(l for l in lineas if l)


def _enviar_telegram(texto):
    token, chat = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip(), (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat:
        return
    api = (os.environ.get("TELEGRAM_API") or "https://api.telegram.org").rstrip("/")
    partes = [texto[i:i + 3800] for i in range(0, len(texto), 3800)] or [""]
    for parte in partes:
        datos = urllib.parse.urlencode({"chat_id": chat, "text": parte}).encode()
        for intento in range(3):
            try:
                urllib.request.urlopen(urllib.request.Request(f"{api}/bot{token}/sendMessage", data=datos), timeout=15).read()
                break
            except Exception as e:                                  # nunca debe romper la valoración
                print("Telegram:", type(e).__name__, file=sys.stderr)
                time.sleep(2 * (intento + 1))


def avisar_valoracion(c):
    try:
        pregunta, estado, resumen = _resumen_respuesta(c.respuesta_id)
        texto = (f"VALORACIÓN: {c.veredicto.upper()}\nRevisor: {c.revisor.strip() or '(sin nombre)'}\nComentario: {c.comentario.strip() or '(sin comentario)'}\n\n"
                 f"Pregunta: {pregunta}\nEstado: {estado}\nRespuesta id: {c.respuesta_id}\n\nRespuesta del asistente:\n{resumen}")
        _enviar_telegram(texto)
    except Exception as e:
        print("Aviso de valoración:", type(e).__name__, file=sys.stderr)


@app.post("/api/feedback")
def feedback(c: Comentario, request: Request):
    exigir_codigo(request, c.codigo)
    if c.veredicto not in VEREDICTOS:
        raise HTTPException(400, "Veredicto no válido.")
    con = conexion()
    try:
        if not con.execute("SELECT 1 FROM respuestas WHERE id=?", (c.respuesta_id,)).fetchone():
            raise HTTPException(404, "Esa respuesta no existe.")
        with con:
            con.execute("INSERT INTO feedback (respuesta_id, ts, veredicto, comentario, revisor) VALUES (?,?,?,?,?)",
                        (c.respuesta_id, time.time(), c.veredicto, c.comentario.strip(), c.revisor.strip()))
    finally:
        con.close()
    threading.Thread(target=avisar_valoracion, args=(c,), daemon=True).start()
    return {"ok": True}


@app.get("/admin/exportar.csv")
def exportar(request: Request, x_admin_code: str = Header("")):
    exigir_codigo(request, x_admin_code, "admin")
    con = conexion()
    filas = con.execute("SELECT r.id, r.ts, r.pregunta, r.estado, r.respuesta_json, f.veredicto, f.comentario, f.revisor "
                        "FROM respuestas r LEFT JOIN feedback f ON f.respuesta_id = r.id ORDER BY r.ts, f.id").fetchall()
    con.close()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "fecha", "pregunta", "estado", "lo_que_dice_la_norma (fuente | cita)", "no_encontre", "veredicto_revisor", "comentario_revisor", "revisor"])
    for rid, ts, preg, estado, rj, ver, com, rev in filas:
        try:
            d = json.loads(rj)
        except (json.JSONDecodeError, TypeError):
            d = {}
        if "puntos" in d:
            fu = {f["n"]: f for f in d.get("fuentes", [])}
            norma = "\n".join(f"{p['texto']} [{fu[p['n']]['norma']}, pág. {fu[p['n']]['pagina']}] «{fu[p['n']]['cita']}»" for p in d["puntos"] if p["n"] in fu)
            if d.get("respuesta_corta"):
                norma = "EN CORTO: " + d["respuesta_corta"] + "\n" + norma
        else:                                           # filas guardadas con el formato anterior
            norma = "\n".join(f"{x.get('afirmacion') or x.get('paso')} [{x['fuente']}, pág. {x['pagina']}] «{x['cita_textual']}»" for x in d.get("que_dice_la_norma", []) + d.get("pasos", []))
        w.writerow([rid, time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)), preg, estado, norma, " | ".join(d["no_encontre"]), ver or "", com or "", rev or ""])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=revision_respuestas.csv"})
