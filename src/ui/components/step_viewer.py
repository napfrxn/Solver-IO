"""Componente visualizador de los pasos pedagógicos en LaTeX y resumen final."""

from __future__ import annotations

import streamlit as st

from src.domain.enums import SolutionStatus
from src.domain.models import LPProblem, SolverResult
from src.visualization.latex_formatter import (
    format_scalar,
    format_vertex_evaluation_latex,
)


def render_solution_summary(
    problem: LPProblem,
    result: SolverResult,
    use_fractions: bool,
    decimals: int,
) -> None:
    """Renderiza el resumen visual del estado final, punto óptimo y advertencias.

    Args:
        problem: Problema 2D resuelto.
        result: Resultado estructurado del GraphicalSolver.
        use_fractions: Si es True, muestra resultados en fracciones exactas.
        decimals: Decimales en modo flotante.
    """
    v1_name, v2_name = problem.get_variable_names()

    if result.status == SolutionStatus.OPTIMAL and result.objective_value is not None:
        z_str = format_scalar(
            result.objective_value, use_fractions=use_fractions, decimals=decimals
        )
        x1_str = format_scalar(
            result.optimal_point[v1_name], use_fractions=use_fractions, decimals=decimals
        )
        x2_str = format_scalar(
            result.optimal_point[v2_name], use_fractions=use_fractions, decimals=decimals
        )
        st.success(f"**Solución Óptima Única:** {result.message}")

        c1, c2, c3 = st.columns(3)
        c1.metric(f"{v1_name}*", x1_str)
        c2.metric(f"{v2_name}*", x2_str)
        c3.metric("Valor Óptimo Z*", z_str)

    elif result.status == SolutionStatus.MULTIPLE_OPTIMA and result.objective_value is not None:
        z_str = format_scalar(
            result.objective_value, use_fractions=use_fractions, decimals=decimals
        )
        st.info(f"**Múltiples Soluciones Óptimas:** {result.message}")

        st.metric("Valor Óptimo Compartido Z*", z_str)
        if result.optimal_vertices:
            verts_txt = ", ".join(
                f"({format_scalar(vx, use_fractions=use_fractions, decimals=decimals)}, "
                f"{format_scalar(vy, use_fractions=use_fractions, decimals=decimals)})"
                for vx, vy in result.optimal_vertices
            )
            st.markdown(f"**Vértices óptimos detectados:** `{verts_txt}`")

    elif result.status == SolutionStatus.UNBOUNDED:
        st.warning(f"**Problema No Acotado:** {result.message}")
        if result.recession_directions:
            dirs_txt = ", ".join(
                f"({format_scalar(d1, decimals=4)}, {format_scalar(d2, decimals=4)})"
                for d1, d2 in result.recession_directions
            )
            st.markdown(f"**Direcciones de recesión factibles:** `{dirs_txt}`")

    elif result.status == SolutionStatus.INFEASIBLE:
        st.error(f"**Región Factible Vacía (Infactible):** {result.message}")

    if result.is_degenerate:
        st.warning(
            "**Nota sobre Degeneración Geométrica:** Tres o más rectas frontera (restricciones "
            "o signos) concurren en un mismo vértice factible."
        )

    for warning_msg in result.warnings:
        if "degeneración" in warning_msg.lower():
            continue
        st.info(f"ℹ️ {warning_msg}")

    feasible_evals = [c for c in result.all_candidates if c.is_feasible]
    if feasible_evals:
        st.markdown("**Evaluación matemática de los vértices factibles:**")
        for vertex in feasible_evals:
            st.latex(
                format_vertex_evaluation_latex(
                    vertex,
                    problem,
                    use_fractions=use_fractions,
                    decimals=decimals,
                )
            )


def render_step_by_step(result: SolverResult) -> None:
    """Recorre y renderiza pedagógicamente todos los objetos GraphicalStep en LaTeX.

    Args:
        result: Resultado estructurado devuelto por GraphicalSolver.
    """
    st.subheader("Explicación paso a paso del Método Gráfico")

    if not result.steps:
        st.info("No se registraron pasos intermedios para este resultado.")
        return

    for step in result.steps:
        with st.expander(f"Paso {step.step_number}: {step.title}", expanded=True):
            st.write(step.description)
            if step.latex:
                st.latex(step.latex)
            if step.details:
                for item in step.details:
                    st.markdown(f"- {item}")
