"""Descarga las respuestas y valoraciones del servidor a un CSV (el navegador no puede mandar la cabecera del código, por eso este script).
Uso:  python src/exportar_csv.py http://127.0.0.1:8000 TU_ADMIN_CODE valoraciones.csv
"""
import sys, urllib.request, urllib.error
if len(sys.argv) != 4:
    sys.exit(__doc__)
url, codigo, salida = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
req = urllib.request.Request(url + "/admin/exportar.csv", headers={"x-admin-code": codigo})
try:
    datos = urllib.request.urlopen(req, timeout=30).read()
except urllib.error.HTTPError as e:
    sys.exit(f"El servidor respondió {e.code}: revisa la dirección y el ADMIN_CODE.")
open(salida, "wb").write(datos)
filas = datos.decode("utf-8-sig").count("\n") - 1
print(f"Guardado en {salida} ({len(datos)} bytes, unas {max(filas,0)} líneas).")
