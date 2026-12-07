# Corpus v5 — la capa tributaria del coste (impuesto sobre documentos)

Fecha: 3 de diciembre de 2026

## Qué cambió respecto de la v4

Se cerró el hueco del "arancel registral". La búsqueda en el corpus y en las fuentes oficiales dio este resultado: **no existe un arancel de inscripción separado**. Lo que se paga al inscribir una división es el Impuesto sobre Documentos que regula la Ley 113 en su Anexo 4, y el artículo 215 impide al registro admitir el documento sin ese pago acreditado.

Lo que se incorporó al corpus:

- **Ley 113 "Del Sistema Tributario"**, versión actualizada publicada en la Gaceta Extraordinaria 1 de 2026 (GOC-2026-ES1): artículos 215 a 223 del Título VI (Impuesto sobre Documentos), el Anexo 4 completo con sus 40 numerales y las cuantías de cada grupo, y la Disposición Especial Segunda que define quién es Grupo 1 y quién Grupo 2.
- **Resolución 59/2017 del Ministerio de Finanzas y Precios**: precios de la certificación catastral (50,00 CUP el inmueble urbano; 160,00 hasta 26,84 ha en zona rural). Es la resolución a la que remite el artículo 16 de la Resolución 15/2026.

Las cifras que importan para el desglose:

| Concepto | Grupo 1 | Grupo 2 |
|---|---|---|
| Desgloses de viviendas (Anexo 4, numeral 10) | 10,00 | 250,00 |
| Matrices de escrituras o actos notariales (numeral 5.a) | 5,00 | 125,00 |
| Certificación del Registro de la Propiedad (numeral 34) | 10,00 | 250,00 |
| Notas simples informativas y certificaciones negativas | 5,00 | 125,00 |

Grupo 1 son las personas naturales residentes permanentes en Cuba y las jurídicas cubanas; Grupo 2, los no residentes permanentes y las sucursales de personas jurídicas extranjeras. La columna de Grupo 2 es 25 veces la de Grupo 1.

Coste típico de una división pedida por un residente, sin otros actos: **315,00 CUP** = 300,00 de tarifa notarial (Res. 333/2025, fila 14) + 10,00 del impuesto del desglose + 5,00 de la matriz. La certificación catastral, si se pide, suma 50,00 más su impuesto.

## Estado del corpus

| norma_id | registros |
|---|---|
| decreto-176-2026 | 320 |
| ley-175-2025-notariado | 284 |
| res-174-2022-regulaciones-urbanisticas | 243 |
| ley-187-2026 | 214 |
| res-331-2025-reglamento-notariado | 170 |
| decreto-68-2022-reglamento-ley145 | 168 |
| ley-145-2021-ordenamiento | 124 |
| res-493-2021-registro-central | 117 |
| res-333-2025-tarifas-notariales | 97 |
| decreto-178-2026 | 94 |
| decreto-177-2026 | 79 |
| res-332-2025-plazos-notariales | 65 |
| ley-113-2026 | 50 |
| res-16-2026-valoracion-catastral | 52 |
| res-15-2026-catastro | 37 |
| res-18-2026-inotu | 34 |
| decreto-ley-51-2021 | 33 |
| decreto-ley-130-2026 | 4 |
| res-59-2017-mfp | 3 |
| **total** | **2.188** |

## Archivos nuevos

- `src/parse_aranceles.py`: parsea la Ley 113 y la Resolución 59/2017. Repara de paso dos defectos de la capa de texto del PDF oficial: la ligadura "fi" desplazada ("certifci ación") y las palabras partidas con guion ("obligacio- nes").
- `data/processed/articulos_aranceles.json`: 53 registros (50 de la Ley 113, 3 de la Res. 59/2017).
- `fuentes/ley113_tributario_ES1_2026.pdf` y `fuentes/res59_2017_mfp.pdf`.

## Ficha, catálogo y evaluación

- La ficha pasó de 22 a 28 filas: seis de coste nuevas (COS-05 a COS-10). Las 28 se verifican contra la cita literal del artículo.
- El pendiente PEN-05 ("arancel del Registro de la Propiedad") cambió de estado a **aclarado**, con la explicación de qué se paga realmente al inscribir.
- El catálogo tiene 4 filas nuevas (55 en total): impuesto del desglose, certificaciones registrales, precio de la certificación catastral y Grupo 1 contra Grupo 2.
- Se añadieron las preguntas Q44, Q45 y Q46.
- El buscador ganó una regla: cuando la consulta y la fila del catálogo comparten palabras de coste (impuesto, sellos, timbre, arancel, cuantía), esa fila pesa más. Sin eso, las filas genéricas de "escritura" y "notario" tapaban las cuantías del Anexo 4.

