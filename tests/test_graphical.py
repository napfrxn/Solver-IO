"""Pruebas unitarias exhaustivas para GraphicalSolver, Plotter 2D y LaTeX Formatter."""

from __future__ import annotations

import sys

import plotly.graph_objects as go
import pytest

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    SolutionStatus,
    VariableSign,
)
from src.domain.models import Constraint, LPProblem, Variable
from src.solvers.graphical_solver import GraphicalSolver
from src.visualization.latex_formatter import (
    format_boundary_line_latex,
    format_lp_problem_latex,
    format_vertex_evaluation_latex,
    format_vertices_dataframe,
)
from src.visualization.plotter_2d import compute_bounding_box, plot_graphical_2d


def _default_vars(
    sign1: VariableSign = VariableSign.NON_NEGATIVE,
    sign2: VariableSign = VariableSign.NON_NEGATIVE,
) -> list[Variable]:
    return [
        Variable(name="x1", index=0, sign=sign1),
        Variable(name="x2", index=1, sign=sign2),
    ]


def test_case1_canonical_max_leq_wyndor() -> None:
    """Caso 1: Maximización estándar con restricciones <= (Wyndor Glass Co.)."""
    problem = LPProblem(
        name="Wyndor Glass",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[3.0, 5.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 0.0], sense=ConstraintSense.LEQ, rhs=4.0),
            Constraint(name="R2", coefficients=[0.0, 2.0], sense=ConstraintSense.LEQ, rhs=12.0),
            Constraint(name="R3", coefficients=[3.0, 2.0], sense=ConstraintSense.LEQ, rhs=18.0),
        ],
    )

    solver = GraphicalSolver()
    result = solver.solve(problem)

    assert result.status == SolutionStatus.OPTIMAL
    assert result.objective_value == pytest.approx(36.0, abs=1e-5)
    assert result.optimal_point["x1"] == pytest.approx(2.0, abs=1e-5)
    assert result.optimal_point["x2"] == pytest.approx(6.0, abs=1e-5)
    assert result.is_region_bounded is True
    assert result.is_degenerate is False
    assert len(result.feasible_vertices) == 5
    assert len(result.steps) == 5
    assert all(step.step_number == idx for idx, step in enumerate(result.steps, start=1))

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    trace_names = [trace.name for trace in fig.data]
    assert "Región factible" in trace_names
    assert any("Isovalor Z*" in name for name in trace_names if name)
    assert any("Punto óptimo" in name for name in trace_names if name)


def test_case2_min_geq_open_region_finite_optimum() -> None:
    """Caso 2: Minimización con >= (región abierta pero con óptimo finito)."""
    problem = LPProblem(
        name="Dieta Min",
        objective_type=OptimizationType.MINIMIZE,
        objective_coefficients=[0.4, 0.5],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[0.3, 0.1], sense=ConstraintSense.GEQ, rhs=2.7),
            Constraint(name="R2", coefficients=[0.5, 0.5], sense=ConstraintSense.GEQ, rhs=6.0),
        ],
    )

    result = GraphicalSolver().solve(problem)

    assert result.status == SolutionStatus.OPTIMAL
    assert result.objective_value == pytest.approx(4.8, abs=1e-5)
    assert result.optimal_point["x1"] == pytest.approx(12.0, abs=1e-5)
    assert result.optimal_point["x2"] == pytest.approx(0.0, abs=1e-5)
    assert result.is_region_bounded is False
    assert len(result.recession_directions) > 0

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    assert any(trace.fill == "toself" for trace in fig.data)

    # Con pendiente más pronunciada (0.6x1 + 0.5x2), el mínimo cae en el cruce (7.5, 4.5)
    problem_interior = LPProblem(
        name="Dieta Min Interior",
        objective_type=OptimizationType.MINIMIZE,
        objective_coefficients=[0.6, 0.5],
        variables=_default_vars(),
        constraints=problem.constraints,
    )
    res_int = GraphicalSolver().solve(problem_interior)
    assert res_int.status == SolutionStatus.OPTIMAL
    assert res_int.optimal_point["x1"] == pytest.approx(7.5, abs=1e-5)
    assert res_int.optimal_point["x2"] == pytest.approx(4.5, abs=1e-5)
    assert res_int.objective_value == pytest.approx(6.75, abs=1e-5)


