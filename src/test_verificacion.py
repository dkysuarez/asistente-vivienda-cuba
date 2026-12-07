"""Pruebas del verificador de citas. No usan red ni clave. Ejecutar:  python src/test_verificacion.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer import verificar, presentar  # noqa: E402

FRAGS = [
    dict(id="F1", norma_id="ley-187-2026", etiqueta="Ley 187, art. 69", articulo=69, pagina=19, gaceta="GOC-2026-O86",
         texto="1. El propietario o copropietarios de una vivienda pueden dividirla, previo el cumplimiento de los trámites y formalidades "
               "establecidas, si las dimensiones y la estructura de la edificación lo permiten."),
    dict(id="F2", norma_id="res-332-2025-plazos-notariales", etiqueta="Res. 332/2025, Anexo-I-fila-11", articulo="Anexo-I-fila-11", pagina=100, gaceta="GOC-2025-O62",
         texto="Anexo I, Documentos protocolizables, fila 11: Escritura de división de vivienda con otros actos — 7 días"),
    dict(id="F3", norma_id="res-333-2025-tarifas-notariales", etiqueta="Res. 333/2025, Anexo-Unico-fila-14", articulo="Anexo-Unico-fila-14", pagina=109, gaceta="GOC-2025-O62",
         texto="Anexo Único, tarifas en pesos cubanos, fila 14: División de viviendas — 300.00 pesos"),
]


def caso(nombre, resp, estado, n_validas, n_desc, extra=None):
    v = verificar(resp, FRAGS)
    ok = v["estado"] == estado and len(v["que_dice_la_norma"]) + len(v["pasos"]) == n_validas and len(v["descartado"]) == n_desc
    if ok and extra:
        ok = extra(v)
    print(("OK    " if ok else "FALLA ") + nombre + ("" if ok else f"  -> estado={v['estado']} validas={len(v['que_dice_la_norma'])+len(v['pasos'])} desc={v['descartado']}"))
    return ok


r = []
r.append(caso("cita literal correcta se acepta",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir la vivienda si la estructura lo permite.", "fuente_id": "F1",
                                      "cita_textual": "pueden dividirla, previo el cumplimiento de los trámites y formalidades establecidas"}]}, "ok", 1, 0))
r.append(caso("tildes, mayúsculas y signos distintos no impiden aceptar la cita",
              {"que_dice_la_norma": [{"afirmacion": "Hay trámites previos.", "fuente_id": "F1",
                                      "cita_textual": "PREVIO EL CUMPLIMIENTO de los tramites y formalidades, establecidas"}]}, "ok", 1, 0))
r.append(caso("cita inventada se descarta y no queda base",
              {"que_dice_la_norma": [{"afirmacion": "Hay que pagar al registrador.", "fuente_id": "F1",
                                      "cita_textual": "El propietario debe pagar al registrador antes de dividir la vivienda"}]}, "sin_base", 0, 1))
r.append(caso("cita parafraseada (no literal) se descarta",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir.", "fuente_id": "F1",
                                      "cita_textual": "los dueños pueden partir la casa si la estructura se lo permite"}]}, "sin_base", 0, 1))
r.append(caso("fuente_id equivocado pero cita real: se corrige el id",
              {"que_dice_la_norma": [{"afirmacion": "Tarda 7 días.", "fuente_id": "F1",
                                      "cita_textual": "Escritura de división de vivienda con otros actos — 7 días"}]}, "ok", 1, 0,
              extra=lambda v: v["que_dice_la_norma"][0]["fuente_id"] == "F2" and v["que_dice_la_norma"][0]["fuente_corregida"]))
r.append(caso("cifra falsa con cita real se descarta (45 días vs 7 días)",
              {"que_dice_la_norma": [{"afirmacion": "El plazo es de 45 días.", "fuente_id": "F2",
                                      "cita_textual": "Escritura de división de vivienda con otros actos — 7 días"}]}, "sin_base", 0, 1))
r.append(caso("cifra correcta con formato distinto (300 vs 300.00) se acepta",
              {"que_dice_la_norma": [{"afirmacion": "Cuesta 300 pesos.", "fuente_id": "F3",
                                      "cita_textual": "tarifas en pesos cubanos, fila 14: División de viviendas — 300.00 pesos"}]}, "ok", 1, 0))
r.append(caso("cita demasiado corta se descarta",
              {"que_dice_la_norma": [{"afirmacion": "Se puede.", "fuente_id": "F1", "cita_textual": "pueden dividirla"}]}, "sin_base", 0, 1))
r.append(caso("mezcla: una válida y una inventada => parcial",
              {"que_dice_la_norma": [
                  {"afirmacion": "Se puede dividir.", "fuente_id": "F1", "cita_textual": "si las dimensiones y la estructura de la edificación lo permiten"},
                  {"afirmacion": "Hay que pagar mil pesos.", "fuente_id": "F1", "cita_textual": "se debe pagar mil pesos por cada vivienda resultante"}]}, "parcial", 1, 1))
r.append(caso("sugerencia con cifra se descarta; sin cifra se conserva",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir.", "fuente_id": "F1", "cita_textual": "si las dimensiones y la estructura de la edificación lo permiten"}],
               "sugerencias": ["Pregunta en la Vivienda Municipal.", "Lleva 3 copias del plano."]}, "parcial", 1, 1,
              extra=lambda v: v["sugerencias"] == ["Pregunta en la Vivienda Municipal."]))
r.append(caso("respuesta sin afirmaciones => sin_base con mensaje de falta de información",
              {"no_encontre": []}, "sin_base", 0, 0, extra=lambda v: len(v["no_encontre"]) == 1))

# ---- casos añadidos tras analizar respuestas reales del modelo ----
r.append(caso("cita con '...' entre trozos literales y en orden se acepta",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir si la estructura lo permite.", "fuente_id": "F1",
                                      "cita_textual": "pueden dividirla, previo el cumplimiento ... si las dimensiones y la estructura de la edificación lo permiten"}]}, "ok", 1, 0))
r.append(caso("cita con '[...]' y un trozo inventado se descarta",
              {"que_dice_la_norma": [{"afirmacion": "Hay una tasa.", "fuente_id": "F1",
                                      "cita_textual": "pueden dividirla [...] pagando una tasa de mil pesos al registrador"}]}, "sin_base", 0, 1))
r.append(caso("trozos en orden invertido se descartan",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir.", "fuente_id": "F1",
                                      "cita_textual": "la estructura de la edificación lo permiten ... pueden dividirla, previo el cumplimiento"}]}, "sin_base", 0, 1))
r.append(caso("trozo demasiado corto entre '...' se descarta",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir.", "fuente_id": "F1",
                                      "cita_textual": "El propietario ... lo permiten"}]}, "sin_base", 0, 1))
r.append(caso("mencionar la propia norma ('Ley 187') no cuenta como cifra inventada",
              {"que_dice_la_norma": [{"afirmacion": "La Ley 187 permite dividir la vivienda si la estructura lo permite.", "fuente_id": "F1",
                                      "cita_textual": "pueden dividirla, previo el cumplimiento de los trámites y formalidades establecidas"}]}, "ok", 1, 0))
r.append(caso("referencia a una norma inventada ('Ley 999') se descarta",
              {"que_dice_la_norma": [{"afirmacion": "La Ley 999 permite dividir la vivienda.", "fuente_id": "F1",
                                      "cita_textual": "pueden dividirla, previo el cumplimiento de los trámites y formalidades establecidas"}]}, "sin_base", 0, 1))
r.append(caso("plazo inventado junto a una referencia válida se descarta",
              {"que_dice_la_norma": [{"afirmacion": "Según la Res. 332 el plazo es de 30 días.", "fuente_id": "F2",
                                      "cita_textual": "Escritura de división de vivienda con otros actos — 7 días"}]}, "sin_base", 0, 1))
r.append(caso("sugerencia que remite a un artículo recuperado se conserva; a uno no recuperado se descarta",
              {"que_dice_la_norma": [{"afirmacion": "Se puede dividir.", "fuente_id": "F1", "cita_textual": "si las dimensiones y la estructura de la edificación lo permiten"}],
               "sugerencias": ["Revisa el art. 69 de la Ley 187 con la Vivienda Municipal.", "Revisa el art. 72 de la Ley 187."]}, "parcial", 1, 1,
              extra=lambda v: len(v["sugerencias"]) == 1 and "69" in v["sugerencias"][0]))
C1 = {"afirmacion": "Según la Ley 187, usted puede dividir su vivienda si la estructura lo permite.", "fuente_id": "F1",
      "cita_textual": "si las dimensiones y la estructura de la edificación lo permiten"}
r.append(caso("respuesta corta sin cifras ajenas se conserva",
              {"respuesta_corta": "Según la Ley 187, usted puede dividir su casa si la estructura lo permite.", "que_dice_la_norma": [C1]}, "ok", 1, 0,
              extra=lambda v: v["respuesta_corta"].startswith("Según la Ley 187")))
r.append(caso("respuesta corta con una cifra inventada se descarta",
              {"respuesta_corta": "Usted puede dividir su casa pagando 500 pesos.", "que_dice_la_norma": [C1]}, "parcial", 1, 1,
              extra=lambda v: v["respuesta_corta"] == ""))
r.append(caso("respuesta corta sin ninguna cita verificada se descarta",
              {"respuesta_corta": "Usted puede dividir su casa.", "que_dice_la_norma": []}, "sin_base", 0, 1))
v = verificar({"respuesta_corta": "Según la Ley 187, usted puede dividir su casa si la estructura lo permite.",
               "que_dice_la_norma": [C1, dict(C1, afirmacion="Repetida.")],
               "pasos": [{"orden": 1, "paso": "Presente la escritura.", "fuente_id": "F2", "cita_textual": "Escritura de división de vivienda con otros actos — 7 días"}]}, FRAGS)
pr = presentar(v)
r.append(pr["estado"] == "ok" and len(pr["fuentes"]) == 2 and [p["n"] for p in pr["puntos"]] == [1, 1, 2] and pr["puntos"][2]["tipo"] == "paso")
print(("OK    " if r[-1] else "FALLA ") + "presentar numera y deduplica fuentes")
print(f"\n{sum(r)}/{len(r)} pruebas correctas")
sys.exit(0 if all(r) else 1)
