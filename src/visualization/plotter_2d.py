"""Visualizador interactivo en 2D con Plotly para el Método Gráfico."""

from __future__ import annotations

import math

import plotly.graph_objects as go

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    SolutionStatus,
    VariableSign,
)
from src.domain.models import BoundaryLine, LPProblem, SolverResult
from src.utils.numeric import EPSILON, almost_equal, is_non_positive, is_zero

_CONSTRAINT_PALETTE: tuple[str, ...] = (
    "#2980b9",
    "#8e44ad",
    "#d35400",
    "#16a085",
    "#c0392b",
    "#2c3e50",
    "#7f8c8d",
    "#1abc9c",
)


def _fmt_num(val: float) -> str:
    """Formatea números reales de manera limpia en etiquetas y leyendas."""
    cleaned = 0.0 if is_zero(val) else val
    if almost_equal(cleaned, round(cleaned)):
        return str(int(round(cleaned)))
    return f"{cleaned:.4f}".rstrip("0").rstrip(".")


def _format_constraint_legend(line: BoundaryLine, v1: str, v2: str) -> str:
    """Construye la etiqueta algebraica legible de una recta frontera para la leyenda."""
    sense_str = line.sense.value
    parts: list[str] = []
    for coeff, name in ((line.a1, v1), (line.a2, v2)):
        if is_zero(coeff):
            continue
        abs_c = abs(coeff)
        c_txt = "" if almost_equal(abs_c, 1.0) else _fmt_num(abs_c)
        if not parts:
            parts.append(f"-{c_txt}{name}" if coeff < 0 else f"{c_txt}{name}")
        else:
            op = "-" if coeff < 0 else "+"
            parts.append(f" {op} {c_txt}{name}")
    expr = "".join(parts) or "0"
    if line.is_sign_boundary:
        return f"{line.label} ({expr} {sense_str} {_fmt_num(line.rhs)})"
    return f"{line.label}: {expr} {sense_str} {_fmt_num(line.rhs)}"


def compute_bounding_box(
    problem: LPProblem, result: SolverResult
) -> tuple[float, float, float, float]:
    """Calcula dinámicamente el bounding box (x_min, x_max, y_min, y_max) del gráfico.

    Encuadra los vértices factibles, intersecciones relevantes, interceptos con los ejes
    y proyecciones de rayos de recesión si la región factible es abierta.

    Args:
        problem: Problema de Programación Lineal 2D.
        result: Resultado completo del GraphicalSolver.

    Returns:
        Tupla (x_min, x_max, y_min, y_max) con margen visual adecuado.
    """
    anchors: list[tuple[float, float]] = []

    if result.feasible_vertices:
        anchors.extend(result.feasible_vertices)
        f_xs = [pt[0] for pt in result.feasible_vertices]
        f_ys = [pt[1] for pt in result.feasible_vertices]
        f_min_x, f_max_x = min(f_xs), max(f_xs)
        f_min_y, f_max_y = min(f_ys), max(f_ys)
        f_span = max(f_max_x - f_min_x, f_max_y - f_min_y, 2.0)

        # Incluir origen si está a distancia razonable del polígono factible
        if (
            abs(0.0 - (f_min_x + f_max_x) / 2.0) <= 3.0 * f_span
            and abs(0.0 - (f_min_y + f_max_y) / 2.0) <= 3.0 * f_span
        ):
            anchors.append((0.0, 0.0))

        # Incluir candidatos infactibles cercanos para contexto pedagógico
        for cand in result.all_candidates:
            if cand.is_feasible:
                continue
            if (
                f_min_x - 1.5 * f_span <= cand.x1 <= f_max_x + 1.5 * f_span
                and f_min_y - 1.5 * f_span <= cand.x2 <= f_max_y + 1.5 * f_span
            ):
                anchors.append((cand.x1, cand.x2))

        # Extender caja a lo largo de direcciones de recesión en regiones abiertas
        if not result.is_region_bounded and result.recession_directions:
            ext = max(f_span * 0.65, 4.0)
            for vx, vy in result.feasible_vertices:
                for dx, dy in result.recession_directions:
                    anchors.append((vx + ext * dx, vy + ext * dy))
    else:
        # Sin vértices factibles (Infactible o región sin vértices)
        for cand in result.all_candidates:
            if abs(cand.x1) <= 1e4 and abs(cand.x2) <= 1e4:
                anchors.append((cand.x1, cand.x2))

        for line in result.boundary_lines:
            if not line.is_sign_boundary:
                if not is_zero(line.a1):
                    x_int = line.rhs / line.a1
                    if abs(x_int) <= 1e4:
                        anchors.append((x_int, 0.0))
                if not is_zero(line.a2):
                    y_int = line.rhs / line.a2
                    if abs(y_int) <= 1e4:
                        anchors.append((0.0, y_int))

        if anchors:
            anchors.append((0.0, 0.0))

    # Caso sin ningún punto ancla (p.ej. rectas paralelas sin interceptos finitos)
    if not anchors:
        return (-10.0, 10.0, -10.0, 10.0)

    xs = [pt[0] for pt in anchors]
    ys = [pt[1] for pt in anchors]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    span_x = max(max_x - min_x, 2.0)
    span_y = max(max_y - min_y, 2.0)
    pad_x = max(0.2 * span_x, 1.5)
    pad_y = max(0.2 * span_y, 1.5)

    # Centrar mínimo span si todos los puntos colapsaron en una recta vertical/horizontal
    if almost_equal(max_x, min_x):
        min_x -= 2.0
        max_x += 2.0
    if almost_equal(max_y, min_y):
        min_y -= 2.0
        max_y += 2.0

    return (min_x - pad_x, max_x + pad_x, min_y - pad_y, max_y + pad_y)


