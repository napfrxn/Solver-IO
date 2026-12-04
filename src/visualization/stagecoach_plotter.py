"""Visualizador interactivo en Plotly de la red por etapas de la Diligencia."""

from __future__ import annotations

import plotly.graph_objects as go

from src.domain.enums import SolutionStatus
from src.domain.stagecoach import StagecoachProblem, StagecoachResult
from src.visualization.latex_formatter import format_scalar


def _compute_node_positions(
    problem: StagecoachProblem,
) -> dict[str, tuple[float, float]]:
    """Calcula posiciones (x, y) deterministas por etapa para dibujar la red DAG."""
    positions: dict[str, tuple[float, float]] = {}
    for lvl_idx, states in enumerate(problem.stages):
        count = len(states)
        for pos_idx, state in enumerate(states):
            y_coord = (count - 1) * 0.5 - pos_idx
            positions[state] = (float(lvl_idx + 1), float(y_coord))
    return positions


def plot_stagecoach_network(
    problem: StagecoachProblem,
    result: StagecoachResult,
    use_fractions: bool = False,
    decimals: int = 4,
) -> go.Figure:
    """Genera una gráfica interactiva Plotly de la red por etapas y ruta(s) óptima(s).

    Args:
        problem: Modelo StagecoachProblem con etapas y transiciones.
        result: Resultado completo devuelto por StagecoachSolver.
        use_fractions: Si es True, muestra costos y valores f* en fracciones exactas.
        decimals: Decimales en modo flotante.

    Returns:
        Figura Plotly lista para mostrarse en Streamlit o exportarse.
    """
    positions = _compute_node_positions(problem)
    fig = go.Figure()

    optimal_edges: set[tuple[str, str]] = set()
    optimal_nodes: set[str] = set()
    for path in result.optimal_paths:
        optimal_nodes.update(path)
        for idx in range(len(path) - 1):
            optimal_edges.add((path[idx], path[idx + 1]))

    # Mapa de decisiones óptimas por estado para hover de nodos
    opt_decisions_by_state: dict[str, list[str]] = {}
    for table in result.stage_tables:
        for row in table.rows:
            opt_decisions_by_state[row.state] = row.optimal_decisions

    # 1. Guías verticales por nivel de nodos
    max_nodes_in_level = max(len(lvl) for lvl in problem.stages)
    y_span = max((max_nodes_in_level - 1) * 0.5 + 0.9, 1.5)
    for lvl_idx in range(len(problem.stages)):
        x_val = float(lvl_idx + 1)
        fig.add_shape(
            type="line",
            x0=x_val,
            x1=x_val,
            y0=-y_span,
            y1=y_span,
            line=dict(color="rgba(149, 165, 166, 0.25)", width=1, dash="dot"),
            layer="below",
        )

    # 2. Aristas no óptimas primero, luego aristas óptimas resaltadas
    non_opt_edges = [
        e for e in problem.transitions if (e.from_state, e.to_state) not in optimal_edges
    ]
    opt_edges_list = [
        e for e in problem.transitions if (e.from_state, e.to_state) in optimal_edges
    ]

    for edge_group, is_opt_group in ((non_opt_edges, False), (opt_edges_list, True)):
        if not edge_group:
            continue

        label_xs: list[float] = []
        label_ys: list[float] = []
        label_texts: list[str] = []

        for idx, edge in enumerate(edge_group):
            x0, y0 = positions[edge.from_state]
            x1, y1 = positions[edge.to_state]
            c_txt = format_scalar(
                edge.cost, use_fractions=use_fractions, decimals=decimals
            )

            line_color = "#2ecc71" if is_opt_group else "rgba(127, 140, 141, 0.55)"
            line_width = 4.0 if is_opt_group else 1.8

            fig.add_trace(
                go.Scatter(
                    x=[x0, x1],
                    y=[y0, y1],
                    mode="lines",
                    line=dict(color=line_color, width=line_width),
                    hovertemplate=(
                        f"<b>{edge.from_state} → {edge.to_state}</b><br>"
                        f"Costo/Beneficio: {c_txt}<extra></extra>"
                    ),
                    showlegend=False,
                )
            )

            # Distribuir etiquetas de costo a lo largo del segmento para evitar traslapes
            t_pos = 0.36 + 0.12 * (idx % 3)
            lx = x0 + t_pos * (x1 - x0)
            ly = y0 + t_pos * (y1 - y0)
            label_xs.append(lx)
            label_ys.append(ly)
            label_texts.append(c_txt)

        fig.add_trace(
            go.Scatter(
                x=label_xs,
                y=label_ys,
                mode="text",
                text=label_texts,
                textfont=dict(
                    size=11,
                    color="#1e8449" if is_opt_group else "#566573",
                    family="sans-serif",
                ),
                hoverinfo="skip",
                name="Ruta(s) óptima(s)" if is_opt_group else "Transiciones alternativas",
            )
        )

    # 3. Nodos de estado con valor f*(s) y decisión x*(s)
    node_xs: list[float] = []
    node_ys: list[float] = []
    node_labels: list[str] = []
    node_colors: list[str] = []
    node_borders: list[str] = []
    node_hovers: list[str] = []
    f_label_xs: list[float] = []
    f_label_ys: list[float] = []
    f_label_texts: list[str] = []

    for lvl_idx, states in enumerate(problem.stages):
        for state in states:
            nx, ny = positions[state]
            f_val = result.state_values.get(state)
            decs = opt_decisions_by_state.get(state, [])

            node_xs.append(nx)
            node_ys.append(ny)
            node_labels.append(state)

            if state in optimal_nodes:
                node_colors.append("#2ecc71")
                node_borders.append("#196f3d")
            elif f_val is None:
                node_colors.append("#e74c3c")
                node_borders.append("#922b21")
            else:
                node_colors.append("#3498db")
                node_borders.append("#1f618d")

            if f_val is None:
                f_str = "∞ (Sin ruta)"
                f_short = "f*=∞"
            else:
                f_str = format_scalar(
                    f_val, use_fractions=use_fractions, decimals=decimals
                )
                f_short = f"f*={f_str}"

            dec_str = ", ".join(decs) if decs else "—"
            role = (
                "Origen"
                if lvl_idx == 0
                else ("Destino" if lvl_idx == len(problem.stages) - 1 else f"Nivel {lvl_idx + 1}")
            )
            node_hovers.append(
                f"<b>Estado {state}</b> ({role})<br>"
                f"Valor acumulado f*: {f_str}<br>"
                f"Decisión óptima x*: {dec_str}"
            )

            f_label_xs.append(nx)
            f_label_ys.append(ny - 0.27)
            f_label_texts.append(f_short)

    fig.add_trace(
        go.Scatter(
            x=node_xs,
            y=node_ys,
            mode="markers+text",
            marker=dict(
                size=34,
                color=node_colors,
                line=dict(color=node_borders, width=2.5),
            ),
            text=node_labels,
            textposition="middle center",
            textfont=dict(color="#ffffff", size=13),
            customdata=node_hovers,
            hovertemplate="%{customdata}<extra></extra>",
            name="Estados",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=f_label_xs,
            y=f_label_ys,
            mode="text",
            text=f_label_texts,
            textfont=dict(color="#2c3e50", size=10),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    status_titles = {
        SolutionStatus.OPTIMAL: "Ruta Óptima Única",
        SolutionStatus.MULTIPLE_OPTIMA: "Múltiples Rutas Óptimas (Empate)",
        SolutionStatus.INFEASIBLE: "Red Desconectada (Infactible)",
        SolutionStatus.UNBOUNDED: "No Acotado",
    }

    tick_vals = [float(i + 1) for i in range(len(problem.stages))]
    tick_text = []
    for i in range(len(problem.stages)):
        if i == 0:
            tick_text.append("Origen (E1)")
        elif i == len(problem.stages) - 1:
            tick_text.append(f"Destino (N{i + 1})")
        else:
            tick_text.append(f"Etapa {i + 1}")

    fig.update_layout(
        title=dict(text=f"{problem.name} — {status_titles[result.status]}", x=0.02),
        xaxis=dict(
            tickvals=tick_vals,
            ticktext=tick_text,
            range=[0.4, len(problem.stages) + 0.6],
            showgrid=False,
            zeroline=False,
        ),
        yaxis=dict(
            range=[-y_span, y_span],
            showticklabels=False,
            showgrid=False,
            zeroline=False,
        ),
        template="plotly_white",
        hovermode="closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        margin=dict(l=30, r=30, t=70, b=40),
    )

    return fig