## Métricas

| métrica | v4 | v5 |
|---|---|---|
| registros del corpus | 2.135 | 2.188 |
| top-5 (artículos esperados hallados) | 85 % | 85 % |
| top-10 | 87 % | 88 % |
| preguntas con todos sus artículos en top-10 | 37/42 | 40/45 |
| verificador de citas | 19/19 | 19/19 |
| fichas verificadas | 22/22 | 28/28 |

## Pendientes que siguen abiertos

- Altura del puntal, superficie por local y cifras de ventilación e iluminación: no están en ninguna norma del corpus.
- Fallos de recuperación persistentes: Ley 175 artículos 120, 164 y 168; Ley 187 artículo 4; Decreto 176 artículos 71 y 82.
- `answer.py` mantiene hechos hardcodeados que duplican el inventario de fuentes (refactor pendiente).

---

# Corpus v4 — anexos de las Resoluciones 332 y 333

Fecha: 3 de diciembre de 2026

## Qué cambió respecto de la v3

Se parsearon completas las dos resoluciones que estaban en esbozo: la 332/2025 (plazos del servicio notarial) y la 333/2025 (tarifas). Antes había 3 y 2 registros sueltos; ahora hay 64 y 96, con el articulado y los anexos íntegros.

Lo que apareció:

- **Tarifas**: las 78 del Anexo Único, en pesos cubanos. La escritura de división de viviendas cuesta 300,00 (fila 14). La compraventa va por escala de valor (fila 41), con tramos desde 320,00.
- **Reglas de cobro**: si un documento lleva más de un acto se cobra la tarifa de cada uno; la tarifa no incluye el impuesto sobre documentos; el acto por mandamiento judicial está exento.
- **Plazos**: las 42 filas del Anexo I más los 7 documentos no protocolizables. La escritura de división de vivienda con otros actos tiene 7 días hábiles, contados desde la radicación en el Libro Único de Control de Asuntos.
- **Vigencia**: ambas entraron en vigor 180 días después del 7 de julio de 2025, o sea el 3 de enero de 2026. Son las que rigen ahora.

## Estado del corpus

| norma_id | registros |
|---|---|
| decreto-176-2026 | 320 |
| ley-175-2025-notariado | 284 |
| res-174-2022-regulaciones-urbanisticas | 243 |
| ley-187-2026 | 214 |
| res-331-2025-reglamento-notariado | 170 |
| decreto-68-2022-reglamento-ley145 | 168 |
| ley-145-2021-ordenamiento | 124 |
| res-493-2021-registro-central | 117 |
| res-333-2025-tarifas-notariales | 96 |
| decreto-178-2026 | 94 |
| decreto-177-2026 | 79 |
| res-332-2025-plazos-notariales | 64 |
| res-16-2026-valoracion-catastral | 52 |
| res-15-2026-catastro | 37 |
| res-18-2026-inotu | 34 |
| decreto-ley-51-2021 | 33 |
| decreto-ley-130-2026 | 4 |
| **total** | **2.135** |

## Ficha de medidas

Pasó de 16 a 22 filas: entraron las seis de costo y plazo, y se cerró el pendiente del costo de la escritura. Queda abierto el arancel registral, que no está en ninguna norma del corpus.

## Verificación

- Recuperación: 51/60 artículos esperados (85 %) en top-5 y 52/60 (87 %) en top-10; 37/42 preguntas completas.
- 19/19 pruebas del verificador de citas.
- 22/22 filas de la ficha comprobadas contra el corpus.
- 2.135 registros, sin duplicados, sin textos vacíos, todos con `pagina_impresa`.

## Limitaciones que quedan

- El arancel del Registro de la Propiedad por inscribir una división no está en el corpus.
- La Resolución 16/2026 se indexa por epígrafes, no por artículos.
- Cuatro medidas de la ficha siguen sin cifra en las normas: altura del puntal, superficie por local, ventilación e iluminación, y arancel registral.
- En la recuperación siguen fallando seis artículos: Decreto 176 arts. 71, 82 y 225; Ley 187 art. 4; Ley 175 arts. 120 y 164; y la Disposición Transitoria Primera de la Ley 175.
