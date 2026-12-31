from .formato import _corto, _lista, _r
from .tiempo import MAX_MOSTRAR

def _construir_pasos(
    f, f1, f2, dominio_txt, simetria_txt, y0, raices_x, xs_criticos,
    criticos, xs_f2, inflexiones, crece_txt, decrece_txt,
    arriba_txt, abajo_txt, asintotas_txt, x_min, x_max,
):
    """Lista de (titulo, texto) que explica cómo se obtiene cada propiedad."""
    rango = f"[{_r(x_min)}, {_r(x_max)}]"
    pasos = [
        ("1. La función", f"f(x) = {_corto(f)}"),
        (
            "2. Dominio",
            "Se buscan los valores de x donde f está definida: sin dividir "
            "entre cero, sin raíces pares de negativos y sin logaritmos de "
            f"números no positivos.\nResultado: {dominio_txt}",
        ),
        (
            "3. Simetría",
            "Se compara f(−x) con f(x). Si son iguales la función es par; "
            "si f(−x) = −f(x) es impar.\n"
            f"Resultado: {simetria_txt}",
        ),
        (
            "4. Interceptos",
            "Con el eje Y: se evalúa f(0). "
            + (f"Da {_r(y0)}." if y0 is not None else "No está definida en x = 0.")
            + f"\nCon el eje X: se resuelve f(x) = 0 dentro de {rango}. "
            f"Raíces: {_lista(raices_x)}.",
        ),
        (
            "5. Primera derivada",
            f"f′(x) = {_corto(f1)}\n"
            f"Se resuelve f′(x) = 0 y salen los puntos críticos: {_lista(xs_criticos)}.\n"
            "Si f′ > 0 la función crece y si f′ < 0 decrece.\n"
            f"Crece en: {crece_txt}\nDecrece en: {decrece_txt}",
        ),
    ]
    if criticos:
        detalle = "; ".join(f"x = {_r(a)}: {t}" for a, _b, t in criticos[:MAX_MOSTRAR])
        pasos.append((
            "6. Clasificar los puntos críticos",
            "Criterio de la primera derivada: si f′ pasa de + a − hay un "
            "máximo; de − a +, un mínimo; si no cambia de signo, no hay ninguno.\n"
            + detalle,
        ))
    pasos.append((
        "7. Segunda derivada",
        f"f″(x) = {_corto(f2)}\n"
        f"Se resuelve f″(x) = 0: {_lista(xs_f2)}. Solo son puntos de inflexión "
        "los que cambian el signo de f″.\n"
        f"Inflexiones: {', '.join('x = ' + _r(a) for a, _b in inflexiones[:MAX_MOSTRAR]) or 'ninguna'}.\n"
        f"Cóncava hacia arriba (f″ > 0): {arriba_txt}\n"
        f"Cóncava hacia abajo (f″ < 0): {abajo_txt}",
    ))
    pasos.append((
        "8. Asíntotas",
        "Verticales: puntos donde la función crece sin límite al acercarse "
        "por un lado. Horizontales y oblicuas: límites cuando x → ±∞ "
        "(m = lím f(x)/x y b = lím [f(x) − m·x]).\n" + asintotas_txt,
    ))
    return pasos
