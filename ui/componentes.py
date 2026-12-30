import flet as ft


def crear_visor():
    return ft.TextField(
        value="x³ - 4x + 2│",
        prefix=ft.Text("f(x) = ", size=17, color="#111827", weight=ft.FontWeight.BOLD),
        read_only=True,
        bgcolor="#FFFFFF",
        color="#111827",
        border_radius=12,
        text_size=18,
        expand=True,
    )


def crear_btn_toggle_teclado():
    return ft.IconButton(
        icon=ft.Icons.KEYBOARD_ARROW_DOWN,
        icon_color="#FFFFFF",
        bgcolor="#25374D",
        tooltip="Ocultar / mostrar teclado",
    )


def crear_indicador():
    return ft.Row(
        visible=False,
        spacing=8,
        controls=[
            ft.ProgressRing(width=16, height=16, stroke_width=2, color="#7DD3FC"),
            ft.Text("Calculando…", color="#CBD5E1", size=13),
        ],
    )