def _clip_polygon_halfplane(
    poly: list[tuple[float, float]],
    a1: float,
    a2: float,
    rhs: float,
) -> list[tuple[float, float]]:
    """Recorta un polígono convexo contra el semiplano a1*x1 + a2*x2 <= rhs."""
    if not poly:
        return []
    if is_zero(a1) and is_zero(a2):
        return poly if rhs >= -EPSILON else []

    scale = max(1.0, math.hypot(a1, a2), abs(rhs))
    tol = EPSILON * scale

    def eval_fn(pt: tuple[float, float]) -> float:
        return a1 * pt[0] + a2 * pt[1] - rhs

    output: list[tuple[float, float]] = []
    n_pts = len(poly)
    for i in range(n_pts):
        curr_pt = poly[i]
        prev_pt = poly[i - 1]
        curr_val = eval_fn(curr_pt)
        prev_val = eval_fn(prev_pt)

        curr_in = is_non_positive(curr_val, eps=tol)
        prev_in = is_non_positive(prev_val, eps=tol)

        if curr_in:
            if not prev_in:
                denom = prev_val - curr_val
                if not is_zero(denom):
                    t = prev_val / denom
                    ix = prev_pt[0] + t * (curr_pt[0] - prev_pt[0])
                    iy = prev_pt[1] + t * (curr_pt[1] - prev_pt[1])
                    output.append((ix, iy))
            output.append(curr_pt)
        elif prev_in:
            denom = prev_val - curr_val
            if not is_zero(denom):
                t = prev_val / denom
                ix = prev_pt[0] + t * (curr_pt[0] - prev_pt[0])
                iy = prev_pt[1] + t * (curr_pt[1] - prev_pt[1])
                output.append((ix, iy))

    return _deduplicate_polygon_vertices(output)


