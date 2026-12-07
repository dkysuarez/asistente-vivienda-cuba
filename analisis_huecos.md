# Análisis de huecos de la base de conocimiento (cruce de Gemini y DeepSeek contra el corpus)

Método: cada afirmación de los dos modelos que se podía contrastar con el texto de nuestro corpus se comprobó contra ese texto. Lo que solo se puede comprobar en la Gaceta queda marcado como pendiente.

## 1. Lo que ya está en el corpus y los modelos acertaron
- Ley 187 art. 4: hasta dos viviendas, más la de descanso declarada en el título. Pérdida de la última adquirida.
- Ley 187 art. 90: pago no en efectivo; requisitos previos del vendedor.
- Ley 187 art. 139.3: el titular que pretenda ausentarse nombra representante.
- Decreto 176 art. 18.4: certificación catastral vigente cinco años.
- Ley 187 arts. 53 a 57 y Decreto 176 arts. 93 y 94: subsidio, tanteo y retracto.
- Decreto-Ley 130/2026, disposición final primera: deroga los arts. 470 y 473 del Código Civil. Gemini acertó.
- Ley 187 DF-4: nueva redacción de los arts. 44 y 203 de la Ley 113. Base imponible = precio si es igual o superior al valor catastral; en la permuta con compensación, valor catastral más compensación.
- Ley 187 art. 78 (azoteas), art. 66 (convivientes), art. 59 (nulidad), art. 49 (ruina), art. 91.3 (entidades no estatales, hasta dos viviendas) y Decreto 176 arts. 271 y 272 (zonas especiales).

## 2. Afirmaciones que NO se sostienen con el corpus
- Que la Ley 187 elimina la confiscación por emigrar (Gemini, arts. 3 y 139.3). Esos artículos no lo dicen. DeepSeek acierta al decir que es una zona ambigua.
- Impuesto de 4 % para comprador y vendedor (Gemini). No aparece en ninguna norma cargada. El texto sí fija la base imponible, pero no la tasa.
- DeepSeek dice que el Decreto-Ley 130/2026 suprimió la incapacidad para heredar "del art. 80 de la Ley General de la Vivienda". El texto cargado deroga los arts. 470 y 473 del Código Civil. No consta ese art. 80.
- DeepSeek propone cargar la Ley 7/1977 de Procedimiento Civil, Administrativo y Laboral. El propio corpus cita el Código de Procesos (Decreto 176 art. 223 remite a su art. 249), lo que indica que es la ley procesal en uso. No la cargue sin confirmar que sigue vigente.
- Gemini: Resolución V-22/2026 del MICONS en la Gaceta 44/2026. Una noticia de CiberCuba sitúa en la Gaceta 44 Ordinaria de 2026 la Resolución 10/2026 del Ministerio de Trabajo, sobre la evaluación socioeconómica para subsidios, y dice que deroga la Res. 22/2022 del MTSS. El número y el organismo que da Gemini no están confirmados. Hay que bajar la Gaceta 44 oficial.
- Gemini: "arts. 93-94 del Decreto 176" para el subsidio. Sí existen y tratan el ingreso del subsidio y el tanteo.

## 3. Detalles de numeración y nombre
- La Ley del Notariado es la Ley 175 de 2024 (aprobada el 19/12/2024, publicada en la Gaceta 62 de 07/07/2025). En el corpus se llama "ley-175-2025". Es solo la etiqueta, no afecta a las citas.
- Resolución 59/2017: hay dos, la del MFP (precios de la certificación catastral, la que tenemos cargada) y otra del Ministerio de la Construcción sobre legalización de viviendas afectadas por eventos climáticos. Conviene dejar claro el organismo en la etiqueta.

## 4. Normas que hay que cargar, por prioridad
Prioridad 1: sin ellas fallan decenas de preguntas.
1. Código Civil (Ley 59/1987). El Decreto-Ley 130/2026 ordena publicar una versión actualizada y concordada en 30 días hábiles; buscar esa versión.
2. Código de las Familias (Ley 156/2022). La Ley 187 lo cita 19 veces.
3. Código de Procesos (Ley 141/2021). Embargo, desalojo, división de copropiedad.
4. Código Penal (Ley 151/2022), art. 421 de usurpación.
5. Ley 113 del Sistema Tributario, versión actualizada y concordada. Hoy solo tenemos 50 fragmentos (partes del anexo y algunos artículos). Faltan tasas de transmisión, impuesto sobre la propiedad y sobre ingresos personales.

Prioridad 2
6. Res. 49/2021 del MINJUS, tarifas del Registro (ya figura como pendiente en el inventario).
7. Normas de subsidios y solvencia (Res. 10/2026 del MTSS si se confirma, más las del sector Vivienda).
8. Ley de Procedimiento Administrativo (la Ley 187 la cita 5 veces; comprobar vigencia).
9. Ley de Tierra Agropecuaria y Forestal (viviendas en fincas).
10. Decreto-Ley 335, citado por el Decreto-Ley 51.
11. Las instrucciones y resoluciones que cita el Decreto 176 en su art. 263.

Prioridad 3
12. Dictamen 471/2023 del Tribunal Supremo sobre usurpación (verificar en la Gaceta 17 Extraordinaria de 2023).
13. Normas de migración (régimen de "residente en el exterior" y "emigrado").
14. Régimen contravencional de urbanismo (multas por obras sin licencia).

## 5. Lagunas reales (la norma no lo regula o lo deja a la oficina)
Los dos modelos coinciden en estas:
- Arrendamiento privado de viviendas: no hay una norma general; sale del Código Civil, la Ley 187 y las normas fiscales.
- Requisitos documentales y forma de pago para extranjeros que compran (art. 89.3 dice solo que tienen derechos y obligaciones).
- Instrucciones internas de Vivienda, Notarías y Registro: no se publican de forma sistemática. El asistente debe decir "la norma remite a la oficina; no consta fuente publicada".
- Azoteas y legalización de obras: depende de regulaciones urbanísticas locales.

## 6. Cambio de diseño que sugiere DeepSeek y conviene adoptar
Preguntar la fecha del hecho (fallecimiento, compraventa, construcción, salida del país) antes de responder en herencia, ausencia y legalización, por las reglas transitorias y porque el Decreto-Ley 130 (vigor 10/09/2026) y la Ley 187 (vigor 21/10/2026) llegaron con semanas de diferencia.
