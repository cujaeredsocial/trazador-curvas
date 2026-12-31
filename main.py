import threading
import flet as ft

from HISTORIAL.historial import MAX_HISTORIAL, cargar_historial, guardar_historial
from Logica import analizar_curva, crear_trazador
from ui.componentes import crear_btn_toggle_teclado, crear_indicador, crear_visor
from ui.grafica import alto_para, crear_modulo_grafica
from ui.pestanas import (
    crear_panel_acerca_de,
    crear_panel_historial,
    crear_panel_pasos,
    crear_tarjetas_propiedades,
)
from ui.teclado import crear_modulo_teclado


def main(page: ft.Page):
    page.title = "Curvae"
    page.bgcolor = "#1B2838"
    page.padding = 12

    ancho_inicial = max(200, (getattr(page, "width", None) or 384) - 2 * 12)
    alto_lienzo = alto_para(ancho_inicial)

    estado = {
        "x_min": -6.0,
        "x_max": 6.0,
        "y_min": -6.0,
        "y_max": 6.0,
        "y_centro": 0.0,
        "manual": False,
        "puntos": [],
        "marcas": {},
        "sel": None,
        "trazador": None,
        "ancho": ancho_inicial,
        "alto": alto_lienzo,
        "ocupado": False,
        "pendiente": False,
        "campo_activo": False,
        "teclado_visible": True,
        "pestana": "123",
        "texto_crudo": "x³ - 4x + 2",
        "cursor": len("x³ - 4x + 2"),
        "ans": "0",
        "historial": cargar_historial(),
    }

    visor = crear_visor()
    btn_toggle_teclado = crear_btn_toggle_teclado()
    indicador = crear_indicador()

    tarjetas, valores_tarjetas = crear_tarjetas_propiedades()
    panel_pasos, col_pasos, mostrar_pasos = crear_panel_pasos()
    panel_datos = crear_panel_acerca_de()

    def ejecutar_analisis(e=None, ocultar: bool = True):
        if estado["ocupado"]:
            estado["pendiente"] = True
            return
        estado["ocupado"] = True
        expr_actual = estado["texto_crudo"].strip()
        ventana = (estado["x_min"], estado["x_max"])
        indicador.visible = True
        if ocultar:
            teclado["ocultar_teclado"]()
        page.update()

        def trabajo():
            res, err = None, None
            try:
                res = analizar_curva(expr_actual, ventana[0], ventana[1])
            except Exception as ex:
                err = ex
            aplicar_resultado(expr_actual, res, err, ventana)

        if hasattr(page, "run_thread"):
            page.run_thread(trabajo)
        else:
            threading.Thread(target=trabajo, daemon=True).start()

    grafica = crear_modulo_grafica(page, estado, ejecutar_analisis)
    teclado = crear_modulo_teclado(page, estado, visor, btn_toggle_teclado, ejecutar_analisis)

    page.on_keyboard_event = teclado["manejar_tecla_fisica"]
    page.on_view_pop = lambda e: teclado["ocultar_teclado"]() if estado["teclado_visible"] else None

    def cargar_desde_historial(expr: str):
        estado["texto_crudo"] = expr
        estado["cursor"] = len(expr)
        teclado["renderizar_visor"]()
        ejecutar_analisis()

    def borrar_historial(e=None):
        estado["historial"] = []
        guardar_historial([])
        refrescar_historial(estado["historial"])
        page.update()

    panel_historial, refrescar_historial = crear_panel_historial(
        on_seleccionar=cargar_desde_historial,
        on_borrar=borrar_historial,
    )

    def agregar_historial(expr: str):
        expr = expr.strip()
        if not expr:
            return
        hist = [h for h in estado["historial"] if h != expr]
        hist.insert(0, expr)
        estado["historial"] = hist[:MAX_HISTORIAL]
        guardar_historial(estado["historial"])
        refrescar_historial(estado["historial"])

    def aplicar_resultado(expr_actual, res, err, ventana):
        reintentar = False
        try:
            if err is None:
                if expr_actual != estado.get("expr_vista"):
                    estado["expr_vista"] = expr_actual
                    estado["manual"] = False
                    estado["y_centro"] = 0.0
                    estado["sel"] = None
                    grafica["lbl_punto"].value = "Toca la curva para ver las coordenadas de un punto."
                estado["puntos"] = res["puntos"]
                estado["marcas"] = res.get("marcas", {})
                try:
                    estado["trazador"] = crear_trazador(expr_actual)
                except Exception:
                    estado["trazador"] = None
                if expr_actual:
                    estado["ans"] = expr_actual
                    agregar_historial(expr_actual)
                tarjetas["v_dom"].value = res["dominio"]
                tarjetas["v_sim"].value = res["simetria"]
                tarjetas["v_int"].value = res["interceptos"]
                tarjetas["v_mon"].value = res["monotonia"]
                tarjetas["v_con"].value = res["concavidad"]
                tarjetas["v_cri"].value = res["criticos"]
                tarjetas["v_inf"].value = res["inflexion"]
                tarjetas["v_asi"].value = res["asintotas"]
                mostrar_pasos(res.get("pasos", []))
            else:
                estado["puntos"] = []
                estado["marcas"] = {}
                estado["trazador"] = None
                for v in valores_tarjetas:
                    v.value = "—"
                tarjetas["v_dom"].value = f"Revisa la expresión: {err}"
                col_pasos.controls = [
                    ft.Text("No hay análisis: revisa la expresión.", color="#E5E7EB", size=13)
                ]
            reintentar = estado["pendiente"] or ventana != (estado["x_min"], estado["x_max"])
            estado["y_min"], estado["y_max"] = grafica["calcular_rango_y"](
                estado["puntos"], estado["marcas"]
            )
            grafica["dibujar_grafica"]()
        finally:
            indicador.visible = False
            estado["ocupado"] = False
            estado["pendiente"] = False
            page.update()
        if reintentar:
            ejecutar_analisis(ocultar=False)

    refrescar_historial(estado["historial"])

    zona_superior = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Trazador de Curvas", color="#FFFFFF", size=20, weight=ft.FontWeight.BOLD),
                    indicador,
                ],
            ),
            grafica["zona_grafica"],
            grafica["lbl_punto"],
            grafica["barra_vista"],
            ft.Text("Propiedades de la Curva", color="#FFFFFF", size=17, weight=ft.FontWeight.BOLD),
            ft.Row([tarjetas["t_dom"], tarjetas["t_sim"]]),
            ft.Row([tarjetas["t_int"], tarjetas["t_mon"]]),
            ft.Row([tarjetas["t_con"], tarjetas["t_cri"]]),
            ft.Row([tarjetas["t_inf"], tarjetas["t_asi"]]),
            panel_pasos,
            panel_historial,
            panel_datos,
        ],
    )

    barra_inferior = ft.Column(
        spacing=6,
        controls=[
            ft.Row([visor, btn_toggle_teclado], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            teclado["teclado_panel"],
        ],
    )

    page.add(
        ft.Column(
            expand=True,
            spacing=8,
            controls=[zona_superior, barra_inferior],
        )
    )

    grafica["dibujar_grafica"]()
    page.update()
    ejecutar_analisis()


if __name__ == "__main__":
    ft.run(main)
