import flet as ft

# Teclas del teclado físico que insertan un texto directamente.
TECLAS_DIRECTAS = {
    "Numpad Add": "+",
    "Numpad Subtract": "-",
    "Numpad Multiply": "*",
    "Numpad Divide": "/",
    "Numpad Decimal": ".",
    "Space": " ",
    **{f"Numpad {d}": str(d) for d in range(10)},
}
# Combinaciones con Shift en distribución de teclado estadounidense.
SHIFT_US = {"9": "(", "0": ")", "6": "^", "8": "*", "=": "+"}
CARACTERES_PERMITIDOS = "0123456789.+-*/^(), "


def crear_modulo_teclado(
    page: ft.Page,
    estado: dict,
    visor: ft.TextField,
    btn_toggle_teclado: ft.IconButton,
    on_ejecutar_analisis,
):
    """Construye el teclado en pantalla, la edición del visor y el manejo del teclado físico."""

    teclado_panel = ft.Container(
        bgcolor="#16202C",
        border_radius=14,
        padding=8,
        visible=True,
    )

    def renderizar_visor():
        txt = estado["texto_crudo"]
        pos = max(0, min(estado["cursor"], len(txt)))
        estado["cursor"] = pos
        if estado["teclado_visible"]:
            visor.value = txt[:pos] + "│" + txt[pos:]
        else:
            visor.value = txt

    def actualizar_visibilidad_teclado(visible: bool):
        estado["teclado_visible"] = visible
        teclado_panel.visible = visible
        btn_toggle_teclado.icon = (
            ft.Icons.KEYBOARD_ARROW_DOWN if visible else ft.Icons.KEYBOARD
        )
        renderizar_visor()
        page.update()

    def mostrar_teclado(e=None):
        if not estado["teclado_visible"]:
            actualizar_visibilidad_teclado(True)

    def ocultar_teclado(e=None):
        if estado["teclado_visible"]:
            actualizar_visibilidad_teclado(False)

    def alternar_teclado(e=None):
        actualizar_visibilidad_teclado(not estado["teclado_visible"])

    visor.on_click = lambda e: mostrar_teclado()
    btn_toggle_teclado.on_click = alternar_teclado

    def insertar(token: str, retroceso_cursor: int = 0):
        mostrar_teclado()
        txt = estado["texto_crudo"]
        pos = estado["cursor"]
        estado["texto_crudo"] = txt[:pos] + token + txt[pos:]
        estado["cursor"] = pos + len(token) - retroceso_cursor
        renderizar_visor()
        visor.update()

    def mover_cursor(delta: int):
        mostrar_teclado()
        nuevo = estado["cursor"] + delta
        estado["cursor"] = max(0, min(nuevo, len(estado["texto_crudo"])))
        renderizar_visor()
        visor.update()

    def cursor_a(pos: int):
        mostrar_teclado()
        estado["cursor"] = max(0, min(pos, len(estado["texto_crudo"])))
        renderizar_visor()
        visor.update()

    def borrar_uno(e=None):
        mostrar_teclado()
        txt = estado["texto_crudo"]
        pos = estado["cursor"]
        if pos > 0:
            estado["texto_crudo"] = txt[: pos - 1] + txt[pos:]
            estado["cursor"] = pos - 1
            renderizar_visor()
            visor.update()

    def borrar_adelante(e=None):
        mostrar_teclado()
        txt = estado["texto_crudo"]
        pos = estado["cursor"]
        if pos < len(txt):
            estado["texto_crudo"] = txt[:pos] + txt[pos + 1:]
            renderizar_visor()
            visor.update()

    def limpiar_todo(e=None):
        mostrar_teclado()
        estado["texto_crudo"] = ""
        estado["cursor"] = 0
        renderizar_visor()
        visor.update()

    def insertar_ans(e=None):
        ans_val = estado["ans"]
        necesita_parentesis = any(op in ans_val for op in "+-*/^×÷²³ ")
        insertar(f"({ans_val})" if necesita_parentesis else ans_val)

    def manejar_tecla_fisica(e: ft.KeyboardEvent):
        if estado["campo_activo"]:
            return
        k = e.key
        if k == "Escape":
            ocultar_teclado()
        elif k == "Arrow Left":
            mover_cursor(-1)
        elif k == "Arrow Right":
            mover_cursor(1)
        elif k == "Home":
            cursor_a(0)
        elif k == "End":
            cursor_a(len(estado["texto_crudo"]))
        elif k == "Backspace":
            borrar_uno()
        elif k == "Delete":
            borrar_adelante()
        elif k in ("Enter", "Numpad Enter"):
            on_ejecutar_analisis()
        elif k in TECLAS_DIRECTAS:
            insertar(TECLAS_DIRECTAS[k])
        elif getattr(e, "ctrl", False) or getattr(e, "meta", False) or getattr(e, "alt", False):
            return
        elif len(k) == 1:
            if getattr(e, "shift", False) and k in SHIFT_US:
                insertar(SHIFT_US[k])
            elif k.isalpha():
                insertar(k.lower())
            elif k in CARACTERES_PERMITIDOS:
                insertar(k)

    def tecla(
        etiqueta: str,
        valor: str = None,
        bg: str = "#334155",
        fg: str = "#FFFFFF",
        on_click=None,
        retroceso: int = 0,
    ):
        tok = etiqueta if valor is None else valor
        return ft.Button(
            etiqueta,
            expand=True,
            style=ft.ButtonStyle(
                bgcolor=bg,
                color=fg,
                shape=ft.RoundedRectangleBorder(radius=8),
                padding=ft.Padding.symmetric(vertical=9, horizontal=2),
            ),
            on_click=on_click or (lambda e, t=tok, r=retroceso: insertar(t, r)),
        )

    grid_123 = ft.Column(
        spacing=5,
        visible=True,
        controls=[
            ft.Row([
                tecla("x", bg="#1E293B"),
                tecla("π", bg="#1E293B"),
                tecla("e", bg="#1E293B"),
                tecla("7"),
                tecla("8"),
                tecla("9"),
                tecla("×", bg="#475569"),
                tecla("÷", bg="#475569"),
            ]),
            ft.Row([
                tecla("x²", "²", bg="#1E293B"),
                tecla("xⁿ", "^", bg="#1E293B"),
                tecla("√", "√(", bg="#1E293B"),
                tecla("4"),
                tecla("5"),
                tecla("6"),
                tecla("+", bg="#475569"),
                tecla("-", bg="#475569"),
            ]),
            ft.Row([
                tecla("|x|", "abs(", bg="#1E293B"),
                tecla("(", bg="#1E293B"),
                tecla(")", bg="#1E293B"),
                tecla("1"),
                tecla("2"),
                tecla("3"),
                tecla("CLR", bg="#64748B", on_click=limpiar_todo),
                tecla("⌫", bg="#DC2626", on_click=borrar_uno),
            ]),
            ft.Row([
                tecla("ans", bg="#475569", on_click=insertar_ans),
                tecla("0"),
                tecla("."),
                tecla("<", bg="#475569", on_click=lambda e: mover_cursor(-1)),
                tecla(">", bg="#475569", on_click=lambda e: mover_cursor(1)),
                tecla("↵", bg="#D97706", on_click=on_ejecutar_analisis),
            ]),
        ],
    )

    grid_fx = ft.Column(
        spacing=5,
        visible=False,
        controls=[
            ft.Row([
                tecla("sen", "sen("),
                tecla("cos", "cos("),
                tecla("tg", "tan("),
            ]),
            ft.Row([
                tecla("sen⁻¹", "arcsen("),
                tecla("cos⁻¹", "arccos("),
                tecla("tg⁻¹", "arctan("),
            ]),
            ft.Row([
                tecla("ln", "ln("),
                tecla("log₁₀", "log10("),
                tecla("logₐ", "(ln()/ln())", retroceso=7),
            ]),
            ft.Row([
                tecla("eˣ", "e^("),
                tecla("10ˣ", "10^("),
                tecla("ⁿ√", "()^(1/)", retroceso=6),
            ]),
            ft.Row([
                tecla("(", bg="#1E293B"),
                tecla(")", bg="#1E293B"),
                tecla("<", bg="#475569", on_click=lambda e: mover_cursor(-1)),
                tecla(">", bg="#475569", on_click=lambda e: mover_cursor(1)),
                tecla("⌫", bg="#DC2626", on_click=borrar_uno),
                tecla("↵", bg="#D97706", on_click=on_ejecutar_analisis),
            ]),
        ],
    )

    def estilo_pestana(activa: bool):
        return ft.ButtonStyle(
            bgcolor="#7C3AED" if activa else "#25374D",
            color="#FFFFFF",
            shape=ft.RoundedRectangleBorder(radius=16),
            padding=ft.Padding.symmetric(vertical=6, horizontal=14),
        )

    def cambiar_pestana(nombre: str):
        estado["pestana"] = nombre
        grid_123.visible = nombre == "123"
        grid_fx.visible = nombre == "f(x)"
        btn_tab_123.style = estilo_pestana(nombre == "123")
        btn_tab_fx.style = estilo_pestana(nombre == "f(x)")
        teclado_panel.update()

    btn_tab_123 = ft.Button(
        "123",
        style=estilo_pestana(True),
        on_click=lambda e: cambiar_pestana("123"),
    )
    btn_tab_fx = ft.Button(
        "f(x)",
        style=estilo_pestana(False),
        on_click=lambda e: cambiar_pestana("f(x)"),
    )

    teclado_panel.content = ft.Column(
        spacing=6,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(spacing=6, controls=[btn_tab_123, btn_tab_fx]),
                    ft.IconButton(
                        icon=ft.Icons.KEYBOARD_ARROW_DOWN,
                        icon_color="#CBD5E1",
                        tooltip="Ocultar teclado",
                        on_click=ocultar_teclado,
                    ),
                ],
            ),
            grid_123,
            grid_fx,
        ],
    )

    return {
        "teclado_panel": teclado_panel,
        "renderizar_visor": renderizar_visor,
        "ocultar_teclado": ocultar_teclado,
        "manejar_tecla_fisica": manejar_tecla_fisica,
    }
