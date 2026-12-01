"""Componente visualizador de la gráfica interactiva 2D y tabla de vértices."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.domain.models import LPProblem, SolverResult
from src.visualization.latex_formatter import format_vertices_dataframe
from src.visualization.plotter_2d import plot_graphical_2d


def _style_vertex_row(row: pd.Series) -> list[str]:
    """Aplica estilo visual por fila según el estado del candidato (Óptimo/Factible/Infactible)."""
    estado = str(row.get("Estado", ""))
    if estado == "Óptimo":
        style = "background-color: rgba(46, 204, 113, 0.28); font-weight: bold;"
    elif estado == "Factible":
        style = "background-color: rgba(52, 152, 219, 0.14);"
    else:
        style = "color: #7f8c8d;"
    return [style] * len(row)


def render_graph_and_vertices(
    problem: LPProblem,
    result: SolverResult,
    use_fractions: bool,
    decimals: int,
    show_infeasible: bool,
) -> None:
    """Renderiza el gráfico Plotly 2D y la tabla comparativa de vértices debajo.

    Args:
        problem: Problema 2D resuelto.
        result: Resultado completo del GraphicalSolver.
        use_fractions: Si es True, muestra coordenadas y Z en fracciones exactas.
        decimals: Decimales cuando use_fractions es False.
        show_infeasible: Si es True, dibuja intersecciones infactibles en la gráfica.
    """
    fig = plot_graphical_2d(
        problem,
        result,
        show_infeasible_candidates=show_infeasible,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Tabla comparativa de intersecciones y vértices")
    df_vertices = format_vertices_dataframe(
        result,
        problem,
        use_fractions=use_fractions,
        decimals=decimals,
    )

    if df_vertices.empty:
        st.info(
            "No existen intersecciones entre pares de rectas no paralelas para tabular "
            "en este modelo."
        )
        return

    styled_df = df_vertices.style.apply(_style_vertex_row, axis=1)
    st.dataframe(styled_df, use_container_width=True, hide_index=True)
