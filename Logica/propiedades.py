import sympy as sp
from .formato import _fmt_recta, _r, _unicos
from .numerico import _fn_segura
from .tiempo import MAX_MOSTRAR

def _dominio_coincide(dom, fn, x_min: float, x_max: float) -> bool:
    """¿El dominio simbólico concuerda con dónde la función existe de verdad?

    sympy a veces devuelve dominios incompletos con funciones periódicas
    (por ejemplo ln(sen x) lo da solo en (0, π)). Se compara en 30 puntos.
    """
    for k in range(30):
        xv = x_min + (x_max - x_min) * (k + 0.5) / 30.0
        definida = _fn_segura(fn, xv) is not None
        if bool(dom.contains(sp.Float(xv, 15))) != definida:
            return False
    return True


def _dominio_numerico(fn, polos, bordes, x_min: float, x_max: float) -> str:
    """Dominio dentro de la ventana, deducido numéricamente."""
    cortes = _unicos([c for c in list(polos) + list(bordes) if x_min < c < x_max], 1e-9)
    fronteras = [x_min] + cortes + [x_max]
    tramos = []
    for a, b in zip(fronteras, fronteras[1:]):
        if b - a < 1e-9:
            continue
        if any(_fn_segura(fn, a + (b - a) * t) is not None for t in (0.25, 0.5, 0.75)):
            tramos.append(f"({_r(a)}, {_r(b)})")
    ventana = f"[{_r(x_min)}, {_r(x_max)}]"
    if not tramos:
        return f"No definida en {ventana}"
    txt = " ∪ ".join(tramos[:MAX_MOSTRAR]) + (" ∪ …" if len(tramos) > MAX_MOSTRAR else "")
    return f"{txt}\n(dentro de la ventana {ventana})"


def _detectar_simetria(fn) -> str:
    """Comparación numérica f(-t) vs f(t): rápida y sin riesgo de bloqueo."""
    muestras = [0.37, 0.91, 1.53, 2.29, 3.11, 3.77, 4.7, 5.3]
    pares = []
    for t in muestras:
        a, b = _fn_segura(fn, t), _fn_segura(fn, -t)
        if a is None and b is None:
            continue
        if (a is None) != (b is None):
            return "Ninguna"
        pares.append((a, b))
    if len(pares) < 3:
        return "Ninguna"

    def cerca(u, v):
        return abs(u - v) <= 1e-9 * (1 + abs(u) + abs(v))

    if all(cerca(b, a) for a, b in pares):
        return "Par (simétrica respecto al eje Y)"
    if all(cerca(b, -a) for a, b in pares):
        return "Impar (simétrica respecto al origen)"
    return "Ninguna"


def _paso_local(xc: float, vecinos) -> float:
    """Distancia para mirar a cada lado de xc sin alcanzar otro punto especial."""
    h = 1e-3 * max(1.0, abs(xc))
    distancias = [abs(xc - v) for v in vecinos if abs(xc - v) > 1e-9]
    if distancias:
        h = min(h, 0.4 * min(distancias))
    return h


def _clasificar_critico(fn_f1, fn_f2, xc: float, vecinos) -> str:
    # Criterio de la primera derivada: signo de f' a cada lado.
    h = _paso_local(xc, vecinos)
    izq, der = _fn_segura(fn_f1, xc - h), _fn_segura(fn_f1, xc + h)
    if izq is not None and der is not None and abs(izq) > 1e-15 and abs(der) > 1e-15:
        if izq > 0 > der:
            return "Máx"
        if izq < 0 < der:
            return "Mín"
        return "Ni máx ni mín"
    # Respaldo: criterio de la segunda derivada.
    c2 = _fn_segura(fn_f2, xc)
    if c2 is not None:
        if c2 < -1e-9:
            return "Máx"
        if c2 > 1e-9:
            return "Mín"
    return "Crítico"


def _es_inflexion(fn_f, fn_f2, xi: float, vecinos) -> bool:
    if _fn_segura(fn_f, xi) is None:
        return False
    h = _paso_local(xi, vecinos)
    izq, der = _fn_segura(fn_f2, xi - h), _fn_segura(fn_f2, xi + h)
    return izq is not None and der is not None and izq * der < 0


