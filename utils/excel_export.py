# utils/excel_export.py
# Generador de plantilla Excel de banca para el usuario
# Requiere: openpyxl>=3.1.0

import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# ── Paleta de colores "LUCKY BOY" (Clean, Minimalist, B&W) ─────────────────
COLOR_HEADER_BG   = "F0F0F0"   # Gris claro — fondo de cabeceras
COLOR_HEADER_FONT = "000000"   # Negro — texto de cabeceras
COLOR_WIN         = "155724"   # Verde oscuro — ganancias
COLOR_LOSS        = "721C24"   # Rojo oscuro — pérdidas
COLOR_NEUTRAL     = "6C757D"   # Gris medio — pendiente
COLOR_SECTION_BG  = "FFFFFF"   # Blanco — fondo de secciones
COLOR_ALT_ROW     = "F8F9FA"   # Gris muy claro — fila alternada
COLOR_FONT_MAIN   = "000000"   # Negro
COLOR_FONT_LIGHT  = "495057"   # Gris oscuro
COLOR_BORDER      = "CCCCCC"   # Gris claro — bordes
COLOR_ACCENT      = "2C3E50"   # Azul oscuro — acentos


async def generate_bankroll_excel(
    user_data: dict,
    performance: dict,
    picks_history: list,
    output_dir: str = "tmp",
) -> str:
    """
    Genera un archivo Excel (.xlsx) personalizado con datos del usuario.
    Incluye fórmulas dinámicas de Excel y un gráfico de líneas interactivo en el Dashboard.

    Args:
        user_data:      Dict con datos del usuario.
        performance:    Dict con estadísticas.
        picks_history:  Lista de dicts con picks + apuestas del usuario.
        output_dir:     Directorio donde se guarda el archivo.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
        from openpyxl.chart import LineChart, Reference
        from openpyxl.chart.series import DataPoint
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise RuntimeError("openpyxl no está instalado.")

    os.makedirs(output_dir, exist_ok=True)

    username  = user_data.get("username") or f"user_{user_data['user_id']}"
    currency  = user_data.get("currency_symbol", "$")
    cur_code  = user_data.get("currency_code", "USD")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"banca_{username}_{timestamp}.xlsx"
    filepath  = os.path.join(output_dir, filename)

    # ── Formato de moneda para Excel ──────────────────────────────────────────
    if currency == "S/":
        num_fmt_money = '"S/"#,##0.00'
    elif currency == "R$":
        num_fmt_money = '"R$"#,##0.00'
    elif currency == "£":
        num_fmt_money = '"£"#,##0.00'
    elif currency == "€":
        num_fmt_money = '"€"#,##0.00'
    else:
        num_fmt_money = '"$"#,##0.00'
    num_fmt_pct   = "0.00%"
    num_fmt_odds  = "0.00"

    wb = Workbook()
    wb.remove(wb.active)

    # ── Estilos reutilizables ──────────────────────────────────────────────────
    def _font(bold=False, size=11, color=COLOR_FONT_MAIN, italic=False):
        return Font(name="Calibri", bold=bold, size=size, color=color, italic=italic)

    def _fill(color=COLOR_SECTION_BG):
        return PatternFill("solid", fgColor=color)

    def _align(h="center", v="center", wrap=False):
        return Alignment(horizontal=h, vertical=v, wrap_text=wrap)

    def _border(style="thin"):
        s = Side(style=style, color=COLOR_BORDER)
        return Border(left=s, right=s, top=s, bottom=s)

    def _thick_bottom():
        s = Side(style="medium", color=COLOR_ACCENT)
        return Border(bottom=s)

    # ────────────────────────────────────────────────────────────────────────────
    # HOJA 2: PICKS RECIBIDOS  (se crea ANTES que el Dashboard para que las
    # fórmulas del Dashboard puedan referenciar sus celdas)
    # ────────────────────────────────────────────────────────────────────────────
    ws2 = wb.create_sheet("Picks Recibidos")
    ws2.sheet_view.showGridLines = False

    headers2 = [
        ("Pick #",        8),
        ("Descripción",  44),
        ("Cuota",        10),
        ("Confianza %",  13),
        ("Apuesta Sug.", 15),
        ("Nivel Riesgo", 13),
        ("Resultado",    13),
        ("Profit/Loss",  15),
        ("Banca Inicio", 15),
        ("Fecha",        16),
    ]

    for col_idx, (header, width) in enumerate(headers2, start=1):
        col = get_column_letter(col_idx)
        ws2.column_dimensions[col].width = width
        cell = ws2.cell(row=1, column=col_idx, value=header.upper())
        cell.font  = _font(bold=True, size=10, color=COLOR_HEADER_FONT)
        cell.fill  = _fill(COLOR_HEADER_BG)
        cell.alignment = _align()
        cell.border    = _border()

    ws2.row_dimensions[1].height = 26
    ws2.freeze_panes = "A2"

    initial_bankroll = user_data.get("initial_bankroll") or 0.0

    for row_num, pick in enumerate(picks_history, start=2):
        result   = pick.get("result")
        odds     = pick.get("odds", 1.0) or 1.0
        risk     = pick.get("chosen_risk", "medio")
        bet_map  = {
            "bajo":  pick.get("low", 0) or 0,
            "medio": pick.get("mid", 0) or 0,
            "alto":  pick.get("high", 0) or 0,
        }
        bet_amt  = bet_map.get(risk, pick.get("mid", 0) or 0)
        created  = pick.get("created_at", "")[:10] if pick.get("created_at") else ""

        # Resultado como texto estándar para COUNTIF / IF fórmulas
        if result == "win":
            result_label = "WIN"
            result_color = COLOR_WIN
        elif result == "loss":
            result_label = "LOSS"
            result_color = COLOR_LOSS
        else:
            result_label = "PENDIENTE"
            result_color = COLOR_NEUTRAL

        is_alt   = row_num % 2 == 0
        bg_color = COLOR_ALT_ROW if is_alt else COLOR_SECTION_BG

        # Columna H (Profit/Loss) — fórmula Excel dinámica
        profit_formula = (
            f'=IF(G{row_num}="WIN", E{row_num}*(C{row_num}-1), '
            f'IF(G{row_num}="LOSS", -E{row_num}, 0))'
        )

        # Columna I (Banca Inicio) — fórmula Excel dinámica encadenada
        if row_num == 2:
            bankroll_formula = f"=Dashboard!B5"
        else:
            bankroll_formula = f"=I{row_num - 1}+H{row_num - 1}"

        row_data = [
            (pick.get("pick_id", ""),  None,           None),
            (pick.get("description",""), None,          None),
            (round(odds, 2),            num_fmt_odds,  None),
            (pick.get("confidence", 0) or 0,  "0\"%\"",None),
            (round(bet_amt, 2),         num_fmt_money, None),
            (risk.upper(),              None,           None),
            (result_label,              None,           result_color),
            (profit_formula,            num_fmt_money,  None),     # H — formula
            (bankroll_formula,          num_fmt_money,  None),     # I — formula
            (created,                   None,           None),
        ]

        for col_idx, (value, fmt, font_color) in enumerate(row_data, start=1):
            cell = ws2.cell(row=row_num, column=col_idx, value=value)
            cell.fill   = _fill(bg_color)
            cell.border = _border()
            fc = font_color or COLOR_FONT_MAIN
            bold = col_idx in (7, 8)
            cell.font = _font(bold=bold, size=10, color=fc)

            if col_idx == 2:
                cell.alignment = _align(h="left", wrap=True)
            else:
                cell.alignment = _align()

            if fmt:
                cell.number_format = fmt

        ws2.row_dimensions[row_num].height = 20

    last_data_row = max(len(picks_history) + 1, 2)  # at least row 2

    # ────────────────────────────────────────────────────────────────────────────
    # HOJA 3: EVOLUCIÓN  (datos para el gráfico)
    # ────────────────────────────────────────────────────────────────────────────
    ws3 = wb.create_sheet("Evolución")
    ws3.sheet_view.showGridLines = False

    for col_letter, header in [("A", "PICK #"), ("B", "BANCA ACUMULADA")]:
        cell = ws3[f"{col_letter}1"]
        cell.value     = header
        cell.font      = _font(bold=True, size=10)
        cell.fill      = _fill(COLOR_HEADER_BG)
        cell.border    = _border()
        cell.alignment = _align()

    ws3.column_dimensions["A"].width = 12
    ws3.column_dimensions["B"].width = 22

    # Fila de inicio (Pick 0 = banca inicial)
    ws3["A2"] = 0
    ws3["B2"] = f"=Dashboard!B5"
    ws3["A2"].font  = _font(size=10)
    ws3["B2"].font  = _font(size=10)
    ws3["B2"].number_format = num_fmt_money

    for i, pick in enumerate(picks_history, start=1):
        row = i + 2  # fila 3, 4, 5…
        ws3.cell(row=row, column=1, value=i).font = _font(size=10)
        # Banca acumulada = banca anterior + profit/loss del pick anterior en Picks Recibidos
        picks_row = i + 1  # pick row in ws2 (row 2 = first pick)
        bank_formula = f"=B{row - 1}+'Picks Recibidos'!H{picks_row}"
        bc = ws3.cell(row=row, column=2, value=bank_formula)
        bc.font = _font(size=10)
        bc.number_format = num_fmt_money

    evo_rows = len(picks_history) + 2  # rows 2..evo_rows in ws3

    # ────────────────────────────────────────────────────────────────────────────
    # HOJA 1: DASHBOARD
    # ────────────────────────────────────────────────────────────────────────────
    ws1 = wb.create_sheet("Dashboard", 0)  # insert at index 0 = first sheet
    ws1.sheet_view.showGridLines = False

    ws1.column_dimensions["A"].width = 2
    ws1.column_dimensions["B"].width = 24
    ws1.column_dimensions["C"].width = 24
    ws1.column_dimensions["D"].width = 24
    ws1.column_dimensions["E"].width = 24
    ws1.column_dimensions["F"].width = 2
    ws1.column_dimensions["G"].width = 2
    # Columns H-P for chart
    for col_letter in ["H","I","J","K","L","M","N","O","P"]:
        ws1.column_dimensions[col_letter].width = 8

    # ── Título ──
    ws1.merge_cells("B1:E1")
    tc = ws1["B1"]
    tc.value     = "REPORTE DE BANCA — LUCKY BOY"
    tc.font      = _font(bold=True, size=18, color=COLOR_ACCENT)
    tc.alignment = _align()
    ws1.row_dimensions[1].height = 44

    ws1.merge_cells("B2:E2")
    sc = ws1["B2"]
    sc.value     = f"@{username}  |  Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    sc.font      = _font(size=10, color=COLOR_FONT_LIGHT, italic=True)
    sc.alignment = _align()
    sc.border    = _thick_bottom()
    ws1.row_dimensions[2].height = 20
    ws1.row_dimensions[3].height = 14

    # ── KPIs FILA 1 (filas 4-5): Banca Inicial, Banca Actual, Profit/Loss, ROI ──
    # B5 = Banca Inicial (valor estático — referencia para formulas de Evolución)
    kpi_labels_1 = ["BANCA INICIAL", "BANCA ACTUAL", "PROFIT / LOSS", "ROI TOTAL"]
    kpi_values_1 = [
        initial_bankroll,                            # B5 — valor estático
        f"=B5+D5",                                   # C5 — Banca inicial + Profit
        f"=SUM('Picks Recibidos'!H:H)",              # D5 — Suma de profits
        f"=IF(SUM('Picks Recibidos'!E:E)>0, D5/SUM('Picks Recibidos'!E:E), 0)",  # E5 — ROI
    ]
    kpi_fmts_1 = [num_fmt_money, num_fmt_money, num_fmt_money, num_fmt_pct]

    for col_offset, (label, value, fmt) in enumerate(zip(kpi_labels_1, kpi_values_1, kpi_fmts_1)):
        col = get_column_letter(col_offset + 2)  # B, C, D, E

        lc = ws1[f"{col}4"]
        lc.value     = label
        lc.font      = _font(bold=True, size=9, color=COLOR_FONT_MAIN)
        lc.fill      = _fill(COLOR_HEADER_BG)
        lc.alignment = _align()
        lc.border    = _border()
        ws1.row_dimensions[4].height = 22

        vc = ws1[f"{col}5"]
        vc.value     = value
        vc.font      = _font(bold=True, size=16, color=COLOR_ACCENT)
        vc.fill      = _fill(COLOR_SECTION_BG)
        vc.alignment = _align()
        vc.border    = _border()
        vc.number_format = fmt
        ws1.row_dimensions[5].height = 38

    ws1.row_dimensions[6].height = 10

    # ── KPIs FILA 2 (filas 7-8): WIN, LOSS, Pendiente, Win Rate ──
    kpi_labels_2 = ["PICKS GANADOS (WIN)", "PICKS PERDIDOS (LOSS)", "PICKS PENDIENTES", "WIN RATE (ACIERTO)"]
    kpi_values_2 = [
        "=COUNTIF('Picks Recibidos'!G:G,\"WIN\")",
        "=COUNTIF('Picks Recibidos'!G:G,\"LOSS\")",
        "=COUNTIF('Picks Recibidos'!G:G,\"PENDIENTE\")",
        "=IF(B8+C8>0, B8/(B8+C8), 0)",
    ]
    kpi_fmts_2 = ["0", "0", "0", num_fmt_pct]
    kpi_colors_2 = [COLOR_WIN, COLOR_LOSS, COLOR_NEUTRAL, COLOR_FONT_MAIN]

    for col_offset, (label, value, fmt, color) in enumerate(zip(kpi_labels_2, kpi_values_2, kpi_fmts_2, kpi_colors_2)):
        col = get_column_letter(col_offset + 2)

        lc = ws1[f"{col}7"]
        lc.value     = label
        lc.font      = _font(bold=True, size=9, color=COLOR_FONT_MAIN)
        lc.fill      = _fill(COLOR_HEADER_BG)
        lc.alignment = _align()
        lc.border    = _border()
        ws1.row_dimensions[7].height = 22

        vc = ws1[f"{col}8"]
        vc.value     = value
        vc.font      = _font(bold=True, size=15, color=color)
        vc.fill      = _fill(COLOR_SECTION_BG)
        vc.alignment = _align()
        vc.border    = _border()
        vc.number_format = fmt
        ws1.row_dimensions[8].height = 34

    ws1.row_dimensions[9].height = 10

    # ── Glosario ──────────────────────────────────────────────────────────────
    ws1.merge_cells("B10:E10")
    gh = ws1["B10"]
    gh.value     = "GLOSARIO DE INDICADORES"
    gh.font      = _font(bold=True, size=10, color=COLOR_FONT_MAIN)
    gh.fill      = _fill(COLOR_HEADER_BG)
    gh.alignment = _align(h="left")
    gh.border    = _border()
    ws1.row_dimensions[10].height = 22

    glossary = [
        ("Banca Inicial:",    "El dinero total con el que empezaste a apostar."),
        ("Banca Actual:",     "Calculada dinámicamente: Banca Inicial + suma de todos tus profits/losses."),
        ("Profit / Loss:",    "Suma neta de ganancias y pérdidas de todos los picks liquidados."),
        ("ROI Total:",        "Retorno de Inversión = Profit / Total Apostado. Positivo = rentable."),
        ("Win Rate:",         "% de picks ganados sobre picks liquidados. Se recalcula al modificar Resultado."),
    ]

    row_idx = 11
    for term, definition in glossary:
        ws1.cell(row=row_idx, column=2, value=term).font = _font(bold=True, size=10)
        ws1.cell(row=row_idx, column=2).alignment = _align(h="left")
        ws1.cell(row=row_idx, column=2).border    = _border()
        ws1.merge_cells(start_row=row_idx, start_column=3, end_row=row_idx, end_column=5)
        dc = ws1.cell(row=row_idx, column=3, value=definition)
        dc.font      = _font(size=10, color=COLOR_FONT_LIGHT)
        dc.alignment = _align(h="left", wrap=True)
        for ci in range(3, 6):
            ws1.cell(row=row_idx, column=ci).border = _border()
        ws1.row_dimensions[row_idx].height = 28
        row_idx += 1

    # ── Gráfico de líneas — Evolución de Banca ────────────────────────────────
    if len(picks_history) > 0:
        chart = LineChart()
        chart.title  = "Evolución de Banca"
        chart.style  = 10           # estilo moderno azul
        chart.y_axis.title  = f"Banca ({currency})"
        chart.x_axis.title  = "Pick #"
        chart.width  = 28
        chart.height = 16
        chart.legend = None

        data_ref = Reference(ws3, min_col=2, min_row=1, max_row=evo_rows)
        cats_ref = Reference(ws3, min_col=1, min_row=2, max_row=evo_rows)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)

        # Línea sólida azul, sin marcadores
        s = chart.series[0]
        s.graphicalProperties.line.solidFill  = "2C3E50"
        s.graphicalProperties.line.width      = 20000   # EMUs  ≈ 1.5 pt
        s.smooth = True

        # Añadir área de relleno semitransparente debajo de la línea
        from openpyxl.drawing.fill import PatternFillProperties
        # Insertar el gráfico en el Dashboard a la derecha de los KPIs
        ws1.add_chart(chart, "H2")

    wb.save(filepath)
    logger.info(f"Excel con gráfico interactivo generado: {filepath}")
    return filepath