def _deduplicate_polygon_vertices(
    pts: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """Elimina vértices consecutivos o duplicados dentro de la tolerancia numérica."""
    unique: list[tuple[float, float]] = []
    for px, py in pts:
        tol = EPSILON * max(1.0, abs(px), abs(py)) * 10.0
        if not any(
            almost_equal(px, ux, eps=tol) and almost_equal(py, uy, eps=tol)
            for ux, uy in unique
        ):
            unique.append((px, py))
    return unique


def _polygon_area(poly: list[tuple[float, float]]) -> float:
    """Calcula el área de un polígono mediante la fórmula del lazo (shoelace)."""
    if len(poly) < 3:
        return 0.0
    area = 0.0
    n_pts = len(poly)
    for i in range(n_pts):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n_pts]
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def _intersect_convex_polygon_with_line(
    poly: list[tuple[float, float]],
    a1: float,
    a2: float,
    rhs: float,
) -> list[tuple[float, float]]:
    """Intersecta un polígono convexo con la recta a1*x1 + a2*x2 = rhs."""
    if not poly or (is_zero(a1) and is_zero(a2)):
        return []

    scale = max(1.0, math.hypot(a1, a2), abs(rhs))
    tol = EPSILON * scale * 10.0

    def eval_fn(pt: tuple[float, float]) -> float:
        return a1 * pt[0] + a2 * pt[1] - rhs

    hits: list[tuple[float, float]] = []
    n_pts = len(poly)
    for i in range(n_pts):
        p1 = poly[i]
        p2 = poly[(i + 1) % n_pts]
        v1 = eval_fn(p1)
        v2 = eval_fn(p2)

        if is_zero(v1, eps=tol):
            hits.append(p1)
        if is_zero(v2, eps=tol):
            hits.append(p2)
        if (v1 < -tol and v2 > tol) or (v1 > tol and v2 < -tol):
            t = v1 / (v1 - v2)
            hits.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))

    unique_hits = _deduplicate_polygon_vertices(hits)
    if len(unique_hits) <= 1:
        return unique_hits

    # Ordenar a lo largo de la dirección tangente (-a2, a1) y devolver extremos
    tx, ty = -a2, a1
    unique_hits.sort(key=lambda pt: pt[0] * tx + pt[1] * ty)
    return [unique_hits[0], unique_hits[-1]]


