"""Pruebas unitarias e integración para el Problema de la Diligencia (PD hacia atrás)."""

from __future__ import annotations

import plotly.graph_objects as go
import pytest
from streamlit.testing.v1 import AppTest

from examples.stagecoach_presets import (
    STAGECOACH_PRESETS,
    StagecoachPresetCase,
    get_stagecoach_preset_cases,
)
from src.domain.enums import OptimizationType, SolutionStatus
from src.domain.exceptions import InvalidProblemError
from src.domain.stagecoach import StagecoachProblem, StageTransition
from src.solvers.stagecoach_solver import StagecoachSolver
from src.visualization.stagecoach_formatter import (
    format_stage_dp_dataframe,
    format_stagecoach_problem_latex,
    format_stagecoach_routes_latex,
)
from src.visualization.stagecoach_plotter import plot_stagecoach_network


def test_stagecoach_domain_validations() -> None:
    """Valida restricciones estructurales y numéricas de StagecoachProblem."""
    # Menos de 2 niveles
    with pytest.raises(InvalidProblemError, match="al menos 2 niveles"):
        StagecoachProblem(stages=[["A"]], transitions=[])

    # Nivel vacío
    with pytest.raises(InvalidProblemError, match="no puede estar vacío"):
        StagecoachProblem(stages=[["A"], [], ["Z"]], transitions=[])

    # Estado duplicado
    with pytest.raises(InvalidProblemError, match="duplicado"):
        StagecoachProblem(stages=[["A"], ["B"], ["B"]], transitions=[])

    # Más de un origen o más de un destino
    with pytest.raises(InvalidProblemError, match="1 estado origen"):
        StagecoachProblem(stages=[["A1", "A2"], ["Z"]], transitions=[])

    with pytest.raises(InvalidProblemError, match="1 estado destino"):
        StagecoachProblem(stages=[["A"], ["Z1", "Z2"]], transitions=[])

    # Transición con estado inexistente
    with pytest.raises(InvalidProblemError, match="no existe"):
        StagecoachProblem(
            stages=[["A"], ["Z"]],
            transitions=[StageTransition(from_state="A", to_state="X", cost=1.0)],
        )

    # Transición que salta niveles (A -> Z habiendo nivel intermedio B)
    with pytest.raises(InvalidProblemError, match="niveles consecutivos"):
        StagecoachProblem(
            stages=[["A"], ["B"], ["Z"]],
            transitions=[StageTransition(from_state="A", to_state="Z", cost=5.0)],
        )

    # Transición duplicada
    with pytest.raises(InvalidProblemError, match="duplicada"):
        StagecoachProblem(
            stages=[["A"], ["Z"]],
            transitions=[
                StageTransition(from_state="A", to_state="Z", cost=2.0),
                StageTransition(from_state="A", to_state="Z", cost=3.0),
            ],
        )

    # Costos NaN o Inf
    with pytest.raises(ValueError, match="NaN o Inf"):
        StageTransition(from_state="A", to_state="Z", cost=float("nan"))

    with pytest.raises(ValueError, match="NaN o Inf"):
        StageTransition(from_state="A", to_state="Z", cost=float("inf"))


def test_classic_stagecoach_hillier_lieberman_backward_dp() -> None:
    """Valida etapas inversas, Bellman, empates y las 3 rutas del caso clásico."""
    classic_case = get_stagecoach_preset_cases()[0]
    problem = classic_case.problem

    result = StagecoachSolver().solve(problem)

    assert result.status == SolutionStatus.MULTIPLE_OPTIMA
    assert result.has_alternative_routes is True
    assert result.optimal_value == pytest.approx(11.0, abs=1e-5)

    # Las tablas deben registrarse en orden inverso: Etapa 4, 3, 2, 1
    assert [t.stage_number for t in result.stage_tables] == [4, 3, 2, 1]

    # Verificar valores f*(s) exactos por estado
    expected_f = {
        "J": 0.0,
        "H": 3.0,
        "I": 4.0,
        "E": 4.0,
        "F": 7.0,
        "G": 6.0,
        "B": 11.0,
        "C": 7.0,
        "D": 8.0,
        "A": 11.0,
    }
    for state, val in expected_f.items():
        assert result.state_values[state] == pytest.approx(val, abs=1e-5)

    # Verificar detección de empates en Etapa 2 (B, D) y Etapa 1 (A)
    stage_2 = result.stage_tables[2]
    assert stage_2.stage_number == 2
    row_b = next(r for r in stage_2.rows if r.state == "B")
    row_c = next(r for r in stage_2.rows if r.state == "C")
    row_d = next(r for r in stage_2.rows if r.state == "D")
    assert row_b.has_tie is True
    assert row_b.optimal_decisions == ["E", "F"]
    assert row_c.has_tie is False
    assert row_c.optimal_decisions == ["E"]
    assert row_d.has_tie is True
    assert row_d.optimal_decisions == ["E", "F"]

    stage_1 = result.stage_tables[3]
    assert stage_1.stage_number == 1
    assert stage_1.rows[0].has_tie is True
    assert stage_1.rows[0].optimal_decisions == ["C", "D"]

    # Verificar reconstrucción exacta de las 3 rutas óptimas
    expected_paths = {
        ("A", "C", "E", "H", "J"),
        ("A", "D", "E", "H", "J"),
        ("A", "D", "F", "I", "J"),
    }
    assert {tuple(p) for p in result.optimal_paths} == expected_paths


