import math
import re
import sympy as sp
from sympy.calculus.util import continuous_domain

from .entrada import parsear_funcion
from .formato import _fmt_dominio, _fmt_recta, _r, _unicos
from .numerico import (
    _buscar_ceros,
    _explorar,
    _fn_segura,
    generar_puntos_seguros,
)
from .pasos import _construir_pasos
from .propiedades import (
    _clasificar_critico,
    _detectar_asintotas,
    _detectar_simetria,
    _dominio_coincide,
    _dominio_numerico,
    _es_inflexion,
    _tramos_signo,
)
from .tiempo import LIMITE_TOTAL_SEG, _Presupuesto, MAX_MOSTRAR


def crear_trazador(expr_str: str):
    """Devuelve trazar(x_min, x_max) -> {'puntos', 'cortes'}.

    Solo hace cálculo numérico: sirve para redibujar rápido al hacer zoom o
    arrastrar la gráfica sin repetir el análisis simbólico.
    """
    x, f = parsear_funcion(expr_str)
    fn_f = sp.lambdify(x, f, modules=["math"])

    def trazar(x_min: float, x_max: float):
        _, polos, bordes = _explorar(fn_f, x_min, x_max, 400)
        cortes = _unicos(list(polos) + list(bordes), 1e-9)
        return {
            "puntos": generar_puntos_seguros(fn_f, x_min, x_max, cortes),
            "cortes": cortes,
        }

    return trazar