def _tramos_signo(fn_deriv, fn_f, ceros, cortes, x_min: float, x_max: float):
    """Intervalos donde fn_deriv es positiva / negativa.

    Los extremos de los tramos son los ceros de la derivada y los cortes
    (asíntotas y bordes del dominio). Un tramo nunca cruza un corte.
    """
    fronteras = _unicos(
        [x_min, x_max] + [c for c in list(ceros) + list(cortes) if x_min < c < x_max],
        1e-9,
    )

    def es_corte(p):
        return any(abs(p - c) < 1e-6 for c in cortes)

    segmentos = []
    for a, b in zip(fronteras, fronteras[1:]):
        signos = []
        for t in (0.25, 0.5, 0.75):
            m = a + (b - a) * t
            if _fn_segura(fn_f, m) is None:
                continue
            d = _fn_segura(fn_deriv, m)
            if d is None or abs(d) < 1e-12:
                continue
            signos.append(1 if d > 0 else -1)
        signo = (1 if sum(signos) > 0 else -1) if signos and sum(signos) != 0 else 0
        if signo == 0 and signos:
            signo = signos[len(signos) // 2]
        segmentos.append([a, b, signo])

    # Unir tramos vecinos del mismo signo si no los separa un corte
    # (por ejemplo, x³ es creciente en todo el intervalo aunque f'(0) = 0).
    unidos = []
    for seg in segmentos:
        if unidos and unidos[-1][2] == seg[2] and not es_corte(seg[0]):
            unidos[-1][1] = seg[1]
        else:
            unidos.append(seg)

    def texto(signo):
        tramos = [s for s in unidos if s[2] == signo]
        if not tramos:
            return "—"
        partes = [f"({_r(a)}, {_r(b)})" for a, b, _ in tramos[:MAX_MOSTRAR]]
        if len(tramos) > MAX_MOSTRAR:
            partes.append("…")
        return " ∪ ".join(partes)

    return texto(1), texto(-1)


def _crece_sin_limite(fn, c: float, lado: int) -> bool:
    """¿|f| crece sin cota al acercarse a c por el lado indicado (+1 / -1)?"""
    valores = []
    for k in range(2, 13):
        y = _fn_segura(fn, c + lado * 10.0 ** (-k))
        if y is None:
            return False
        valores.append(abs(y))
    return valores[-1] > 10 and all(v2 > v1 for v1, v2 in zip(valores, valores[1:]))


def _limite_finito(v) -> bool:
    """True solo si v es un número real finito.

    sympy devuelve AccumBounds(-1, 1) para lím sen(x) cuando x → ∞: dice que
    es "real" y "finito" pero NO es un número, y float() sobre él revienta.
    Una función periódica no tiene límite en ∞, así que no hay asíntota.
    """
    return (
        v is not None
        and isinstance(v, sp.Expr)
        and not isinstance(v, sp.AccumBounds)
        and v.is_number
        and v.is_real is True
        and v.is_finite is True
    )


def _detectar_asintotas(f, x, fn_f, polos, bordes, x_min, x_max, pres):
    # --- Verticales ---------------------------------------------------------
    candidatos = list(polos) + list(bordes)

    def desde_denominador():
        _, den = sp.fraction(sp.together(f))
        if not den.has(x):
            return []
        sol = sp.solveset(sp.Eq(den, 0), x, sp.Interval(x_min, x_max))
        if isinstance(sol, sp.FiniteSet):
            return [float(v) for v in sol if v.is_real]
        return []

    candidatos += pres.ejecutar(desde_denominador, 2.0, []) or []

    verticales = []
    for c in _unicos(candidatos, 1e-4):
        if not (x_min <= c <= x_max):
            continue
        if _crece_sin_limite(fn_f, c, -1) or _crece_sin_limite(fn_f, c, 1):
            verticales.append(c)

    # --- Horizontales y oblicuas -------------------------------------------
    otras = []  # (m, b, "+∞" / "-∞")
    for direccion, etiqueta in ((sp.oo, "+∞"), (-sp.oo, "-∞")):
        lim = pres.ejecutar(lambda d=direccion: sp.limit(f, x, d), 2.0)
        if _limite_finito(lim):
            otras.append((0.0, float(lim), etiqueta))
            continue
        m = pres.ejecutar(lambda d=direccion: sp.limit(f / x, x, d), 2.0)
        if not _limite_finito(m) or m == 0:
            continue
        b = pres.ejecutar(lambda d=direccion, mm=m: sp.limit(f - mm * x, x, d), 2.0)
        if _limite_finito(b):
            otras.append((float(m), float(b), etiqueta))

    lineas = [f"x = {_r(c)} (vertical)" for c in verticales]
    if len(otras) == 2 and abs(otras[0][0] - otras[1][0]) < 1e-9 and abs(otras[0][1] - otras[1][1]) < 1e-9:
        m, b, _ = otras[0]
        tipo = "horizontal" if abs(m) < 1e-12 else "oblicua"
        lineas.append(f"{_fmt_recta(m, b)} ({tipo})")
        otras = otras[:1]
    else:
        for m, b, etiqueta in otras:
            tipo = "horizontal" if abs(m) < 1e-12 else "oblicua"
            lineas.append(f"{_fmt_recta(m, b)} ({tipo}, x → {etiqueta})")

    texto = "\n".join(lineas) if lineas else "No detectadas"
    return texto, verticales, otras