def test_case3_and_case4_equality_constraints_1d_segment() -> None:
    """Casos 3 y 4: Restricciones de igualdad (=) y mixtas generando segmento 1D."""
    prob_eq = LPProblem(
        name="Igualdad Pura",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[2.0, 3.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 1.0], sense=ConstraintSense.EQ, rhs=4.0),
            Constraint(name="R2", coefficients=[2.0, 1.0], sense=ConstraintSense.LEQ, rhs=6.0),
        ],
    )
    res_eq = GraphicalSolver().solve(prob_eq)
    assert res_eq.status == SolutionStatus.OPTIMAL
    assert res_eq.optimal_point["x1"] == pytest.approx(0.0, abs=1e-5)
    assert res_eq.optimal_point["x2"] == pytest.approx(4.0, abs=1e-5)
    assert res_eq.objective_value == pytest.approx(12.0, abs=1e-5)

    prob_mix = LPProblem(
        name="Mixto Clasico",
        objective_type=OptimizationType.MINIMIZE,
        objective_coefficients=[4.0, 1.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[3.0, 1.0], sense=ConstraintSense.EQ, rhs=3.0),
            Constraint(name="R2", coefficients=[4.0, 3.0], sense=ConstraintSense.GEQ, rhs=6.0),
            Constraint(name="R3", coefficients=[1.0, 2.0], sense=ConstraintSense.LEQ, rhs=4.0),
        ],
    )
    res_mix = GraphicalSolver().solve(prob_mix)
    assert res_mix.status == SolutionStatus.OPTIMAL
    assert res_mix.optimal_point["x1"] == pytest.approx(0.4, abs=1e-5)
    assert res_mix.optimal_point["x2"] == pytest.approx(1.8, abs=1e-5)
    assert res_mix.objective_value == pytest.approx(3.4, abs=1e-5)
    assert len(res_mix.feasible_vertices) == 2

    fig = plot_graphical_2d(prob_mix, res_mix)
    assert isinstance(fig, go.Figure)
    trace_names = [trace.name for trace in fig.data]
    assert "Región factible (segmento)" in trace_names
    assert not any(trace.fill == "toself" for trace in fig.data)


def test_single_point_feasible_region_two_equalities() -> None:
    """Dos igualdades que colapsan la región factible a un punto único 0D."""
    problem = LPProblem(
        name="Punto Unico",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[5.0, 2.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 1.0], sense=ConstraintSense.EQ, rhs=4.0),
            Constraint(name="R2", coefficients=[1.0, -1.0], sense=ConstraintSense.EQ, rhs=0.0),
        ],
    )
    result = GraphicalSolver().solve(problem)
    assert result.status == SolutionStatus.OPTIMAL
    assert result.optimal_point["x1"] == pytest.approx(2.0, abs=1e-5)
    assert result.optimal_point["x2"] == pytest.approx(2.0, abs=1e-5)
    assert result.objective_value == pytest.approx(14.0, abs=1e-5)

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    assert "Región factible (punto único)" in [trace.name for trace in fig.data]


def test_case5_free_and_non_positive_variables_negative_rhs() -> None:
    """Caso 5: x1 libre, x2 <= 0 y lado derecho negativo (b_i < 0)."""
    problem = LPProblem(
        name="Signos Mixtos",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[2.0, -3.0],
        variables=_default_vars(VariableSign.FREE, VariableSign.NON_POSITIVE),
        constraints=[
            Constraint(name="R1", coefficients=[-1.0, 1.0], sense=ConstraintSense.LEQ, rhs=-2.0),
            Constraint(name="R2", coefficients=[1.0, -2.0], sense=ConstraintSense.LEQ, rhs=6.0),
            Constraint(name="R3", coefficients=[1.0, 0.0], sense=ConstraintSense.LEQ, rhs=4.0),
        ],
    )

    result = GraphicalSolver().solve(problem)

    assert result.status == SolutionStatus.OPTIMAL
    assert result.optimal_point["x1"] == pytest.approx(4.0, abs=1e-5)
    assert result.optimal_point["x2"] == pytest.approx(-1.0, abs=1e-5)
    assert result.objective_value == pytest.approx(11.0, abs=1e-5)
    assert result.is_region_bounded is True
    assert len(result.feasible_vertices) == 4

    # Solo debe existir frontera de signo para x2 <= 0 (x1 es libre)
    sign_lines = [line for line in result.boundary_lines if line.is_sign_boundary]
    assert len(sign_lines) == 1
    assert sign_lines[0].sense == ConstraintSense.LEQ
    assert sign_lines[0].label == "Eje x2 = 0"

    # Verificar etiquetas de ejes en cruces con nombre de variable personalizado
    custom_prob = LPProblem(
        name="Personalizado",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[1.0, 1.0],
        variables=[
            Variable(name="u", index=0, sign=VariableSign.NON_NEGATIVE),
            Variable(name="v", index=1, sign=VariableSign.NON_NEGATIVE),
        ],
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=4.0),
        ],
    )
    custom_res = GraphicalSolver().solve(custom_prob)
    origin_cand = [
        c for c in custom_res.all_candidates if abs(c.x1) < 1e-9 and abs(c.x2) < 1e-9
    ][0]
    assert origin_cand.intersecting_lines == ("Eje u = 0", "Eje v = 0")

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    x_min, x_max, y_min, y_max = compute_bounding_box(problem, result)
    assert x_min < -2.0 and x_max > 4.0
    assert y_min < -4.0 and y_max > 0.0


