import sympy as sp
from .tiempo import MAX_MOSTRAR

def _r(v, dec: int = 2) -> str:
    """Redondea para mostrar: 1.0 -> '1', -0.0 -> '0', 1.1547 -> '1.15'."""
    v = float(v)
    r = round(v, dec)
    if r == 0:
        if v != 0 and abs(v) >= 1e-9:
            return f"{v:.2g}"  # valor pequeño pero distinto de cero (p. ej. 0.004)
        r = 0.0
    txt = f"{r:.{dec}f}".rstrip("0").rstrip(".")
    return txt or "0"


def _unicos(valores, tol: float = 1e-6):
    salida = []
    for v in sorted(valores):
        if not salida or abs(v - salida[-1]) > tol:
            salida.append(v)
    return salida


def _percentil(ordenados, q: float):
    return ordenados[int(q * (len(ordenados) - 1))]

def _fmt_expr(v) -> str:
    return (
        str(v)
        .replace("**", "^")
        .replace("sqrt", "√")
        .replace("pi", "π")
        .replace("*", "")
    )


def _fmt_num(v) -> str:
    if v == sp.oo:
        return "+∞"
    if v == -sp.oo:
        return "-∞"
    if v.is_Rational:
        return str(v)
    txt = _fmt_expr(v)
    if len(txt) > 12:
        return _r(float(v), 3)
    return txt


def _lineal_imageset(p):
    """ImageSet {a + b·n : n ∈ ℤ} -> (a, b), o None si no tiene esa forma."""
    if not isinstance(p, sp.ImageSet) or p.base_set != sp.S.Integers:
        return None
    lam = p.lamda
    if len(lam.variables) != 1:
        return None
    v = lam.variables[0]
    e = sp.expand(lam.expr)
    b = e.coeff(v, 1)
    a = sp.simplify(e - b * v)
    if b == 0 or a.has(v):
        return None
    return a, b


def _fusionar_lineales(partes):
    """Une familias {a_i + b·n} del mismo periodo b si los a_i están equiespaciados.

    Ejemplo (tan x): {π/2 + 2πn} ∪ {3π/2 + 2πn}  ->  {π/2 + πn}.
    """
    b = partes[0][1]
    try:
        if any(sp.simplify(p[1] - b) != 0 for p in partes):
            return None
        bf = abs(float(b))
        k = len(partes)
        cs = sorted((float(a) % bf, a) for a, _ in partes)
        if k == 1:
            return cs[0][1], b
        huecos = [cs[i + 1][0] - cs[i][0] for i in range(k - 1)]
        huecos.append(bf - cs[-1][0] + cs[0][0])
        if not all(abs(h - bf / k) < 1e-9 for h in huecos):
            return None
        a0 = cs[0][1]
        try:
            a0 = sp.simplify(a0 - sp.floor(a0 / b) * b)  # offset reducido
        except Exception:
            pass
        return a0, sp.simplify(b / k)
    except Exception:
        return None


def _fmt_lineal(a, b) -> str:
    b_txt = _fmt_expr(b)
    if isinstance(b, sp.Add):
        b_txt = f"({b_txt})"
    n_txt = "n" if b == 1 else f"{b_txt}n"
    if a == 0:
        return n_txt
    return f"{_fmt_expr(a)} + {n_txt}"


def _fmt_excluidos(c) -> str:
    """Texto del conjunto que se resta del dominio (puntos prohibidos)."""
    partes = list(c.args) if isinstance(c, sp.Union) else [c]
    lin = [_lineal_imageset(p) for p in partes]
    if all(l is not None for l in lin):
        fus = _fusionar_lineales(lin)
        if fus is not None:
            return "{" + _fmt_lineal(*fus) + " : n ∈ ℤ}"
        txt = " ∪ ".join("{" + _fmt_lineal(a, b) + " : n ∈ ℤ}" for a, b in lin)
        return f"({txt})" if len(lin) > 1 else txt
    txt = _fmt_conjunto(c)
    return f"({txt})" if isinstance(c, sp.Union) else txt


def _fmt_conjunto(s) -> str:
    if s == sp.S.Reals:
        return "ℝ"
    if s == sp.S.EmptySet:
        return "∅"
    if s == sp.S.Integers:
        return "ℤ"
    if isinstance(s, sp.Interval):
        izq = "(" if s.left_open or s.start.is_infinite else "["
        der = ")" if s.right_open or s.end.is_infinite else "]"
        return f"{izq}{_fmt_num(s.start)}, {_fmt_num(s.end)}{der}"
    if isinstance(s, sp.Union):
        return " ∪ ".join(_fmt_conjunto(a) for a in s.args)
    if isinstance(s, sp.Intersection):
        return " ∩ ".join(_fmt_conjunto(a) for a in s.args)
    if isinstance(s, sp.FiniteSet):
        try:
            elems = sorted(s.args, key=lambda a: float(a))
        except Exception:
            elems = list(s.args)
        return "{" + ", ".join(_fmt_num(a) for a in elems) + "}"
    if isinstance(s, sp.Complement):
        return f"{_fmt_conjunto(s.args[0])} \\ {_fmt_excluidos(s.args[1])}"
    if isinstance(s, sp.ImageSet):
        lam = s.lamda
        n = sp.Symbol("n")
        cuerpo = lam.expr.subs(lam.variables[0], n)
        return "{" + _fmt_expr(cuerpo) + " : n ∈ ℤ}"
    raise ValueError("Conjunto sin formato")


def _fmt_dominio(dom) -> str:
    if dom is None:
        return "Revisar en el gráfico"
    try:
        return _fmt_conjunto(dom)
    except Exception:
        return _fmt_expr(dom).replace("oo", "∞")

def _fmt_recta(m: float, b: float) -> str:
    if abs(m) < 1e-12:
        return f"y = {_r(b)}"
    pendiente = "" if abs(m - 1) < 1e-12 else ("-" if abs(m + 1) < 1e-12 else _r(m))
    txt = f"y = {pendiente}x"
    if abs(b) >= 0.005:
        txt += f" {'+' if b > 0 else '-'} {_r(abs(b))}"
    return txt


def _corto(expr, limite: int = 140) -> str:
    txt = _fmt_expr(expr)
    return txt if len(txt) <= limite else txt[: limite - 1] + "…"


def _lista(valores, vacio="ninguno") -> str:
    if not valores:
        return vacio
    return ", ".join(_r(v) for v in valores[:MAX_MOSTRAR]) + (" …" if len(valores) > MAX_MOSTRAR else "")