def test_stagecoach_unique_optimum_and_maximize() -> None:
    """Verifica rutas únicas en minimización y maximización."""
    cases = get_stagecoach_preset_cases()

    min_unique_prob = cases[1].problem
    res_min = StagecoachSolver().solve(min_unique_prob)
    assert res_min.status == SolutionStatus.OPTIMAL
    assert res_min.has_alternative_routes is False
    assert res_min.optimal_value == pytest.approx(10.5, abs=1e-5)
    assert res_min.optimal_paths == [["S", "P2", "Q1", "T"]]

    max_prob = cases[2].problem
    res_max = StagecoachSolver().solve(max_prob)
    assert res_max.status == SolutionStatus.OPTIMAL
    assert res_max.objective_type == OptimizationType.MAXIMIZE
    assert res_max.optimal_value == pytest.approx(19.0, abs=1e-5)
    assert res_max.optimal_paths == [["O", "N2", "M2", "D"]]


def test_stagecoach_disconnected_and_dead_end_states() -> None:
    """Verifica red desconectada (INFEASIBLE) y rama muerta con ruta alternativa válida."""
    infeasible_prob = get_stagecoach_preset_cases()[3].problem
    res_inf = StagecoachSolver().solve(infeasible_prob)
    assert res_inf.status == SolutionStatus.INFEASIBLE
    assert res_inf.optimal_value is None
    assert res_inf.optimal_paths == []

    # Red donde B es callejón sin salida pero C sí llega al destino
    partial_prob = StagecoachProblem(
        name="Rama Muerta",
        objective_type=OptimizationType.MINIMIZE,
        stages=[["A"], ["B", "C"], ["D", "E"], ["Z"]],
        transitions=[
            StageTransition(from_state="A", to_state="B", cost=1.0),
            StageTransition(from_state="A", to_state="C", cost=3.0),
            StageTransition(from_state="B", to_state="D", cost=1.0),
            # D no tiene salida hacia Z
            StageTransition(from_state="C", to_state="E", cost=2.0),
            StageTransition(from_state="E", to_state="Z", cost=4.0),
        ],
    )
    res_partial = StagecoachSolver().solve(partial_prob)
    assert res_partial.status == SolutionStatus.OPTIMAL
    assert res_partial.optimal_value == pytest.approx(9.0, abs=1e-5)
    assert res_partial.optimal_paths == [["A", "C", "E", "Z"]]
    assert res_partial.state_values["D"] is None
    assert res_partial.state_values["B"] is None


def test_stagecoach_tie_tolerance_epsilon() -> None:
    """Verifica detección de empates con diferencia dentro de EPSILON."""
    problem = StagecoachProblem(
        name="Empate Numérico",
        objective_type=OptimizationType.MINIMIZE,
        stages=[["A"], ["B", "C"], ["Z"]],
        transitions=[
            StageTransition(from_state="A", to_state="B", cost=2.0),
            StageTransition(from_state="A", to_state="C", cost=2.0),
            StageTransition(from_state="B", to_state="Z", cost=3.0),
            StageTransition(from_state="C", to_state="Z", cost=3.0 + 1e-11),
        ],
    )
    res = StagecoachSolver().solve(problem)
    assert res.status == SolutionStatus.MULTIPLE_OPTIMA
    assert len(res.optimal_paths) == 2


