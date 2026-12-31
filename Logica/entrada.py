import re
import sympy as sp

from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

TRANSFORMACIONES = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

def normalizar_expresion(expr_str: str) -> str:
    s = (expr_str or "").strip()
    if "=" in s:
        s = s.split("=", 1)[1].strip()

    reemplazos = [
        ("×", "*"),
        ("÷", "/"),
        ("²", "**2"),
        ("³", "**3"),
        ("π", "pi"),
        ("arcsen(", "asin("),
        ("arccos(", "acos("),
        ("arctan(", "atan("),
        ("arcsin(", "asin("),
        ("arctg(", "atan("),
        ("ctg(", "cot("),
        ("cosec(", "csc("),
        ("sen(", "sin("),
        ("tg(", "tan("),
        ("ln(", "log("),
        ("√(", "sqrt("),
        ("e^(", "exp("),
    ]
    for viejo, nuevo in reemplazos:
        s = s.replace(viejo, nuevo)

    # Coma decimal solo entre dígitos ("2,5" -> "2.5"); así "log(x, 2)" sigue
    # funcionando como función de dos argumentos.
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    return s


def parsear_funcion(expr_str: str):
    x = sp.Symbol("x", real=True)
    limpio = normalizar_expresion(expr_str)
    if not limpio:
        raise ValueError("Escribe una función primero.")

    locales = {
        "x": x,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "asin": sp.asin,
        "acos": sp.acos,
        "atan": sp.atan,
        "log": sp.log,
        "log10": lambda u: sp.log(u, 10),
        "sqrt": sp.sqrt,
        "exp": sp.exp,
        "abs": sp.Abs,
        "pi": sp.pi,
        "e": sp.E,
    }
    expr = parse_expr(limpio, local_dict=locales, transformations=TRANSFORMACIONES)
    if not isinstance(expr, sp.Expr):
        raise ValueError("La expresión no es una función de x.")
    # sympy convierte x/0, 1/0, 1/(x-x), log(0)... en zoo (infinito complejo) o nan
    if expr.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
        raise ValueError(
            "hay una división entre cero (o un valor infinito) que no se puede "
            "evitar, así que la función no está definida."
        )
    otras = sorted(str(s) for s in expr.free_symbols if s != x)
    if otras:
        raise ValueError(f"Variable desconocida: {', '.join(otras)}. Usa solo x.")
    return x, expr