def test_case6_unbounded_analytical_detection() -> None:
    """Caso 6: Solución no acotada (UNBOUNDED) detectada por direcciones de recesión."""
    problem = LPProblem(
        name="No Acotado",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[2.0, 1.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, -1.0], sense=ConstraintSense.LEQ, rhs=10.0),
            Constraint(name="R2", coefficients=[2.0, -1.0], sense=ConstraintSense.LEQ, rhs=40.0),
        ],
    )

    result = GraphicalSolver().solve(problem)

    assert result.status == SolutionStatus.UNBOUNDED
    assert result.objective_value is None
    assert result.optimal_point == {}
    assert result.is_region_bounded is False
    assert len(result.recession_directions) > 0

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    assert any(trace.fill == "toself" for trace in fig.data)
    assert "Dirección de mejora ilimitada" in [trace.name for trace in fig.data]


def test_unbounded_single_halfplane_free_variables() -> None:
    """Semiplano abierto sin vértices (x1, x2 libres) con dirección interior de mejora."""
    problem = LPProblem(
        name="Semiplano Libre",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[1.0, 1.0],
        variables=_default_vars(VariableSign.FREE, VariableSign.FREE),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 1.0], sense=ConstraintSense.GEQ, rhs=2.0),
        ],
    )
    result = GraphicalSolver().solve(problem)
    assert result.status == SolutionStatus.UNBOUNDED
    assert result.objective_value is None

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)


def test_case7_infeasible_empty_region() -> None:
    """Caso 7: Región factible vacía (INFEASIBLE) y visualización de restricciones."""
    problem = LPProblem(
        name="Infactible",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[3.0, 2.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=2.0),
            Constraint(name="R2", coefficients=[2.0, 2.0], sense=ConstraintSense.GEQ, rhs=8.0),
        ],
    )

    result = GraphicalSolver().solve(problem)

    assert result.status == SolutionStatus.INFEASIBLE
    assert result.objective_value is None
    assert result.optimal_point == {}
    assert result.feasible_vertices == []

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    # Aunque es infactible, debe graficar las rectas de restricción (no región factible)
    assert not any(trace.fill == "toself" for trace in fig.data)
    assert any(trace.name and trace.name.startswith("R1:") for trace in fig.data)
    assert any(trace.name and trace.name.startswith("R2:") for trace in fig.data)


def test_infeasible_trivial_zero_constraint() -> None:
    """Restricción trivial imposible 0*x1 + 0*x2 >= 5 debe ser INFEASIBLE."""
    problem = LPProblem(
        name="Trivial Imposible",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[1.0, 1.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[0.0, 0.0], sense=ConstraintSense.GEQ, rhs=5.0),
            Constraint(name="R2", coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=10.0),
        ],
    )
    result = GraphicalSolver().solve(problem)
    assert result.status == SolutionStatus.INFEASIBLE


def test_case8_multiple_optima_edge() -> None:
    """Caso 8: Múltiples soluciones óptimas (arista óptima completa)."""
    problem = LPProblem(
        name="Multiples Optimos",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[6.0, 4.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 0.0], sense=ConstraintSense.LEQ, rhs=4.0),
            Constraint(name="R2", coefficients=[0.0, 2.0], sense=ConstraintSense.LEQ, rhs=12.0),
            Constraint(name="R3", coefficients=[3.0, 2.0], sense=ConstraintSense.LEQ, rhs=18.0),
        ],
    )

    result = GraphicalSolver().solve(problem)

    assert result.status == SolutionStatus.MULTIPLE_OPTIMA
    assert result.objective_value == pytest.approx(36.0, abs=1e-5)
    assert len(result.optimal_vertices) == 2
    opt_set = {(round(x, 4), round(y, 4)) for x, y in result.optimal_vertices}
    assert opt_set == {(2.0, 6.0), (4.0, 3.0)}

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    assert "Segmento de óptimos múltiples" in [trace.name for trace in fig.data]


