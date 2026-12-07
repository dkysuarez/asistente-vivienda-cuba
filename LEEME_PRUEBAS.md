# Cómo probar con el modelo real y comprobar que las valoraciones se guardan

Copia estos archivos en tu proyecto: src/evaluar_validacion.py y src/exportar_csv.py.

## 1. Las 25 preguntas de validación con el modelo real
    python src/evaluar_validacion.py
Necesita GROQ_API_KEY en el .env. Genera eval/runs/validacion_FECHA.md (para leer, con una línea de veredicto en blanco por pregunta) y un .json.
Imprime al final "citas que no existen en la norma": debe ser 0. Si no lo es, es el primer error que hay que mirar.
Para probar solo algunas: python src/evaluar_validacion.py --ids V01,V02

## 2. Las 25 de seguridad (ya existe en tu answer.py)
    python src/answer.py --seguridad --no-cache
Guarda eval/runs/seguridad_FECHA.json con la respuesta completa de cada caso; el criterio de cada una está en el archivo.

## 3. Probar el chat a mano
Abre PREGUNTAS_PARA_CHAT.md y pega las preguntas en la página.

## 4. Probar que una valoración se guarda y leerla después
a) Arranca el servidor con ADMIN_CODE en el .env (por ejemplo ADMIN_CODE=mi-clave-admin) y entra a la página.
b) Haz una pregunta, pulsa "Es incorrecta" o "Le falta algo", escribe un comentario y "Guardar valoración". Debe salir "Valoración guardada".
c) Descarga el CSV:
       python src/exportar_csv.py http://127.0.0.1:8000 mi-clave-admin valoraciones.csv
   Ábrelo con Excel: cada fila es una pregunta con su respuesta, el veredicto, el comentario y el nombre del revisor.
d) Prueba de reinicio: cierra el servidor (Ctrl+C), vuélvelo a arrancar y descarga otra vez. La valoración debe seguir ahí.
   (Ya lo comprobé yo en mi entorno con un corte brusco del servidor: se conservó.)
e) Envíame el CSV (o pega las filas) y reviso los comentarios contigo.
