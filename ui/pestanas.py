import flet as ft

ACERCA_DE_TEXTO = """
>> CURVAE
    - Herramienta de análisis y graficación matemática desarrollada como proyecto académico estudiantil.

>> Equipo de desarrollo:
    - Alayn Carrillo Hernández
    - Oscar Manuel Reyes Mora
    - David Alejandro Benítez Nuñez

>> Institución:
    Universidad Tecnológica de La Habana "José Antonio Echeverría" (CUJAE).

>> 2026 - Desarrollo con fines académicos y educativos. Todos los derechos reservados.
"""


def crear_tarjeta(titulo: str, inicial: str = "—"):
    txt = ft.Text(inicial, color="#E5E7EB", size=13)
    tarjeta = ft.Container(
        bgcolor="#25374D",
        border_radius=12,
        padding=12,
        expand=True,
        content=ft.Column(
            spacing=4,
            controls=[
                ft.Text(f"✓ {titulo}", color="#7DD3FC", size=14, weight=ft.FontWeight.BOLD),
                txt,
            ],
        ),
    )
    return tarjeta, txt


def seccion_plegable(titulo: str, contenido: ft.Control, abierta: bool = False):
    icono = ft.Icon(
        ft.Icons.EXPAND_LESS if abierta else ft.Icons.EXPAND_MORE,
        color="#7DD3FC",
    )
    cuerpo = ft.Container(content=contenido, visible=abierta, padding=ft.Padding.only(top=6))

    def alternar(e):
        cuerpo.visible = not cuerpo.visible
        icono.icon = ft.Icons.EXPAND_LESS if cuerpo.visible else ft.Icons.EXPAND_MORE
        cuerpo.update()
        icono.update()

    cabecera = ft.Container(
        on_click=alternar,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text(titulo, color="#7DD3FC", size=15, weight=ft.FontWeight.BOLD),
                icono,
            ],
        ),
    )
    return ft.Container(
        bgcolor="#25374D",
        border_radius=12,
        padding=12,
        content=ft.Column(spacing=0, controls=[cabecera, cuerpo]),
    )


def crear_tarjetas_propiedades():
    t_dom, v_dom = crear_tarjeta("Dominio")
    t_sim, v_sim = crear_tarjeta("Simetría")
    t_int, v_int = crear_tarjeta("Interceptos")
    t_mon, v_mon = crear_tarjeta("Monotonía")
    t_con, v_con = crear_tarjeta("Concavidad")
    t_cri, v_cri = crear_tarjeta("Puntos Críticos")
    t_inf, v_inf = crear_tarjeta("Puntos de Inflexión")
    t_asi, v_asi = crear_tarjeta("Asíntotas")
    tarjetas = {
        "t_dom": t_dom, "v_dom": v_dom,
        "t_sim": t_sim, "v_sim": v_sim,
        "t_int": t_int, "v_int": v_int,
        "t_mon": t_mon, "v_mon": v_mon,
        "t_con": t_con, "v_con": v_con,
        "t_cri": t_cri, "v_cri": v_cri,
        "t_inf": t_inf, "v_inf": v_inf,
        "t_asi": t_asi, "v_asi": v_asi,
    }
    valores = [v_dom, v_sim, v_int, v_mon, v_con, v_cri, v_inf, v_asi]
    return tarjetas, valores


def crear_panel_pasos():
    col_pasos = ft.Column(
        spacing=8,
        controls=[ft.Text("Aún no hay análisis.", color="#E5E7EB", size=13)],
    )
    panel_pasos = seccion_plegable("Procedimiento paso a paso", col_pasos)

    def mostrar_pasos(pasos):
        controles = []
        for titulo, texto in pasos:
            controles.append(ft.Text(titulo, color="#FFFFFF", size=13, weight=ft.FontWeight.BOLD))
            controles.append(ft.Text(texto, color="#E5E7EB", size=13, selectable=True))
        col_pasos.controls = controles or [ft.Text("Sin datos.", color="#E5E7EB", size=13)]

    return panel_pasos, col_pasos, mostrar_pasos


def crear_panel_acerca_de():
    contenido = ft.Column(
        scroll=ft.ScrollMode.AUTO,
        height=350,
        controls=[
            ft.Text(ACERCA_DE_TEXTO, color="#E5E7EB", size=13, selectable=True)
        ],
    )
    return seccion_plegable("Acerca de", contenido)


def crear_panel_historial(on_seleccionar, on_borrar):
    fila_historial = ft.Row(wrap=True, spacing=6, run_spacing=6)
    texto_vacio = ft.Text("Aún no hay funciones guardadas.", color="#9CA3AF", size=13)
    btn_borrar = ft.TextButton(
        "Borrar historial",
        style=ft.ButtonStyle(color="#FCA5A5"),
        on_click=on_borrar,
    )
    col_historial = ft.Column(
        spacing=6,
        controls=[texto_vacio, fila_historial, btn_borrar],
    )
    panel = seccion_plegable("Historial", col_historial)

    def refrescar_historial(historial: list[str]):
        texto_vacio.visible = not historial
        btn_borrar.visible = bool(historial)
        fila_historial.controls = [
            ft.Container(
                bgcolor="#334155",
                border_radius=16,
                padding=ft.Padding.symmetric(vertical=5, horizontal=10),
                on_click=lambda e, ex=ex: on_seleccionar(ex),
                content=ft.Text(ex, color="#FFFFFF", size=13),
            )
            for ex in historial
        ]

    return panel, refrescar_historial
