"""Componentes de visualización para grafo, tablas DP inversas y rutas óptimas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.domain.enums import OptimizationType, SolutionStatus
from src.domain.stagecoach import (
    StagecoachProblem,
    StagecoachResult,
    StageDPTable,
)
from src.visualization.latex_formatter import format_scalar
from src.visualization.stagecoach_formatter import (
    format_stage_dp_dataframe,
    format_stagecoach_routes_latex,
)
from src.visualization.stagecoach_plotter import plot_stagecoach_network


def _highlight_dp_row(
    row: pd.Series, stage_table: StageDPTable
) -> list[str]:
    """Resalta en la tabla DP de la etapa t las celdas correspondientes a x_t*(s_t)."""
    t_num = stage_table.stage_number
    state_name = str(row.get(f"Estado (s_{t_num})", ""))
    state_decision = next(
        (r for r in stage_table.rows if r.state == state_name), None
    )
    opt_set = set(state_decision.optimal_decisions) if state_decision else set()
    opt_col = f"f_{t_num}*(s_{t_num})"
    dec_col = f"x_{t_num}*(s_{t_num})"

    styles: list[str] = []
    for col_name in row.index:
        col_str = str(col_name)
        if col_str in opt_set:
            styles.append("background-color: rgba(46, 204, 113, 0.25); font-weight: bold;")
        elif col_str in (opt_col, dec_col):
            styles.append("background-color: rgba(52, 152, 219, 0.14); font-weight: bold;")
        else:
            styles.append("")
    return styles


def render_stagecoach_graph_and_routes(
    problem: StagecoachProblem,
    result: StagecoachResult,
    use_fractions: bool,
    decimals: int,
) -> None:
    """Renderiza el grafo de etapas interactivo y el resumen de rutas óptimas."""
    is_min = result.objective_type == OptimizationType.MINIMIZE
    opt_label = "Costo Mínimo Total" if is_min else "Beneficio Máximo Total"

    if result.status == SolutionStatus.OPTIMAL and result.optimal_value is not None:
        val_txt = format_scalar(
            result.optimal_value, use_fractions=use_fractions, decimals=decimals
        )
        st.success(f"**Ruta Óptima Única:** {result.message}")
        col1, col2 = st.columns(2)
        col1.metric(f"{opt_label} f₁*({problem.start_state})", val_txt)
        col2.metric("Rutas óptimas", str(len(result.optimal_paths)))
    elif result.status == SolutionStatus.MULTIPLE_OPTIMA and result.optimal_value is not None:
        val_txt = format_scalar(
            result.optimal_value, use_fractions=use_fractions, decimals=decimals
        )
        st.info(f"**Múltiples Rutas Óptimas (Empate):** {result.message}")
        col1, col2 = st.columns(2)
        col1.metric(f"{opt_label} f₁*({problem.start_state})", val_txt)
        col2.metric("Rutas óptimas alternativas", str(len(result.optimal_paths)))
    else:
        st.error(f"**Red Infactible:** {result.message}")

    fig = plot_stagecoach_network(
        problem,
        result,
        use_fractions=use_fractions,
        decimals=decimals,
    )
    st.plotly_chart(fig, use_container_width=True)

    if result.optimal_paths:
        st.subheader("Ruta(s) óptima(s) reconstruida(s)")
        for route_tex in format_stagecoach_routes_latex(
            problem, result, use_fractions=use_fractions, decimals=decimals
        ):
            st.latex(route_tex)


def render_stagecoach_dp_tables(
    result: StagecoachResult,
    use_fractions: bool,
    decimals: int,
) -> None:
    """Renderiza las tablas de Programación Dinámica en orden inverso (t = N..1)."""
    st.subheader("Cálculo Hacia Atrás por Etapa (t = N → 1)")

    if not result.stage_tables:
        st.info("No se registraron tablas de etapas.")
        return

    for table in result.stage_tables:
        with st.expander(f"{table.stage_label}", expanded=True):
            st.write(table.explanation)
            if table.bellman_equation_latex:
                st.latex(table.bellman_equation_latex)

            df_stage = format_stage_dp_dataframe(
                table,
                use_fractions=use_fractions,
                decimals=decimals,
            )
            styled = df_stage.style.apply(
                lambda row, tbl=table: _highlight_dp_row(row, tbl),
                axis=1,
            )
            st.dataframe(styled, use_container_width=True, hide_index=True)

            st.markdown("**Evaluación candidato por candidato (ecuación de Bellman):**")
            for row in table.rows:
                st.latex(row.bellman_latex)


def render_stagecoach_route_reconstruction(
    problem: StagecoachProblem,
    result: StagecoachResult,
    use_fractions: bool,
    decimals: int,
) -> None:
    """Muestra la reconstrucción paso a paso desde el origen hasta el destino."""
    st.subheader("Reconstrucción de Decisiones Óptimas (Origen → Destino)")

    for warning_msg in result.warnings:
        st.warning(f"⚠️ {warning_msg}")

    if not result.optimal_paths:
        st.error(
            f"No existe ruta factible entre '{problem.start_state}' y "
            f"'{problem.target_state}'."
        )
        return

    edge_costs = {(e.from_state, e.to_state): e.cost for e in problem.transitions}

    for route_idx, path in enumerate(result.optimal_paths, start=1):
        with st.container(border=True):
            st.markdown(f"**Ruta óptima #{route_idx}:** `{' → '.join(path)}`")
            acum = 0.0
            for step_idx in range(len(path) - 1):
                src = path[step_idx]
                dst = path[step_idx + 1]
                cost = edge_costs[(src, dst)]
                acum += cost
                c_txt = format_scalar(
                    cost, use_fractions=use_fractions, decimals=decimals
                )
                a_txt = format_scalar(
                    acum, use_fractions=use_fractions, decimals=decimals
                )
                f_val = result.state_values.get(src)
                f_txt = (
                    format_scalar(
                        f_val, use_fractions=use_fractions, decimals=decimals
                    )
                    if f_val is not None
                    else "—"
                )
                st.markdown(
                    f"- **Etapa {step_idx + 1}:** En `{src}` (con `f_{step_idx + 1}* = {f_txt}`), "
                    f"elegir `x_{step_idx + 1}* = {dst}` "
                    f"(costo `{c_txt}`, acumulado parcial `{a_txt}`)."
                )
