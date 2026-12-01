"""Punto de entrada principal de la aplicación Streamlit — Solver Gráfico 2D."""

from __future__ import annotations

from pathlib import Path
import sys

# Garantizar importaciones absolutas desde la raíz del repositorio al ejecutar con streamlit run
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from examples.preset_problems import get_preset_cases
from src.domain.models import LPProblem, SolverResult
from src.ui.components.graph_viewer import render_graph_and_vertices
from src.ui.components.problem_form import render_problem_form
from src.ui.components.step_viewer import render_solution_summary, render_step_by_step
from src.ui.state import init_session_state, load_preset_into_state


def _render_sidebar() -> None:
    """Renderiza la barra lateral con selector de presets 2D y opciones de formato."""
    with st.sidebar:
        st.header("Configuración y Ejemplos")
        preset_cases = get_preset_cases()
        case_map = {case.title: case for case in preset_cases}
        titles = list(case_map.keys())

        current_title = st.session_state.get("selected_preset", titles[0])
        default_idx = titles.index(current_title) if current_title in titles else 0

        chosen_title = st.selectbox(
            "Problemas de Ejemplo (2D)",
            options=titles,
            index=default_idx,
        )
        st.caption(case_map[chosen_title].summary)

        if st.button("📥 Cargar Preset Seleccionado", use_container_width=True):
            load_preset_into_state(case_map[chosen_title].problem, chosen_title)
            st.rerun()

        st.divider()
        st.subheader("Formato de Salida")
        st.session_state["use_fractions"] = st.checkbox(
            "Mostrar fracciones exactas",
            value=bool(st.session_state["use_fractions"]),
        )
        st.session_state["decimals"] = st.slider(
            "Decimales en modo flotante",
            min_value=1,
            max_value=6,
            value=int(st.session_state["decimals"]),
            disabled=bool(st.session_state["use_fractions"]),
        )
        st.session_state["show_infeasible"] = st.checkbox(
            "Mostrar intersecciones infactibles en la gráfica",
            value=bool(st.session_state["show_infeasible"]),
        )


def main() -> None:
    """Ejecuta la aplicación principal del Solver Educativo de PL en 2D."""
    st.set_page_config(
        page_title="IO Graphical Linear Solver (2D)",
        page_icon="📐",
        layout="wide",
    )

    init_session_state()
    _render_sidebar()

    st.title("📐 Solver Educativo de Programación Lineal — Método Gráfico (2D)")
    st.caption(
        "Resolución geométrica y explicación pedagógica en ℝ² (x₁, x₂) sin solvers externos."
    )

    current_problem = render_problem_form()

    st.divider()
    result: SolverResult | None = st.session_state.get("solver_result")
    solved_problem: LPProblem | None = st.session_state.get("last_solved_problem")

    if result is None or solved_problem is None:
        st.info(
            "Edite el modelo o cargue un ejemplo desde la barra lateral y presione "
            "**🚀 Resolver Gráficamente** para visualizar la región factible, la tabla de "
            "vértices y la explicación paso a paso."
        )
        return

    if current_problem is not None and current_problem != solved_problem:
        st.warning(
            "El modelo fue editado después de la última ejecución. Presione "
            "**🚀 Resolver Gráficamente** para actualizar los resultados."
        )

    use_fractions = bool(st.session_state["use_fractions"])
    decimals = int(st.session_state["decimals"])
    show_infeasible = bool(st.session_state["show_infeasible"])

    tab_graph, tab_steps, tab_summary = st.tabs(
        [
            "📊 Gráfica 2D y Vértices",
            "📝 Solución Paso a Paso",
            "✅ Resumen y Conclusión",
        ]
    )

    with tab_graph:
        render_graph_and_vertices(
            problem=solved_problem,
            result=result,
            use_fractions=use_fractions,
            decimals=decimals,
            show_infeasible=show_infeasible,
        )

    with tab_steps:
        render_step_by_step(result)

    with tab_summary:
        render_solution_summary(
            problem=solved_problem,
            result=result,
            use_fractions=use_fractions,
            decimals=decimals,
        )


if __name__ == "__main__":
    main()
