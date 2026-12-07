# Versión 2: respuestas en lenguaje llano + interfaz React

## Cómo instalarla (E:\asistente-legal-cuba)
1. Copie, sustituyendo: `src/search.py`, `src/answer.py`, `src/test_verificacion.py`, `src/test_web.py`, `data/catalogos/catalogo_sinonimos.csv`, `app/main.py`.
2. Copie la carpeta `app/dist` (la interfaz ya compilada). Borre de `app/` los viejos `index.html`, `app.js` y `app.css`.
3. Copie `eval/preguntas_frecuentes_50.json`. Tiene solo las preguntas; las respuestas de Gemini no se usan.
4. No toque su `src/llm.py`, su `.env` ni su `data/processed/articulos_todos.json` (el corpus ampliado).
5. Arranque igual que antes: `uvicorn app.main:app --host 127.0.0.1 --port 8000`
6. Pruebas: `python src/test_verificacion.py` y `python src/test_web.py` (esta última necesita `app/dist`).

`app/web` es el código fuente de la interfaz. Solo hace falta si quiere cambiarla: `cd app/web`, `npm install`, `npm run build` (reconstruye `app/dist`).

## Qué cambió
- Respuesta corta dirigida a "usted", puntos como "Según la Ley 187, usted puede…" y fuentes numeradas desplegables. Ya no existe "Pasos que marca la norma".
- La respuesta corta también se verifica: sus cifras y normas deben aparecer en las citas que pasaron la comprobación; si no, se descarta.
- Regla nueva: una pregunta de sí o no que los fragmentos no contestan expresamente no se responde ni sí ni no.
- Catálogo: 40 filas nuevas con el lenguaje de la gente. Todos los artículos se comprobaron contra el corpus.
- `search.py` conoce ahora todas las normas del corpus ampliado (Ley 113, Ley 145, Decreto 68, Res. 174, 493, 15, 16, 18, 59, DL 51 y 130).
- Servidor: sirve la interfaz React, acepta hasta 2 mensajes previos para repreguntas de contexto y añade `font-src 'self'` a la CSP.
