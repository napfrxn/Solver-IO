"""Pruebas parametrizadas para los presets 2D y validación de la app Streamlit."""

from __future__ import annotations

import importlib

import plotly.graph_objects as go
import pytest
from streamlit.testing.v1 import AppTest

from examples.preset_problems import PRESET_PROBLEMS, PresetCase, get_preset_cases
from src.domain.enums import SolutionStatus
from src.domain.models import LPProblem
from src.solvers.graphical_solver import GraphicalSolver
from src.visualization.latex_formatter import (
    format_lp_problem_latex,
    format_vertices_dataframe,
)
from src.visualization.plotter_2d import plot_graphical_2d

_EXPECTED_OUTCOMES: dict[str, tuple[SolutionStatus, float | None]] = {
    "1. Maximización Estándar (Wyndor Glass)": (SolutionStatus.OPTIMAL, 36.0),
    "2. Minimización con >= (Región Abierta)": (SolutionStatus.OPTIMAL, 4.8),
    "3. Restricción de Igualdad (=, Región 1D)": (SolutionStatus.OPTIMAL, 12.0),
    "4. Problema Mixto (=, >=, <=)": (SolutionStatus.OPTIMAL, 3.4),
    "5. Variable Libre y No Positiva (b < 0)": (SolutionStatus.OPTIMAL, 11.0),
    "6. Múltiples Soluciones Óptimas": (SolutionStatus.MULTIPLE_OPTIMA, 36.0),
    "7. Solución No Acotada (Unbounded)": (SolutionStatus.UNBOUNDED, None),
    "8. Región Factible Vacía (Infactible)": (SolutionStatus.INFEASIBLE, None),
    "9. Vértice Degenerado": (SolutionStatus.OPTIMAL, 10.0),
}


@pytest.mark.parametrize("preset_case", get_preset_cases(), ids=lambda c: c.title)
def test_preset_solves_and_plots_cleanly(preset_case: PresetCase) -> None:
    """Cada preset 2D debe validarse, resolverse, formatearse en LaTeX y graficarse."""
    problem = preset_case.problem
    assert isinstance(problem, LPProblem)
    assert problem.is_2d()
    assert preset_case.title in PRESET_PROBLEMS

    result = GraphicalSolver().solve(problem)
    expected_status, expected_z = _EXPECTED_OUTCOMES[preset_case.title]
    assert result.status == expected_status

    if expected_z is None:
        assert result.objective_value is None
    else:
        assert result.objective_value == pytest.approx(expected_z, abs=1e-5)

    assert len(result.steps) == 5

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 1

    latex_str = format_lp_problem_latex(problem)
    assert r"\begin{aligned}" in latex_str

    df = format_vertices_dataframe(result, problem)
    assert len(df) == len(result.all_candidates)


def test_ui_app_import_and_streamlit_execution() -> None:
    """Verifica que src/ui/app.py importa y ejecuta sin excepciones en Streamlit."""
    app_module = importlib.import_module("src.ui.app")
    assert hasattr(app_module, "main")

    at = AppTest.from_file("src/ui/app.py", default_timeout=15)
    at.run()
    assert not at.exception

    # Presionar 'Resolver Gráficamente' sobre el preset inicial (Wyndor Glass)
    solve_buttons = [btn for btn in at.button if "Resolver" in btn.label]
    assert len(solve_buttons) == 1
    solve_buttons[0].click().run()
    assert not at.exception
    assert at.session_state["solver_result"] is not None
    assert at.session_state["solver_result"].status == SolutionStatus.OPTIMAL

    # Añadir una restricción y validar que no arroja errores de estado
    add_buttons = [btn for btn in at.button if "Añadir restricción" in btn.label]
    assert len(add_buttons) == 1
    initial_count = len(at.session_state["constraints"])
    add_buttons[0].click().run()
    assert not at.exception
    assert len(at.session_state["constraints"]) == initial_count + 1

    # Cargar otro preset desde la barra lateral y resolverlo
    preset_select = [
        sb for sb in at.sidebar.selectbox if "Problemas de Ejemplo" in sb.label
    ][0]
    preset_select.set_value("6. Múltiples Soluciones Óptimas").run()
    load_btn = [
        btn for btn in at.sidebar.button if "Cargar Preset" in btn.label
    ][0]
    load_btn.click().run()
    assert not at.exception
    assert at.session_state["solver_result"] is None

    solve_buttons = [btn for btn in at.button if "Resolver" in btn.label]
    solve_buttons[0].click().run()
    assert not at.exception
    assert at.session_state["solver_result"].status == SolutionStatus.MULTIPLE_OPTIMA