def test_multiple_optima_unbounded_ray() -> None:
    """Múltiples óptimos a lo largo de un rayo paralelo a la función objetivo."""
    problem = LPProblem(
        name="Rayo Optimo",
        objective_type=OptimizationType.MINIMIZE,
        objective_coefficients=[1.0, 0.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 0.0], sense=ConstraintSense.GEQ, rhs=2.0),
        ],
    )
    result = GraphicalSolver().solve(problem)
    assert result.status == SolutionStatus.MULTIPLE_OPTIMA
    assert result.objective_value == pytest.approx(2.0, abs=1e-5)
    assert result.optimal_point["x1"] == pytest.approx(2.0, abs=1e-5)

    fig = plot_graphical_2d(problem, result)
    assert isinstance(fig, go.Figure)
    assert "Rayo de óptimos múltiples" in [trace.name for trace in fig.data]


def test_case9_degeneracy_and_deduplication() -> None:
    """Caso 9: Tres rectas concurriendo en (2, 2) -> degeneración y deduplicación."""
    problem = LPProblem(
        name="Degenerado",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[2.0, 3.0],
        variables=_default_vars(),
        constraints=[
            Constraint(name="R1", coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=4.0),
            Constraint(name="R2", coefficients=[1.0, 0.0], sense=ConstraintSense.LEQ, rhs=2.0),
            Constraint(name="R3", coefficients=[0.0, 1.0], sense=ConstraintSense.LEQ, rhs=2.0),
        ],
    )

    result = GraphicalSolver().solve(problem)

    assert result.status == SolutionStatus.OPTIMAL
    assert result.objective_value == pytest.approx(10.0, abs=1e-5)
    assert result.optimal_point["x1"] == pytest.approx(2.0, abs=1e-5)
    assert result.optimal_point["x2"] == pytest.approx(2.0, abs=1e-5)
    assert result.is_degenerate is True
    # El vértice (2, 2) debe aparecer una sola vez en feasible_vertices
    matches = [
        pt for pt in result.feasible_vertices if abs(pt[0] - 2.0) < 1e-6 and abs(pt[1] - 2.0) < 1e-6
    ]
    assert len(matches) == 1


def test_latex_formatter_and_dataframe() -> None:
    """Verifica el formateo LaTeX del modelo, rectas, vértices y DataFrame comparativo."""
    problem = LPProblem(
        name="Test LaTeX",
        objective_type=OptimizationType.MINIMIZE,
        objective_coefficients=[0.5, -1.0],
        variables=_default_vars(VariableSign.FREE, VariableSign.NON_POSITIVE),
        constraints=[
            Constraint(name="R1", coefficients=[3.0, 2.0], sense=ConstraintSense.EQ, rhs=1.5),
            Constraint(name="R2", coefficients=[1.0, -4.0], sense=ConstraintSense.GEQ, rhs=-2.0),
        ],
    )
    result = GraphicalSolver().solve(problem)

    model_tex_frac = format_lp_problem_latex(problem, use_fractions=True)
    assert r"\text{Minimizar } Z" in model_tex_frac
    assert r"\frac{1}{2}x_{1} - x_{2}" in model_tex_frac
    assert r"\frac{3}{2}" in model_tex_frac
    assert r"x_{1} \in \mathbb{R}" in model_tex_frac
    assert r"x_{2} \le 0" in model_tex_frac

    line_tex = format_boundary_line_latex(result.boundary_lines[0], use_fractions=True)
    assert "R1" in line_tex
    assert "=" in line_tex

    if result.all_candidates:
        v_tex = format_vertex_evaluation_latex(
            result.all_candidates[0], problem, use_fractions=True
        )
        assert "Z =" in v_tex

    df = format_vertices_dataframe(result, problem, use_fractions=True)
    assert list(df.columns) == [
        "Vértice",
        "Rectas",
        "Coordenada (x1, x2)",
        "¿Es Factible?",
        "Evaluación Z",
        "Estado",
    ]
    assert len(df) == len(result.all_candidates)


def test_architecture_isolation_no_forbidden_imports() -> None:
    """Verifica con AST que dominio y solver no importen UI ni optimizadores externos."""
    import ast
    from pathlib import Path

    for optimizer_mod in ("scipy", "pulp", "ortools", "cvxpy"):
        assert optimizer_mod not in sys.modules

    forbidden_roots = {
        "streamlit",
        "plotly",
        "matplotlib",
        "pandas",
        "scipy",
        "pulp",
        "ortools",
        "cvxpy",
    }

    for folder in ("src/domain", "src/solvers"):
        for py_file in Path(folder).glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        assert root not in forbidden_roots
                        assert not alias.name.startswith(("src.ui", "src.visualization"))
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    assert root not in forbidden_roots
                    assert not node.module.startswith(("src.ui", "src.visualization"))
