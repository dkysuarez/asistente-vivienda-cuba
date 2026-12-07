# Qué trae este zip (6 de diciembre de 2026)

Copia las carpetas sobre tu proyecto (src, app, data, eval) y los PDF en fuentes/. Para usarlo sin regenerar nada basta con data/processed/articulos_todos.json, que ya está limpio.

## Para regenerar el corpus desde los PDF
1. `python src/parse_codigos.py` (Decreto 308, Código Civil, Procesos, Penal, Familias; sustituye a parse_lote2.py y parse_codigo_civil.py)
2. `python src/parse_tarifas.py` (Resoluciones 332 y 333)
3. `python src/parse_aranceles.py` (Ley 113 y Resolución 59/2017; sin cambios de lógica)
4. `python src/merge_corpus.py`
5. `python src/verifica_ficha.py` debe dar 28/28.
Si parse_codigos.py devuelve huecos distintos de los esperados (solo el art. 52 del Civil), no uses el corpus sin revisarlos.

## Errores de Kilo Code corregidos
- Fragmentos con número de artículo ajeno: el parser antiguo abría un artículo en cada mención "Artículo N", también en las citas internas. Ahora un artículo solo empieza en una línea "Artículo N." y con numeración creciente. Desaparecen las 184 claves duplicadas.
- Cortes de palabra con guion y espacios sueltos del Decreto 308 ("refe-ridos", "Trib utaria"): reparados con el vocabulario del corpus; quedan 0.
- Tarifas de la Resolución 333: las 17 filas con cifras pegadas ("175.002500.00500.00") se rehicieron alineando cada importe con su línea del PDF. La fila 15, por ejemplo, queda "a) Para personas naturales — 175.00; b) Para personas jurídicas — 2 500.00; c) ... — 500.00".
- Anexo III de la Resolución 332: ya no arrastra el comienzo de la Resolución 333.
- Código Civil: las notas "MODIFICADO por..." y "NOTA." van al campo modificado_por, no al texto del artículo. Derogados marcados: arts. 60, 470 y 473, y los bloques 448-465 y 542-544 (antes parecían "faltantes" y en realidad están derogados en la edición actualizada). El art. 52 no aparece en este PDF.
- Código de Procesos: se carga desde la Gaceta O138 (Ley 141/2021, 655 artículos). Antes se había cargado el proyecto de septiembre de 2021.
- catalogo_sinonimos.csv: una referencia rota ("Decreto-Ley 51 art. 9") corregida; las 255 referencias del catálogo existen en el corpus y ninguna apunta a un artículo derogado.
- inventario_fuentes.csv: estados actualizados (estaban como PENDIENTE normas que ya estaban cargadas) y filas nuevas para las normas añadidas.

## Resultados
- Corpus: 4483 registros, 24 normas, 0 claves duplicadas, 0 cifras pegadas.
- Búsqueda (eval/preguntas_prueba.json): top-5 31/42 artículos esperados y 18/27 preguntas completas, igual que con el corpus anterior; la mejora está en la calidad de las citas, no en la recuperación.
- test_verificacion.py: 23/23. test_web.py: 36/36. verifica_ficha.py: 28/28.

## Interfaz
Interfaz nueva con tu barra lateral original. Compilar: `cd app/web && npm install && npm run build` (genera app/dist; el zip ya la trae compilada). Se quitaron las fuentes Inter y Atkinson del package.json: ahora son Geist y Source Serif 4, servidas desde el propio servidor.
El logo es tu Losa.jsx sin cambios.

## Pendiente
- Aviso de privacidad (la pregunta y el audio se envían a Groq) y HTTPS para el micrófono.
- Ley 113: solo están los artículos 215-223, el Anexo 4 y la Disposición Especial Segunda; el resto de la ley no está cargado.
- Resolución 16/2026: se carga por secciones y no numera artículos (etiquetas largas, solo cosmético).
- Art. 52 del Código Civil: falta en el PDF; compáralo con la edición que uses.
- Probar con el modelo real (eval y seguridad) y que los abogados usen los botones de valoración.
