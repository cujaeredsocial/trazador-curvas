import math
import flet as ft
import flet.canvas as cv

ANCHO_MIN, ANCHO_MAX = 0.2, 2000.0  # ancho permitido de la ventana en X


def paso_bonito(rango: float, objetivo: int = 8) -> float:
    """Paso de cuadrícula 1, 2 o 5 × 10^k para unas ~`objetivo` divisiones."""
    if not math.isfinite(rango) or rango <= 0:
        return 1.0
    crudo = rango / objetivo
    magnitud = 10 ** math.floor(math.log10(crudo))
    for m in (1, 2, 5, 10):
        if crudo <= m * magnitud:
            return m * magnitud
    return 10 * magnitud


def fmt_eje(v: float) -> str:
    v = round(v, 10)
    if v == 0:
        return "0"
    return f"{v:g}"


def fmt_num(v: float) -> str:
    r = round(v, 3)
    return "0" if r == 0 else f"{r:g}"


def alto_para(ancho: float) -> float:
    """Lienzo casi cuadrado para que las pendientes se aprecien bien."""
    return max(250.0, min(ancho * 0.95, 440.0))


# --- Lectura tolerante de eventos de gestos (cambia entre versiones de Flet) ---
def pos_local(e):
    p = getattr(e, "local_position", None)
    if p is not None:
        return p.x, p.y
    return getattr(e, "local_x", 0.0), getattr(e, "local_y", 0.0)


def delta_local(e):
    d = getattr(e, "local_delta", None)
    if d is not None:
        return d.x, d.y
    return getattr(e, "delta_x", 0.0), getattr(e, "delta_y", 0.0)


def delta_scroll(e):
    d = getattr(e, "scroll_delta", None)
    if d is not None:
        return d.y
    return getattr(e, "scroll_delta_y", 0.0)


