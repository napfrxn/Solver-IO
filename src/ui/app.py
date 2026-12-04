"""Punto de entrada principal de la aplicación Streamlit — Solver Educativo de IO."""

from __future__ import annotations

from pathlib import Path
import sys

# Garantizar importaciones absolutas desde la raíz del repositorio al ejecutar con streamlit run
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from examples.preset_problems import get_preset_cases
from examples.stagecoach_presets import get_stagecoach_preset_cases
from src.domain.models import LPProblem, SolverResult
from src.domain.stagecoach import StagecoachProblem, StagecoachResult
from src.ui.components.graph_viewer import render_graph_and_vertices
from src.ui.components.problem_form import render_problem_form
from src.ui.components.stagecoach_form import render_stagecoach_form
from src.ui.components.stagecoach_viewer import (
    render_stagecoach_dp_tables,
    render_stagecoach_graph_and_routes,
    render_stagecoach_route_reconstruction,
)
from src.ui.components.step_viewer import render_solution_summary, render_step_by_step
from src.ui.stagecoach_state import init_stagecoach_state, load_stagecoach_preset
from src.ui.state import init_session_state, load_preset_into_state

_MODULE_GRAPHICAL = "Método Gráfico (PL 2D)"
_MODULE_STAGECOACH = "Problema de la Diligencia (PD Hacia Atrás)"


def _render_sidebar() -> str:
    """Renderiza la barra lateral con selector de módulo, presets y formato de salida."""
    with st.sidebar:
        st.header("Módulo de Optimización")
        selected_module = st.radio(
            "Seleccione el método",
            options=[_MODULE_GRAPHICAL, _MODULE_STAGECOACH],
            index=0,
            key="active_module",
        )

        st.divider()
        st.header("Configuración y Ejemplos")

        if selected_module == _MODULE_GRAPHICAL:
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
        else:
            sc_cases = get_stagecoach_preset_cases()
            sc_map = {case.title: case for case in sc_cases}
            sc_titles = list(sc_map.keys())
            current_sc = st.session_state.get("sc_selected_preset", sc_titles[0])
            default_sc_idx = sc_titles.index(current_sc) if current_sc in sc_titles else 0

            chosen_sc = st.selectbox(
                "Ejemplos de la Diligencia (PD)",
                options=sc_titles,
                index=default_sc_idx,
            )
            st.caption(sc_map[chosen_sc].summary)

            if st.button("📥 Cargar Ejemplo de Diligencia", use_container_width=True):
                load_stagecoach_preset(sc_map[chosen_sc].problem, chosen_sc)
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
        if selected_module == _MODULE_GRAPHICAL:
            st.session_state["show_infeasible"] = st.checkbox(
                "Mostrar intersecciones infactibles en la gráfica",
                value=bool(st.session_state["show_infeasible"]),
            )

    return selected_module


def _render_graphical_module() -> None:
    """Renderiza el flujo completo del Método Gráfico en R^2."""
    st.title("Solver de Programación Lineal — Método Gráfico (2D)")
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

def _render_stagecoach_module() -> None:
    """Renderiza el flujo completo del Problema de la Diligencia (PD hacia atrás)."""
    st.title("Problema de la Diligencia — Programación Dinámica (Hacia Atrás)")
    st.caption(
        "Resolución secuencial por etapas mediante la ecuación recursiva de Bellman "
        "sin solvers externos."
    )

    current_problem = render_stagecoach_form()

    st.divider()
    result: StagecoachResult | None = st.session_state.get("sc_result")
    solved_problem: StagecoachProblem | None = st.session_state.get("sc_last_problem")

    if result is None or solved_problem is None:
        st.info(
            "Configure las etapas y transiciones o cargue un ejemplo desde la barra lateral "
            "y presione **🚀 Resolver por Programación Dinámica (Hacia Atrás)**."
        )
        return

    if current_problem is not None and current_problem != solved_problem:
        st.warning(
            "La red fue editada después de la última ejecución. Presione "
            "**🚀 Resolver por Programación Dinámica (Hacia Atrás)** para actualizar."
        )

    use_fractions = bool(st.session_state["use_fractions"])
    decimals = int(st.session_state["decimals"])

    tab_net, tab_tables, tab_routes = st.tabs(
        [
            "🗺️ Red de Etapas y Ruta(s) Óptima(s)",
            "📊 Tablas PD Hacia Atrás (Etapa N → 1)",
            "🧭 Reconstrucción de Ruta(s)",
        ]
    )

    with tab_net:
        render_stagecoach_graph_and_routes(
            problem=solved_problem,
            result=result,
            use_fractions=use_fractions,
            decimals=decimals,
        )

    with tab_tables:
        render_stagecoach_dp_tables(
            result=result,
            use_fractions=use_fractions,
            decimals=decimals,
        )

    with tab_routes:
        render_stagecoach_route_reconstruction(
            problem=solved_problem,
            result=result,
            use_fractions=use_fractions,
            decimals=decimals,
        )


def main() -> None:
    """Ejecuta la aplicación principal del Solver Educativo de IO."""
    st.set_page_config(
        page_title="IO Educational Solver (PL 2D & PD)",
        page_icon="📐",
        layout="wide",
    )

    init_session_state()
    init_stagecoach_state()
    selected_module = _render_sidebar()

    if selected_module == _MODULE_GRAPHICAL:
        _render_graphical_module()
    else:
        _render_stagecoach_module()


if __name__ == "__main__":
    main()