def _extract_feasible_geometry(
    problem: LPProblem,
    result: SolverResult,
    box: tuple[float, float, float, float],
) -> tuple[str, list[tuple[float, float]]]:
    """Determina la geometría de la región factible recortada al bounding box.

    Returns:
        Tupla (tipo_geometria, lista_puntos) donde tipo_geometria es uno de:
        'EMPTY', 'POINT', 'SEGMENT', 'POLYGON'.
    """
    if result.status == SolutionStatus.INFEASIBLE:
        return ("EMPTY", [])

    x_min, x_max, y_min, y_max = box
    poly: list[tuple[float, float]] = [
        (x_min, y_min),
        (x_max, y_min),
        (x_max, y_max),
        (x_min, y_max),
    ]
    box_area = max((x_max - x_min) * (y_max - y_min), 1.0)

    # Recortar contra todas las desigualdades explícitas
    eq_constraints: list[tuple[float, float, float]] = []
    for constr in problem.constraints:
        if constr.sense == ConstraintSense.LEQ:
            poly = _clip_polygon_halfplane(poly, constr.a1, constr.a2, constr.rhs)
        elif constr.sense == ConstraintSense.GEQ:
            poly = _clip_polygon_halfplane(poly, -constr.a1, -constr.a2, -constr.rhs)
        else:
            eq_constraints.append((constr.a1, constr.a2, constr.rhs))

    # Recortar contra restricciones de signo
    for var in problem.variables:
        if var.sign == VariableSign.FREE:
            continue
        a1 = 1.0 if var.index == 0 else 0.0
        a2 = 1.0 if var.index == 1 else 0.0
        if var.sign == VariableSign.NON_NEGATIVE:
            poly = _clip_polygon_halfplane(poly, -a1, -a2, 0.0)
        else:
            poly = _clip_polygon_halfplane(poly, a1, a2, 0.0)

    if not poly:
        if len(result.feasible_vertices) == 1:
            return ("POINT", list(result.feasible_vertices))
        return ("EMPTY", [])

    # Si existen restricciones de igualdad (=), intersectar el polígono con ellas
    if eq_constraints:
        first_eq = eq_constraints[0]
        if is_zero(first_eq[0]) and is_zero(first_eq[1]):
            geom_pts = poly
        else:
            geom_pts = _intersect_convex_polygon_with_line(poly, *first_eq)

        # Verificar cualquier igualdad adicional
        for eq_a1, eq_a2, eq_rhs in eq_constraints[1:]:
            if not geom_pts or (is_zero(eq_a1) and is_zero(eq_a2)):
                continue
            if len(geom_pts) == 1:
                px, py = geom_pts[0]
                tol = EPSILON * max(1.0, math.hypot(eq_a1, eq_a2), abs(eq_rhs)) * 10.0
                if not is_zero(eq_a1 * px + eq_a2 * py - eq_rhs, eps=tol):
                    return ("EMPTY", [])
            elif len(geom_pts) == 2:
                p1, p2 = geom_pts
                v1 = eq_a1 * p1[0] + eq_a2 * p1[1] - eq_rhs
                v2 = eq_a1 * p2[0] + eq_a2 * p2[1] - eq_rhs
                tol = EPSILON * max(1.0, math.hypot(eq_a1, eq_a2), abs(eq_rhs)) * 10.0
                if is_zero(v1, eps=tol) and is_zero(v2, eps=tol):
                    continue
                if (v1 <= tol and v2 >= -tol) or (v1 >= -tol and v2 <= tol):
                    denom = v1 - v2
                    if not is_zero(denom):
                        t = v1 / denom
                        geom_pts = [
                            (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))
                        ]
                else:
                    return ("EMPTY", [])

        if not geom_pts:
            if len(result.feasible_vertices) == 1:
                return ("POINT", list(result.feasible_vertices))
            return ("EMPTY", [])
        if len(geom_pts) == 1:
            return ("POINT", geom_pts)
        if math.hypot(geom_pts[1][0] - geom_pts[0][0], geom_pts[1][1] - geom_pts[0][1]) <= 1e-6:
            return ("POINT", [geom_pts[0]])
        return ("SEGMENT", geom_pts)

    # Sin igualdades explícitas: verificar si quedó un polígono 2D, segmento o punto
    if len(poly) >= 3 and _polygon_area(poly) > 1e-7 * box_area:
        cx = sum(pt[0] for pt in poly) / len(poly)
        cy = sum(pt[1] for pt in poly) / len(poly)
        ordered = sorted(poly, key=lambda pt: math.atan2(pt[1] - cy, pt[0] - cx))
        return ("POLYGON", ordered)

    if len(poly) >= 2:
        pts_sorted = sorted(poly, key=lambda pt: (pt[0], pt[1]))
        p_start, p_end = pts_sorted[0], pts_sorted[-1]
        if math.hypot(p_end[0] - p_start[0], p_end[1] - p_start[1]) > 1e-6:
            return ("SEGMENT", [p_start, p_end])
        return ("POINT", [p_start])

    return ("POINT", [poly[0]])


