import threading
import time

# Tiempo máximo total (segundos) que pueden consumir los cálculos simbólicos
# de un análisis. Los cálculos numéricos no cuentan: son rápidos.
LIMITE_TOTAL_SEG = 10.0

# Máximo de puntos/intervalos que se listan en cada propiedad (las funciones
# periódicas, como sen(x), tienen muchos); si hay más se añade "…".
MAX_MOSTRAR = 8


# ---------------------------------------------------------------------------
# Utilidades generales
# ---------------------------------------------------------------------------

def _con_limite(func, segundos: float, defecto=None):
    """Ejecuta func() en un hilo y devuelve `defecto` si tarda más de `segundos`.

    Python no permite matar un hilo: si se agota el tiempo, el cálculo sigue en
    segundo plano hasta terminar, pero su resultado se descarta y la app no se
    queda esperando.
    """
    resultado = [defecto]

    def objetivo():
        try:
            resultado[0] = func()
        except Exception:
            resultado[0] = defecto

    hilo = threading.Thread(target=objetivo, daemon=True)
    hilo.start()
    hilo.join(segundos)
    if hilo.is_alive():
        return defecto
    return resultado[0]


class _Presupuesto:
    """Reparte un tiempo total entre varios cálculos simbólicos."""

    def __init__(self, total: float):
        self.fin = time.monotonic() + total

    def restante(self) -> float:
        return max(0.0, self.fin - time.monotonic())

    def ejecutar(self, func, maximo: float, defecto=None):
        t = min(maximo, self.restante())
        if t <= 0.05:
            return defecto
        return _con_limite(func, t, defecto)