def crear_modulo_grafica(page: ft.Page, estado: dict, on_ejecutar_analisis):
    """Construye el lienzo, la barra de vista y todas las funciones de dibujo e interacción."""

    tf_xmin = ft.TextField(
        label="x mín", value="-6", width=92, dense=True, text_size=14,
        bgcolor="#FFFFFF", color="#111827", border_radius=10,
        keyboard_type=ft.KeyboardType.NUMBER,
    )
    tf_xmax = ft.TextField(
        label="x máx", value="6", width=92, dense=True, text_size=14,
        bgcolor="#FFFFFF", color="#111827", border_radius=10,
        keyboard_type=ft.KeyboardType.NUMBER,
    )
    lbl_punto = ft.Text(
        "Toca la curva para ver las coordenadas de un punto.",
        color="#CBD5E1",
        size=13,
    )

    def mitad_vertical() -> float:
        w = max(estado["ancho"], 1)
        h = max(estado["alto"], 1)
        return (estado["x_max"] - estado["x_min"]) / 2.0 * h / w

    def calcular_rango_y(puntos, marcas=None):
        mitad = mitad_vertical()
        if estado["manual"]:
            c = estado["y_centro"]
            return c - mitad, c + mitad

        marcas = marcas or {}
        lineal = marcas.get("lineal")
        if lineal is not None:
            pm, pb = lineal
            v1 = pm * estado["x_min"] + pb
            v2 = pm * estado["x_max"] + pb
            bajo, alto = min(v1, v2), max(v1, v2)
            c = 0.0
            if alto < -mitad:
                c = alto
            elif bajo > mitad:
                c = bajo
            return c - mitad, c + mitad

        claves = [0.0]
        for _, yc, _t in marcas.get("criticos", []):
            claves.append(yc)
        for _, yi in marcas.get("inflexion", []):
            claves.append(yi)
        y_origen = marcas.get("y_origen")
        if y_origen is not None:
            claves.append(y_origen)
        y_lo = min(-mitad, min(claves))
        y_hi = max(mitad, max(claves))
        if y_hi - y_lo > mitad * 2:
            margen = (y_hi - y_lo) * 0.1
            y_lo, y_hi = y_lo - margen, y_hi + margen
        return y_lo, y_hi

    def a_pantalla(xv: float, yv: float, w: float, h: float):
        y_lo, y_hi = estado["y_min"], estado["y_max"]
        x_min, x_max = estado["x_min"], estado["x_max"]
        ancho_x = (x_max - x_min) or 1e-12
        ancho_y = (y_hi - y_lo) or 1e-12
        px = ((xv - x_min) / ancho_x) * w
        py = h - ((yv - y_lo) / ancho_y) * h
        return px, py

    def dibujar_grafica():
        w = estado["ancho"]
        h = estado["alto"]
        x_min, x_max = estado["x_min"], estado["x_max"]
        y_lo, y_hi = estado["y_min"], estado["y_max"]
        shapes = [cv.Rect(0, 0, w, h, paint=ft.Paint(color="#FFFFFF"))]
        estilo_etiqueta = ft.TextStyle(size=9, color="#6B7280")
        pintura_cuadricula = ft.Paint(color="#E5E7EB", stroke_width=1)

        px0, py0 = a_pantalla(0, 0, w, h)
        y_etiquetas_x = min(max(py0 + 2, 2), h - 12)
        x_etiquetas_y = min(max(px0 + 3, 2), w - 28)

        paso_x = paso_bonito(x_max - x_min, 12)
        gx = math.ceil(x_min / paso_x) * paso_x
        while gx <= x_max + 1e-9:
            px, _ = a_pantalla(gx, 0, w, h)
            shapes.append(cv.Line(px, 0, px, h, paint=pintura_cuadricula))
            if abs(gx) > paso_x * 1e-6 and 4 < px < w - 10:
                shapes.append(cv.Text(px + 2, y_etiquetas_x, fmt_eje(gx), estilo_etiqueta))
            gx += paso_x

        paso_y = paso_bonito(y_hi - y_lo, 8)
        gy = math.ceil(y_lo / paso_y) * paso_y
        while gy <= y_hi + 1e-9:
            _, py = a_pantalla(0, gy, w, h)
            shapes.append(cv.Line(0, py, w, py, paint=pintura_cuadricula))
            if abs(gy) > paso_y * 1e-6 and 6 < py < h - 6:
                shapes.append(cv.Text(x_etiquetas_y, py - 11, fmt_eje(gy), estilo_etiqueta))
            gy += paso_y

        if 0 <= py0 <= h:
            shapes.append(cv.Line(0, py0, w, py0, paint=ft.Paint(color="#111827", stroke_width=1.8)))
        if 0 <= px0 <= w:
            shapes.append(cv.Line(px0, 0, px0, h, paint=ft.Paint(color="#111827", stroke_width=1.8)))
        if 0 <= px0 <= w and 0 <= py0 <= h:
            shapes.append(cv.Text(px0 + 3, py0 + 2, "0", estilo_etiqueta))

        marcas = estado["marcas"] or {}

        pintura_asintota = ft.Paint(color="#F97316", stroke_width=1.5, stroke_dash_pattern=[6, 4])
        for xv in marcas.get("verticales", []):
            px, _ = a_pantalla(xv, 0, w, h)
            if 0 <= px <= w:
                shapes.append(cv.Line(px, 0, px, h, paint=pintura_asintota))
        pintura_recta = ft.Paint(color="#10B981", stroke_width=1.5, stroke_dash_pattern=[6, 4])
        for m, b, _ in marcas.get("otras", []):
            x1, y1 = a_pantalla(x_min, m * x_min + b, w, h)
            x2, y2 = a_pantalla(x_max, m * x_max + b, w, h)
            shapes.append(cv.Line(x1, y1, x2, y2, paint=pintura_recta))

        pintura_curva = ft.Paint(color="#2563EB", stroke_width=2.5)
        pts = estado["puntos"]
        for i in range(1, len(pts)):
            p1, p2 = pts[i - 1], pts[i]
            if p1 is not None and p2 is not None:
                x1, y1 = a_pantalla(p1[0], p1[1], w, h)
                x2, y2 = a_pantalla(p2[0], p2[1], w, h)
                shapes.append(cv.Line(x1, y1, x2, y2, paint=pintura_curva))

        lineal = marcas.get("lineal")
        if lineal is not None and abs(lineal[0]) > 1e-12:
            pm, pb = lineal
            ax, ay = a_pantalla(0, pb, w, h)
            bx, by = a_pantalla(1, pb, w, h)
            cx, cy = a_pantalla(1, pb + pm, w, h)
            pint_tri = ft.Paint(color="#F59E0B", stroke_width=2)
            shapes.append(cv.Line(ax, ay, bx, by, paint=pint_tri))
            shapes.append(cv.Line(bx, by, cx, cy, paint=pint_tri))
            estilo_tri = ft.TextStyle(size=11, color="#B45309", weight=ft.FontWeight.BOLD)
            shapes.append(cv.Text((ax + bx) / 2 - 3, ay + 3, "1", estilo_tri))
            shapes.append(cv.Text(bx + 4, (by + cy) / 2 - 6, fmt_num(pm), estilo_tri))

        colores_criticos = {"Máx": "#DC2626", "Mín": "#16A34A"}
        for xc, yc, tipo in marcas.get("criticos", []):
            px, py = a_pantalla(xc, yc, w, h)
            if 0 <= px <= w and 0 <= py <= h:
                color = colores_criticos.get(tipo, "#6B7280")
                shapes.append(cv.Circle(px, py, 4.5, paint=ft.Paint(color=color)))
        for xi, yi in marcas.get("inflexion", []):
            px, py = a_pantalla(xi, yi, w, h)
            if 0 <= px <= w and 0 <= py <= h:
                shapes.append(cv.Circle(px, py, 4.5, paint=ft.Paint(color="#9333EA")))

        sel = estado["sel"]
        if sel is not None:
            sx, sy = sel
            px, _ = a_pantalla(sx, 0, w, h)
            if sy is None:
                shapes.append(cv.Line(px, 0, px, h, paint=ft.Paint(color="#F59E0B", stroke_width=1.2)))
            else:
                px, py = a_pantalla(sx, sy, w, h)
                shapes.append(cv.Line(px, 0, px, h, paint=ft.Paint(color="#F59E0B", stroke_width=1.0)))
                shapes.append(cv.Circle(px, py, 6.5, paint=ft.Paint(color="#FFFFFF")))
                shapes.append(cv.Circle(px, py, 4.5, paint=ft.Paint(color="#F59E0B")))

        lienzo.width = w
        lienzo.shapes = shapes

    def al_redimensionar_lienzo(e):
        ancho = getattr(e, "width", None)
        if ancho and abs(ancho - estado["ancho"]) > 1:
            estado["ancho"] = ancho
            estado["alto"] = alto_para(ancho)
            lienzo.height = estado["alto"]
            caja_lienzo.height = estado["alto"]
            estado["y_min"], estado["y_max"] = calcular_rango_y(
                estado["puntos"], estado["marcas"]
            )
            dibujar_grafica()
            lienzo.update()

    lienzo = cv.Canvas(
        width=estado["ancho"],
        height=estado["alto"],
        expand=True,
        on_resize=al_redimensionar_lienzo,
        resize_interval=80,
    )

    caja_lienzo = ft.Container(
        border_radius=12,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        height=estado["alto"],
        content=ft.Row([lienzo], spacing=0),
    )

    def refrescar_campos_rango():
        tf_xmin.value = fmt_num(estado["x_min"])
        tf_xmax.value = fmt_num(estado["x_max"])

    def poner_foco(valor: bool):
        def f(e):
            estado["campo_activo"] = valor
        return f

    for campo in (tf_xmin, tf_xmax):
        campo.on_focus = poner_foco(True)
        campo.on_blur = poner_foco(False)

    def pasar_a_manual():
        if not estado["manual"]:
            estado["y_centro"] = (estado["y_min"] + estado["y_max"]) / 2.0
            estado["manual"] = True

    def redibujar_rapido(completo: bool = False):
        tr = estado["trazador"]
        if tr is not None:
            try:
                estado["puntos"] = tr(estado["x_min"], estado["x_max"])["puntos"]
            except Exception:
                pass
        estado["y_min"], estado["y_max"] = calcular_rango_y(estado["puntos"], estado["marcas"])
        refrescar_campos_rango()
        dibujar_grafica()
        page.update()
        if completo:
            on_ejecutar_analisis(ocultar=False)

    def zoom(factor: float, centro_x: float = None):
        pasar_a_manual()
        xr = estado["x_max"] - estado["x_min"]
        nuevo = min(max(xr * factor, ANCHO_MIN), ANCHO_MAX)
        c = (estado["x_min"] + estado["x_max"]) / 2.0 if centro_x is None else centro_x
        t = (c - estado["x_min"]) / xr
        estado["x_min"] = c - t * nuevo
        estado["x_max"] = estado["x_min"] + nuevo
        redibujar_rapido(completo=True)

    def restablecer_vista(e=None):
        estado["x_min"], estado["x_max"] = -6.0, 6.0
        estado["manual"] = False
        estado["y_centro"] = 0.0
        estado["sel"] = None
        lbl_punto.value = "Toca la curva para ver las coordenadas de un punto."
        redibujar_rapido(completo=True)

    def aplicar_rango(e=None):
        try:
            a = float(tf_xmin.value.replace(",", ".").strip())
            b = float(tf_xmax.value.replace(",", ".").strip())
        except Exception:
            lbl_punto.value = "Rango no válido: escribe números."
            lbl_punto.update()
            return
        if not (math.isfinite(a) and math.isfinite(b)) or not (ANCHO_MIN <= b - a <= ANCHO_MAX):
            lbl_punto.value = f"Rango no válido: la ventana debe medir entre {ANCHO_MIN:g} y {ANCHO_MAX:g}."
            lbl_punto.update()
            return
        estado["x_min"], estado["x_max"] = a, b
        estado["manual"] = False
        estado["y_centro"] = 0.0
        estado["sel"] = None
        redibujar_rapido(completo=True)

    tf_xmin.on_submit = aplicar_rango
    tf_xmax.on_submit = aplicar_rango

    def arrastrar(e):
        dx, dy = delta_local(e)
        w, h = max(estado["ancho"], 1), max(estado["alto"], 1)
        pasar_a_manual()
        xr = estado["x_max"] - estado["x_min"]
        yr = 2 * mitad_vertical()
        estado["x_min"] -= dx * xr / w
        estado["x_max"] -= dx * xr / w
        estado["y_centro"] += dy * yr / h
        redibujar_rapido()

    def fin_arrastre(e=None):
        on_ejecutar_analisis(ocultar=False)

    def rueda(e):
        dy = delta_scroll(e)
        if not dy:
            return
        factor = 1.15 if dy > 0 else 1 / 1.15
        cx = None
        try:
            px, _ = pos_local(e)
            if px:
                xr = estado["x_max"] - estado["x_min"]
                cx = estado["x_min"] + px / max(estado["ancho"], 1) * xr
        except Exception:
            cx = None
        zoom(factor, cx)

    def tocar(e):
        px, _ = pos_local(e)
        w = max(estado["ancho"], 1)
        xv = estado["x_min"] + px / w * (estado["x_max"] - estado["x_min"])
        validos = [p for p in estado["puntos"] if p is not None]
        if validos:
            cercano = min(validos, key=lambda p: abs(p[0] - xv))
            paso = (estado["x_max"] - estado["x_min"]) / 600.0
            if abs(cercano[0] - xv) <= paso * 2:
                estado["sel"] = (cercano[0], cercano[1])
                lbl_punto.value = f"Punto: x = {fmt_num(cercano[0])}, y = {fmt_num(cercano[1])}"
            else:
                estado["sel"] = (xv, None)
                lbl_punto.value = f"x = {fmt_num(xv)}: la función no está definida (o se sale de la gráfica)."
        else:
            estado["sel"] = (xv, None)
            lbl_punto.value = f"x = {fmt_num(xv)}: sin datos."
        dibujar_grafica()
        page.update()

    zona_grafica = ft.GestureDetector(
        drag_interval=30,
        on_tap_down=tocar,
        on_pan_update=arrastrar,
        on_pan_end=fin_arrastre,
        on_scroll=rueda,
        content=caja_lienzo,
    )

    barra_vista = ft.Row(
        wrap=True,
        spacing=6,
        run_spacing=6,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            tf_xmin,
            tf_xmax,
            ft.IconButton(ft.Icons.CHECK, icon_color="#FFFFFF", bgcolor="#7C3AED",
                          tooltip="Aplicar rango", on_click=aplicar_rango),
            ft.IconButton(ft.Icons.ZOOM_IN, icon_color="#FFFFFF", bgcolor="#25374D",
                          tooltip="Acercar", on_click=lambda e: zoom(1 / 1.5)),
            ft.IconButton(ft.Icons.ZOOM_OUT, icon_color="#FFFFFF", bgcolor="#25374D",
                          tooltip="Alejar", on_click=lambda e: zoom(1.5)),
            ft.IconButton(ft.Icons.RESTART_ALT, icon_color="#FFFFFF", bgcolor="#25374D",
                          tooltip="Restablecer vista", on_click=restablecer_vista),
        ],
    )

    return {
        "zona_grafica": zona_grafica,
        "lbl_punto": lbl_punto,
        "barra_vista": barra_vista,
        "dibujar_grafica": dibujar_grafica,
        "calcular_rango_y": calcular_rango_y,
    }