def analizar_curva(
    expr_str: str,
    x_min: float = -6.0,
    x_max: float = 6.0,
    limite_seg: float = LIMITE_TOTAL_SEG,
):
    pres = _Presupuesto(limite_seg)
    x, f = parsear_funcion(expr_str)
    f1 = sp.diff(f, x)
    f2 = sp.diff(f1, x)
    fn_f = sp.lambdify(x, f, modules=["math"])
    fn_f1 = sp.lambdify(x, f1, modules=["math"])
    fn_f2 = sp.lambdify(x, f2, modules=["math"])

    # Función lineal (y = m·x + b): la derivada no depende de x
    lineal = None
    if not f1.free_symbols:
        try:
            lineal = (float(f1), float(f.subs(x, 0)))
        except Exception:
            lineal = None

    # 1. Dominio
    dom = pres.ejecutar(lambda: continuous_domain(f, x, sp.S.Reals), 3.0)
    dominio_txt = _fmt_dominio(dom)

    # 2. Simetría
    simetria_txt = _detectar_simetria(fn_f)

    # 3. Raíces, polos, bordes del dominio y asíntotas
    raices_x, polos, bordes = _buscar_ceros(f, x, fn_f, x_min, x_max, pres)
    if dom is not None and dom.has(sp.ImageSet):
        coincide = pres.ejecutar(lambda: _dominio_coincide(dom, fn_f, x_min, x_max), 3.0, False)
        if not coincide:
            dominio_txt = _dominio_numerico(fn_f, polos, bordes, x_min, x_max)
    if lineal is not None:
        asintotas_txt, verticales, otras = (
            "Ninguna (una recta no tiene asíntotas)", [], [],
        )
    else:
        asintotas_txt, verticales, otras = _detectar_asintotas(
            f, x, fn_f, polos, bordes, x_min, x_max, pres
        )
    cortes = _unicos(list(polos) + list(bordes) + list(verticales), 1e-6)
    puntos = generar_puntos_seguros(fn_f, x_min, x_max, cortes)

    # 4. Interceptos
    lineas_cortes = []
    if raices_x:
        lineas_cortes.append(
            "X: ≈ " + ", ".join(_r(v) for v in raices_x[:MAX_MOSTRAR])
            + (" …" if len(raices_x) > MAX_MOSTRAR else "")
        )
    y0 = _fn_segura(fn_f, 0.0)
    if y0 is not None and abs(y0) < 1e6:
        lineas_cortes.append(f"Y: (0, {_r(y0)})")
    interceptos_txt = "\n".join(lineas_cortes) if lineas_cortes else "No determinados"

    # 5. Puntos críticos (criterio de la primera derivada)
    xs_criticos, _, _ = _buscar_ceros(f1, x, fn_f1, x_min, x_max, pres)
    criticos = []
    for xc in xs_criticos:
        yc = _fn_segura(fn_f, xc)
        if yc is None or abs(yc) >= 1e6:
            continue
        tipo = _clasificar_critico(fn_f1, fn_f2, xc, xs_criticos + cortes)
        criticos.append((xc, yc, tipo))

    # 6. Puntos de inflexión (f'' debe cambiar de signo)
    xs_f2, _, _ = _buscar_ceros(f2, x, fn_f2, x_min, x_max, pres)
    inflexiones = []
    for xi in xs_f2:
        if _es_inflexion(fn_f, fn_f2, xi, xs_f2 + cortes):
            yi = _fn_segura(fn_f, xi)
            if yi is not None and abs(yi) < 1e6:
                inflexiones.append((xi, yi))

    # 7. Monotonía y concavidad (cortadas en asíntotas y bordes del dominio)
    crece_txt, decrece_txt = _tramos_signo(fn_f1, fn_f, xs_criticos, cortes, x_min, x_max)
    arriba_txt, abajo_txt = _tramos_signo(fn_f2, fn_f, xs_f2, cortes, x_min, x_max)
 
    criticos_txt = " ; ".join(f"{t} ({_r(a)}, {_r(b)})" for a, b, t in criticos[:MAX_MOSTRAR])
    if len(criticos) > MAX_MOSTRAR:
        criticos_txt += " ; …"
    inflexion_txt = ", ".join(f"({_r(a)}, {_r(b)})" for a, b in inflexiones[:MAX_MOSTRAR])
    if len(inflexiones) > MAX_MOSTRAR:
        inflexion_txt += ", …"

    pasos = _construir_pasos(
        f, f1, f2, dominio_txt, simetria_txt, y0, raices_x, xs_criticos,
        criticos, xs_f2, inflexiones, crece_txt, decrece_txt,
        arriba_txt, abajo_txt, asintotas_txt, x_min, x_max,
    )

    pendiente_txt = ""
    if lineal is not None:
        m, b = lineal
        angulo = math.degrees(math.atan(m))
        pendiente_txt = (
            f"Recta {_fmt_recta(m, b)}\n"
            f"Pendiente m = {_r(m)} (ángulo {_r(angulo, 1)}°)\n"
        )
        pasos.insert(5, (
            "Pendiente de la recta",
            f"La derivada es constante: f′(x) = {_r(m)}. Esa es la pendiente: "
            f"por cada unidad que avanza x, y {'sube' if m > 0 else 'baja' if m < 0 else 'no cambia'}"
            f"{'' if m == 0 else ' ' + _r(abs(m))}. Ordenada en el origen: b = {_r(b)}.",
        ))

    return {
        "puntos": puntos,
        "pasos": pasos,
        "dominio": dominio_txt,
        "simetria": simetria_txt,
        "interceptos": interceptos_txt,
        "monotonia": f"{pendiente_txt}Creciente: {crece_txt}\nDecreciente: {decrece_txt}",
        "concavidad": f"Cóncava arriba: {arriba_txt}\nCóncava abajo: {abajo_txt}",
        "criticos": criticos_txt or "No determinados",
        "inflexion": inflexion_txt or "No determinados",
        "asintotas": asintotas_txt,
        # Datos para marcar en la gráfica
        "marcas": {
            "criticos": criticos,
            "inflexion": inflexiones,
            "verticales": verticales,
            "otras": otras,
            "lineal": lineal,
            "y_origen": y0 if (y0 is not None and abs(y0) < 1e6) else None,
        },
    }