def _clip_line_to_box(
    a1: float,
    a2: float,
    rhs: float,
    box: tuple[float, float, float, float],
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Recorta una recta infinita a1*x1 + a2*x2 = rhs a los bordes del bounding box."""
    if is_zero(a1) and is_zero(a2):
        return None
    x_min, x_max, y_min, y_max = box
    box_poly = [
        (x_min, y_min),
        (x_max, y_min),
        (x_max, y_max),
        (x_min, y_max),
    ]
    pts = _intersect_convex_polygon_with_line(box_poly, a1, a2, rhs)
    if len(pts) == 2:
        return (pts[0], pts[1])
    return None


def _clip_ray_to_box(
    origin: tuple[float, float],
    direction: tuple[float, float],
    box: tuple[float, float, float, float],
) -> tuple[float, float] | None:
    """Calcula el punto de salida del rayo origin + t*direction (t >= 0) del bounding box."""
    ox, oy = origin
    dx, dy = direction
    x_min, x_max, y_min, y_max = box

    t_candidates: list[float] = []
    if not is_zero(dx):
        t_candidates.extend([(x_min - ox) / dx, (x_max - ox) / dx])
    if not is_zero(dy):
        t_candidates.extend([(y_min - oy) / dy, (y_max - oy) / dy])

    valid_t = [t for t in t_candidates if t > EPSILON]
    for t in sorted(valid_t):
        px = ox + t * dx
        py = oy + t * dy
        if (
            x_min - 1e-6 <= px <= x_max + 1e-6
            and y_min - 1e-6 <= py <= y_max + 1e-6
        ):
            return (px, py)
    return None


def plot_graphical_2d(
    problem: LPProblem,
    result: SolverResult,
    show_infeasible_candidates: bool = True,
) -> go.Figure:
    """Genera la gráfica interactiva en Plotly del Método Gráfico en R^2.

    Dibuja el bounding box dinámico, la región factible (polígono 2D sombreado, segmento
    1D o punto 0D), las rectas de restricción y fronteras de signo, vértices factibles,
    candidatos infactibles, recta de isovalor Z* y punto/segmento óptimo.

    Args:
        problem: Modelo LPProblem en 2 variables.
        result: Resultado estructurado devuelto por GraphicalSolver.
        show_infeasible_candidates: Si es True, muestra intersecciones infactibles en gris.

    Returns:
        Instancia configurada de plotly.graph_objects.Figure lista para mostrarse.
    """
    v1_name, v2_name = problem.get_variable_names()
    box = compute_bounding_box(problem, result)
    x_min, x_max, y_min, y_max = box

    fig = go.Figure()

    # 1. Región factible (polígono 2D sombreado, segmento 1D o punto 0D)
    geom_type, geom_pts = _extract_feasible_geometry(problem, result, box)
    if geom_type == "POLYGON" and len(geom_pts) >= 3:
        poly_xs = [pt[0] for pt in geom_pts] + [geom_pts[0][0]]
        poly_ys = [pt[1] for pt in geom_pts] + [geom_pts[0][1]]
        fig.add_trace(
            go.Scatter(
                x=poly_xs,
                y=poly_ys,
                mode="lines",
                fill="toself",
                fillcolor="rgba(46, 204, 113, 0.25)",
                line=dict(color="rgba(39, 174, 96, 0.85)", width=1.5),
                name="Región factible",
                hoverinfo="skip",
            )
        )
    elif geom_type == "SEGMENT" and len(geom_pts) == 2:
        fig.add_trace(
            go.Scatter(
                x=[geom_pts[0][0], geom_pts[1][0]],
                y=[geom_pts[0][1], geom_pts[1][1]],
                mode="lines",
                line=dict(color="#2ecc71", width=6),
                name="Región factible (segmento)",
                hoverinfo="skip",
            )
        )
    elif geom_type == "POINT" and len(geom_pts) == 1:
        fig.add_trace(
            go.Scatter(
                x=[geom_pts[0][0]],
                y=[geom_pts[0][1]],
                mode="markers",
                marker=dict(color="#2ecc71", size=14, line=dict(color="#1e8449", width=2)),
                name="Región factible (punto único)",
                hoverinfo="skip",
            )
        )

    # 2. Rectas frontera (restricciones explícitas y signos de variables)
    explicit_idx = 0
    for line in result.boundary_lines:
        seg = _clip_line_to_box(line.a1, line.a2, line.rhs, box)
        if seg is None:
            continue
        (lx1, ly1), (lx2, ly2) = seg
        legend_label = _format_constraint_legend(line, v1_name, v2_name)

        if line.is_sign_boundary:
            line_style = dict(color="rgba(127, 140, 141, 0.75)", width=1.5, dash="dot")
        else:
            color = _CONSTRAINT_PALETTE[explicit_idx % len(_CONSTRAINT_PALETTE)]
            explicit_idx += 1
            line_style = dict(color=color, width=2.2)

        fig.add_trace(
            go.Scatter(
                x=[lx1, lx2],
                y=[ly1, ly2],
                mode="lines",
                line=line_style,
                name=legend_label,
                hovertemplate=f"{legend_label}<extra></extra>",
            )
        )

    # 3. Candidatos infactibles (opcional)
    if show_infeasible_candidates:
        infeasible = [c for c in result.all_candidates if not c.is_feasible]
        in_box_inf = [
            c for c in infeasible if x_min <= c.x1 <= x_max and y_min <= c.x2 <= y_max
        ]
        if in_box_inf:
            hover_texts = [
                (
                    f"<b>{c.label} (Infactible)</b><br>"
                    f"({v1_name}, {v2_name}) = ({_fmt_num(c.x1)}, {_fmt_num(c.x2)})<br>"
                    f"Cruce: {c.intersecting_lines[0]} ∩ {c.intersecting_lines[1]}<br>"
                    f"Incumple: {', '.join(c.violated_constraints)}"
                )
                for c in in_box_inf
            ]
            fig.add_trace(
                go.Scatter(
                    x=[c.x1 for c in in_box_inf],
                    y=[c.x2 for c in in_box_inf],
                    mode="markers",
                    marker=dict(color="#95a5a6", size=7, symbol="x"),
                    name="Intersecciones infactibles",
                    text=hover_texts,
                    hovertemplate="%{text}<extra></extra>",
                )
            )

    # 4. Vértices factibles
    feasible = [c for c in result.all_candidates if c.is_feasible]
    if feasible:
        hover_texts = [
            (
                f"<b>{c.label}</b><br>"
                f"({v1_name}, {v2_name}) = ({_fmt_num(c.x1)}, {_fmt_num(c.x2)})<br>"
                f"Cruce: {c.intersecting_lines[0]} ∩ {c.intersecting_lines[1]}<br>"
                f"Z = {_fmt_num(c.objective_value)}"
            )
            for c in feasible
        ]
        fig.add_trace(
            go.Scatter(
                x=[c.x1 for c in feasible],
                y=[c.x2 for c in feasible],
                mode="markers+text",
                marker=dict(
                    color="#1f77b4",
                    size=10,
                    line=dict(color="#ffffff", width=1.5),
                ),
                text=[c.label for c in feasible],
                textposition="top center",
                customdata=hover_texts,
                hovertemplate="%{customdata}<extra></extra>",
                name="Vértices factibles",
            )
        )

    # 5. Recta de isovalor Z*, múltiples óptimos y punto óptimo
    if (
        result.status in (SolutionStatus.OPTIMAL, SolutionStatus.MULTIPLE_OPTIMA)
        and result.objective_value is not None
    ):
        # Línea de isovalor de Z*
        if not (is_zero(problem.c1) and is_zero(problem.c2)):
            iso_seg = _clip_line_to_box(
                problem.c1, problem.c2, result.objective_value, box
            )
            if iso_seg is not None:
                (ix1, iy1), (ix2, iy2) = iso_seg
                fig.add_trace(
                    go.Scatter(
                        x=[ix1, ix2],
                        y=[iy1, iy2],
                        mode="lines",
                        line=dict(color="#e74c3c", width=2.5, dash="dash"),
                        name=f"Isovalor Z* = {_fmt_num(result.objective_value)}",
                        hovertemplate=(
                            f"Recta Isovalor Z* = {_fmt_num(result.objective_value)}<extra></extra>"
                        ),
                    )
                )

        # Segmento o rayo óptimo en caso de múltiples óptimos
        if result.status == SolutionStatus.MULTIPLE_OPTIMA:
            if len(result.optimal_vertices) >= 2:
                fig.add_trace(
                    go.Scatter(
                        x=[pt[0] for pt in result.optimal_vertices],
                        y=[pt[1] for pt in result.optimal_vertices],
                        mode="lines",
                        line=dict(color="#f39c12", width=5),
                        name="Segmento de óptimos múltiples",
                    )
                )
            elif len(result.optimal_vertices) == 1 and result.recession_directions:
                origin = result.optimal_vertices[0]
                for d1, d2 in result.recession_directions:
                    if is_zero(problem.c1 * d1 + problem.c2 * d2):
                        end_pt = _clip_ray_to_box(origin, (d1, d2), box)
                        if end_pt is not None:
                            fig.add_trace(
                                go.Scatter(
                                    x=[origin[0], end_pt[0]],
                                    y=[origin[1], end_pt[1]],
                                    mode="lines",
                                    line=dict(color="#f39c12", width=5),
                                    name="Rayo de óptimos múltiples",
                                )
                            )

        # Marcador estrella sobre el óptimo (o vértices óptimos)
        opt_pts = (
            result.optimal_vertices
            if result.optimal_vertices
            else (
                [(result.optimal_point[v1_name], result.optimal_point[v2_name])]
                if result.optimal_point
                else []
            )
        )
        if opt_pts:
            z_txt = _fmt_num(result.objective_value)
            opt_hover = [
                (
                    f"<b>Óptimo</b><br>"
                    f"({v1_name}*, {v2_name}*) = ({_fmt_num(ox)}, {_fmt_num(oy)})<br>"
                    f"Z* = {z_txt}"
                )
                for ox, oy in opt_pts
            ]
            fig.add_trace(
                go.Scatter(
                    x=[pt[0] for pt in opt_pts],
                    y=[pt[1] for pt in opt_pts],
                    mode="markers",
                    marker=dict(
                        symbol="star",
                        size=18,
                        color="#f1c40f",
                        line=dict(color="#b7950b", width=1.8),
                    ),
                    text=opt_hover,
                    hovertemplate="%{text}<extra></extra>",
                    name=f"Punto óptimo (Z* = {z_txt})",
                )
            )

    # 6. Indicador visual cuando es No Acotado
    if result.status == SolutionStatus.UNBOUNDED and result.recession_directions:
        origin = result.feasible_vertices[0] if result.feasible_vertices else (0.0, 0.0)
        obj_tol = EPSILON * max(1.0, abs(problem.c1), abs(problem.c2))
        for d1, d2 in result.recession_directions:
            slope = problem.c1 * d1 + problem.c2 * d2
            improves = (
                slope > obj_tol
                if problem.objective_type == OptimizationType.MAXIMIZE
                else slope < -obj_tol
            )
            if improves:
                end_pt = _clip_ray_to_box(origin, (d1, d2), box)
                if end_pt is not None:
                    fig.add_trace(
                        go.Scatter(
                            x=[origin[0], end_pt[0]],
                            y=[origin[1], end_pt[1]],
                            mode="lines+markers",
                            line=dict(color="#e74c3c", width=3, dash="dashdot"),
                            marker=dict(symbol="arrow-bar-up", size=10, color="#e74c3c"),
                            name="Dirección de mejora ilimitada",
                        )
                    )
                break

    status_titles = {
        SolutionStatus.OPTIMAL: "Solución Óptima Única",
        SolutionStatus.MULTIPLE_OPTIMA: "Múltiples Soluciones Óptimas",
        SolutionStatus.UNBOUNDED: "Problema No Acotado",
        SolutionStatus.INFEASIBLE: "Región Factible Vacía (Infactible)",
    }
    title_text = f"{problem.name} — {status_titles[result.status]}"

    fig.update_layout(
        title=dict(text=title_text, x=0.02),
        xaxis=dict(
            title=v1_name,
            range=[x_min, x_max],
            zeroline=True,
            zerolinewidth=1.5,
            zerolinecolor="rgba(0, 0, 0, 0.35)",
            showgrid=True,
            gridcolor="rgba(0, 0, 0, 0.08)",
        ),
        yaxis=dict(
            title=v2_name,
            range=[y_min, y_max],
            zeroline=True,
            zerolinewidth=1.5,
            zerolinecolor="rgba(0, 0, 0, 0.35)",
            showgrid=True,
            gridcolor="rgba(0, 0, 0, 0.08)",
        ),
        template="plotly_white",
        hovermode="closest",
        legend=dict(orientation="v", yanchor="top", y=1.0, xanchor="left", x=1.02),
        margin=dict(l=60, r=40, t=60, b=60),
    )

    return fig
