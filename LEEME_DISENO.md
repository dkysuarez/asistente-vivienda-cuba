# Rediseño (6 dic 2026, v6)

Solo cambia la interfaz; el servidor y el corpus siguen igual. Tu barra lateral no se ha tocado.

Copia `app/web/src/` y `app/dist/` sobre tu proyecto (o copia solo `app/web/src/` y compila con `cd app/web && npm run build`).

Qué cambió:
- Cada respuesta es una hoja blanca sobre la mesa gris-verdosa, con un friso de losas hidráulicas arriba (el dibujo de tu Losa). Los límites los marcan las superficies y los bloques con fondo, no los bordes.
- Cuerpo de la hoja: sello de citas comprobadas, la respuesta en serif, "Lo que dice la norma" en un bloque con filas separadas, pasos numerados en bloques, "Para avanzar" en azul y "Lo que no pude confirmar" en ámbar.
- Pie de la hoja (fondo más oscuro): fuentes, copiar/escuchar/imprimir y la valoración como un selector segmentado de una sola pieza.
- La pregunta del usuario es un globo verde alineado a la derecha; las preguntas relacionadas salen debajo de la hoja.
- Bienvenida: tarjeta con friso grande, cuadro de escribir flotante, temas como botones y preguntas frecuentes en dos columnas.
- Botón de enviar nuevo: rayo ámbar sobre verde, con una pequeña inclinación al pasar el cursor.
- Modo oscuro y móvil revisados. Las tarjetas y los botones usan sombras suaves en lugar de bordes.

Archivos: styles.css (casi todo), Respuesta.jsx, Bienvenida.jsx, Compositor.jsx, icons.jsx (iconos Rayo y Book).
