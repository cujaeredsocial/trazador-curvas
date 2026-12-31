import json
import os

ARCHIVO_HISTORIAL = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "historial.json"
)
MAX_HISTORIAL = 15


def cargar_historial():
    try:
        with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as fh:
            datos = json.load(fh)
        return [str(d) for d in datos if str(d).strip()][:MAX_HISTORIAL]
    except Exception:
        return []


def guardar_historial(lista):
    try:
        with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as fh:
            json.dump(lista, fh, ensure_ascii=False)
        return True
    except Exception:
        return False  # p. ej. carpeta de solo lectura en el móvil: se usa solo en memoria