def test_stagecoach_visualization_and_formatters() -> None:
    """Valida plotter Plotly, LaTeX de Bellman, rutas y DataFrames por etapa."""
    classic_prob = get_stagecoach_preset_cases()[0].problem
    classic_res = StagecoachSolver().solve(classic_prob)

    fig = plot_stagecoach_network(classic_prob, classic_res)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 3

    # Caso infactible también debe generar figura válida
    inf_prob = get_stagecoach_preset_cases()[3].problem
    inf_res = StagecoachSolver().solve(inf_prob)
    fig_inf = plot_stagecoach_network(inf_prob, inf_res)
    assert isinstance(fig_inf, go.Figure)

    # Formateador LaTeX
    prob_tex = format_stagecoach_problem_latex(classic_prob)
    assert r"\text{Minimizar }" in prob_tex
    assert r"f_{5}^*(J) = 0" in prob_tex

    routes_tex = format_stagecoach_routes_latex(classic_prob, classic_res)
    assert len(routes_tex) == 3
    assert all("11" in r for r in routes_tex)

    # DataFrame de la Etapa 2 (con empates) y Etapa 4 (última etapa)
    df_stage4 = format_stage_dp_dataframe(classic_res.stage_tables[0])
    assert list(df_stage4.columns) == ["Estado (s_4)", "J", "f_4*(s_4)", "x_4*(s_4)"]
    assert len(df_stage4) == 2

    df_stage2 = format_stage_dp_dataframe(classic_res.stage_tables[2])
    assert list(df_stage2.columns) == [
        "Estado (s_2)",
        "E",
        "F",
        "G",
        "f_2*(s_2)",
        "x_2*(s_2)",
    ]
    assert df_stage2.loc[0, "x_2*(s_2)"] == "E, F"


_EXPECTED_STAGECOACH_PRESETS: dict[str, tuple[SolutionStatus, float | None]] = {
    "1. Diligencia Clásico (Hillier & Lieberman)": (SolutionStatus.MULTIPLE_OPTIMA, 11.0),
    "2. Red Logística (Ruta Óptima Única)": (SolutionStatus.OPTIMAL, 10.5),
    "3. Maximización de Beneficio Acumulado": (SolutionStatus.OPTIMAL, 19.0),
    "4. Red Desconectada (Infactible)": (SolutionStatus.INFEASIBLE, None),
}


@pytest.mark.parametrize(
    "preset_case",
    get_stagecoach_preset_cases(),
    ids=lambda c: c.title,
)
def test_stagecoach_presets_solve_and_plot(preset_case: StagecoachPresetCase) -> None:
    """Cada preset de Diligencia debe resolverse y graficarse sin errores."""
    assert preset_case.title in STAGECOACH_PRESETS
    res = StagecoachSolver().solve(preset_case.problem)
    exp_status, exp_val = _EXPECTED_STAGECOACH_PRESETS[preset_case.title]
    assert res.status == exp_status
    if exp_val is None:
        assert res.optimal_value is None
    else:
        assert res.optimal_value == pytest.approx(exp_val, abs=1e-5)

    fig = plot_stagecoach_network(preset_case.problem, res)
    assert isinstance(fig, go.Figure)


def test_ui_stagecoach_module_execution() -> None:
    """Valida en Streamlit AppTest el cambio al módulo de la Diligencia y resolución."""
    at = AppTest.from_file("src/ui/app.py", default_timeout=15)
    at.run()
    assert not at.exception

    # Cambiar en barra lateral al módulo de la Diligencia
    module_radio = at.sidebar.radio[0]
    module_radio.set_value("Problema de la Diligencia (PD Hacia Atrás)").run()
    assert not at.exception

    # Resolver preset clásico inicial
    solve_btn = [btn for btn in at.button if "Programación Dinámica" in btn.label][0]
    solve_btn.click().run()
    assert not at.exception
    sc_res = at.session_state["sc_result"]
    assert sc_res is not None
    assert sc_res.status == SolutionStatus.MULTIPLE_OPTIMA
    assert sc_res.optimal_value == pytest.approx(11.0, abs=1e-5)
    assert len(sc_res.optimal_paths) == 3

    # Cargar ejemplo de Maximización y resolver
    sc_select = [
        sb for sb in at.sidebar.selectbox if "Ejemplos de la Diligencia" in sb.label
    ][0]
    sc_select.set_value("3. Maximización de Beneficio Acumulado").run()
    load_btn = [
        btn for btn in at.sidebar.button if "Cargar Ejemplo de Diligencia" in btn.label
    ][0]
    load_btn.click().run()
    assert not at.exception
    assert at.session_state["sc_result"] is None

    solve_btn = [btn for btn in at.button if "Programación Dinámica" in btn.label][0]
    solve_btn.click().run()
    assert not at.exception
    assert at.session_state["sc_result"].status == SolutionStatus.OPTIMAL
    assert at.session_state["sc_result"].optimal_value == pytest.approx(19.0, abs=1e-5)

    # Añadir etapa intermedia en la UI y verificar consistencia de session_state
    initial_levels = len(at.session_state["sc_stages_text"])
    add_stage_btn = [
        btn for btn in at.button if "Añadir etapa intermedia" in btn.label
    ][0]
    add_stage_btn.click().run()
    assert not at.exception
    assert len(at.session_state["sc_stages_text"]) == initial_levels + 1
