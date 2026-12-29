# Asistente de vivienda Cuba

**Un asistente que responde preguntas sobre trámites de vivienda en Cuba a partir de las normas publicadas, con la cita exacta de donde sale cada cosa.**

> «¿Puedo dividir mi casa en dos viviendas?» · «¿Cuánto cobra el notario?» · «¿Qué impuesto se paga por el desglose?»

El modelo de lenguaje **no decide por sí solo qué dice la ley**. Cada afirmación debe traer una cita textual, y el código comprueba esa cita contra la norma. Si no aparece, la afirmación se descarta antes de llegar al usuario. Los plazos y los montos también se comprueban.

> **Aviso:** es un prototipo en revisión. Ofrece orientación basada en las normas cargadas, puede equivocarse y no es asesoría legal.

## Cómo funciona

1. **Búsqueda.** Encuentra los artículos relevantes con BM25 y un catálogo de sinónimos, que conecta palabras de la calle («desglose de mi casa») con los términos de la norma.
2. **Respuesta.** El modelo recibe solo esos fragmentos y debe contestar en un formato fijo, con una cita literal por afirmación. Usa Groq y pasa a Gemini si Groq falla.
3. **Verificación.** El código compara cada cita y cada cifra con el texto recuperado, y descarta las normas inventadas, las citas alteradas y los plazos sin respaldo.
4. **Resultado.** El usuario ve la respuesta con la norma, el artículo, la página y la Gaceta Oficial de cada cita.

## Normas incluidas

El corpus reúne 24 normas, divididas en 4 483 registros (artículos, anexos y filas de tarifas). Entre ellas:

- Ley 187 de la Vivienda y los Decretos 176, 177 y 178 de 2026
- Ley 175 del Notariado, con su reglamento, plazos y tarifas
- Ley 145 de ordenamiento territorial y su reglamento
- Resoluciones de catastro y regulaciones urbanísticas
- Impuesto sobre Documentos (Ley 113)
- Código Civil, Código de las Familias y Código de Procesos

El inventario de fuentes, con la vigencia y el estado de carga de cada una, está en `data/catalogos/inventario_fuentes.csv`. La evolución del corpus está en [CHANGELOG.md](CHANGELOG.md).

## Probarlo en tu computadora

Necesitas Python 3.12. La interfaz ya viene compilada, así que no hace falta Node.js.

```bash
git clone https://github.com/dkysuarez/asistente-vivienda-cuba.git
cd asistente-vivienda-cuba
python -m venv .venv
source .venv/bin/activate      # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Crea un archivo `.env` en la raíz:

```
ACCESS_CODE=el_codigo_que_escribira_quien_use_la_pagina
ADMIN_CODE=otro_codigo_para_exportar_las_valoraciones
GROQ_API_KEY=tu_clave_de_groq
GEMINI_API_KEY=tu_clave_de_gemini
```

`GEMINI_API_KEY` es opcional. Para ver la página sin ninguna clave de IA, añade `ASISTENTE_MOCK=1` y las respuestas serán simuladas.

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abre `http://127.0.0.1:8000` y escribe el código de acceso.

### Desde la terminal

```bash
python src/answer.py "¿Puedo dividir mi casa en dos viviendas?"
python src/answer.py "¿Puedo dividir mi casa?" --mock    # sin red ni clave
python src/search.py "cuánto cobra el notario"           # solo la búsqueda
```

## Pruebas y evaluación

```bash
python src/test_verificacion.py    # verificador de citas: 23 pruebas
python src/test_web.py             # servidor, límites y permisos: 36 pruebas
python src/search.py --eval        # calidad de la búsqueda
```

Ninguna necesita red ni clave. En la evaluación de búsqueda actual, el 81 % de los artículos esperados aparece entre los 10 primeros resultados (34 de 42). La carpeta `eval/` tiene además preguntas de validación, de seguridad y frecuentes.

## Privacidad y seguridad

- La página exige un código de acceso, limita las consultas y bloquea la IP tras varios códigos erróneos.
- Las preguntas y valoraciones se guardan en SQLite para revisarlas.
- La pregunta, o la voz si se dicta, se envía a servicios externos de IA. No escribas carné, dirección ni teléfono.

## Estructura

```
app/          Servidor FastAPI, interfaz React (web/) y su versión compilada (dist/)
src/          Búsqueda, respuesta, verificación y extracción de las normas desde los PDF
data/         Corpus procesado, catálogo de sinónimos y fichas verificadas
eval/         Preguntas de evaluación
fuentes/      Parte de los documentos oficiales en PDF
render.yaml   Configuración para desplegarlo en Render
```

## Limitaciones

- Solo conoce las normas cargadas. No sabe de cambios posteriores ni de criterios de cada oficina.
- La búsqueda no siempre encuentra todos los artículos que importan en una pregunta.
- El código comprueba que la cita existe, no que la interpretación jurídica sea correcta. Eso lo debe revisar un especialista.

## Autor

**Ali Suárez González** · [GitHub](https://github.com/dkysuarez) · [LinkedIn](https://www.linkedin.com/in/alisuarezgonzalez)
