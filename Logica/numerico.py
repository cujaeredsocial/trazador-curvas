import math
import sympy as sp
from .formato import _percentil, _unicos
from .tiempo import _Presupuesto

def _fn_segura(fn_num, xv: float):
    try:
        yv = fn_num(xv)
        if isinstance(yv, complex):
            return None
        yv = float(yv)
        if not math.isfinite(yv):
            return None
        return yv
    except Exception:
        return None


def _biseccion_signo(fn, a: float, b: float, ya: float) -> float:
    for _ in range(80):
        m = (a + b) / 2.0
        ym = _fn_segura(fn, m)
        if ym is None or ym == 0.0:
            return m
        if (ym > 0) == (ya > 0):
            a, ya = m, ym
        else:
            b = m
    return (a + b) / 2.0


def _biseccion_dominio(fn, a: float, b: float, a_definido: bool) -> float:
    for _ in range(80):
        m = (a + b) / 2.0
        if (_fn_segura(fn, m) is not None) == a_definido:
            a = m
        else:
            b = m
    return (a + b) / 2.0


def _minimo_abs(fn, a: float, b: float) -> float:
    def g(t):
        y = _fn_segura(fn, t)
        return abs(y) if y is not None else math.inf

    for _ in range(100):
        m1 = a + (b - a) / 3.0
        m2 = b - (b - a) / 3.0
        if g(m1) < g(m2):
            b = m2
        else:
            a = m1
    return (a + b) / 2.0


def _explorar(fn, x_min: float, x_max: float, n: int = 800):
    """Recorre el intervalo y devuelve (ceros, polos, bordes_de_dominio)."""
    paso = (x_max - x_min) / n
    xs = [x_min + i * paso for i in range(n + 1)]
    ys = [_fn_segura(fn, xv) for xv in xs]
    ceros, polos, bordes = [], [], []

    for i in range(n):
        a, b, ya, yb = xs[i], xs[i + 1], ys[i], ys[i + 1]
        if (ya is None) != (yb is None):
            bordes.append(_biseccion_dominio(fn, a, b, ya is not None))
        elif ya is not None and yb is not None:
            if ya == 0.0:
                ceros.append(a)
            elif ya * yb < 0:
                c = _biseccion_signo(fn, a, b, ya)
                yc = _fn_segura(fn, c)
                # En una raíz |f| baja; en un polo |f| se dispara.
                if yc is not None and abs(yc) <= min(abs(ya), abs(yb)):
                    ceros.append(c)
                else:
                    polos.append(c)
    if ys[n] == 0.0:
        ceros.append(xs[n])

    # Raíces que tocan el eje sin cruzarlo (por ejemplo x² en 0).
    revisados = 0
    for i in range(1, n):
        y0, y1, y2 = ys[i - 1], ys[i], ys[i + 1]
        if y0 is None or y1 is None or y2 is None:
            continue
        if not (y0 * y1 > 0 and y1 * y2 > 0):
            continue
        if abs(y1) <= abs(y0) and abs(y1) <= abs(y2):
            c = _minimo_abs(fn, xs[i - 1], xs[i + 1])
            yc = _fn_segura(fn, c)
            if yc is not None and abs(yc) < 1e-9:
                ceros.append(c)
            revisados += 1
            if revisados > 60:
                break

    return ceros, polos, bordes


def _buscar_ceros(expr, x, fn_num, x_min: float, x_max: float, pres: _Presupuesto):
    """Ceros de expr en [x_min, x_max] (sin redondear) + polos y bordes."""
    ceros, polos, bordes = _explorar(fn_num, x_min, x_max)

    def simbolico():
        salida = []
        for s in sp.solve(sp.Eq(expr, 0), x):
            v = complex(sp.N(s))
            if abs(v.imag) < 1e-9:
                salida.append(v.real)
        return salida

    for v in pres.ejecutar(simbolico, 2.0, []) or []:
        if math.isfinite(v) and x_min <= v <= x_max:
            ceros.append(v)

    return _unicos(ceros), _unicos(polos), _unicos(bordes)


def generar_puntos_seguros(fn_num, x_min: float, x_max: float, cortes=(), n: int = 600):
    """Puntos de la curva; None marca un corte en el trazo."""
    paso = (x_max - x_min) / n
    xs = [x_min + i * paso for i in range(n + 1)]
    ys = [_fn_segura(fn_num, xv) for xv in xs]

    validos = sorted(y for y in ys if y is not None)
    if not validos:
        return [None] * (n + 1)

    # Límite vertical robusto: se basa en los valores típicos de la curva
    # (percentiles 5 y 95), no en el ancho del eje X.
    p5, p95 = _percentil(validos, 0.05), _percentil(validos, 0.95)
    rango = p95 - p5
    if rango < 1e-9:
        rango = max(1.0, abs(p95))
    lim_bajo, lim_alto = p5 - 4 * rango, p95 + 4 * rango
    cortes = sorted(cortes)

    puntos = []
    anterior = None
    for xv, yv in zip(xs, ys):
        if yv is None or not (lim_bajo <= yv <= lim_alto):
            puntos.append(None)
            anterior = None
            continue
        if anterior is not None:
            xa, ya = anterior
            cruza_corte = any(xa < c < xv for c in cortes)
            if cruza_corte or abs(yv - ya) > 3 * rango:
                puntos.append(None)
        puntos.append((xv, yv))
        anterior = (xv, yv)

    return puntos