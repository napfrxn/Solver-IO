"""Pruebas unitarias para los modelos de dominio 2D y validaciones con Pydantic."""

import pytest

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    SolutionStatus,
    VariableSign,
)
from src.domain.exceptions import InvalidProblemError
from src.domain.models import (
    BoundaryLine,
    Constraint,
    GraphicalStep,
    LPProblem,
    SolverResult,
    Variable,
    VertexEvaluation,
)


def test_valid_lpproblem_2d_creation() -> None:
    vars_list = [
        Variable(name="x1", index=0, sign=VariableSign.NON_NEGATIVE),
        Variable(name="x2", index=1, sign=VariableSign.NON_NEGATIVE),
    ]
    constrs = [
        Constraint(name="R1", coefficients=[1.0, 0.0], sense=ConstraintSense.LEQ, rhs=4.0),
        Constraint(name="R2", coefficients=[0.0, 2.0], sense=ConstraintSense.LEQ, rhs=12.0),
    ]
    problem = LPProblem(
        name="Wyndor",
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[3.0, 5.0],
        variables=vars_list,
        constraints=constrs,
    )

    assert problem.num_variables == 2
    assert problem.num_constraints == 2
    assert problem.is_2d()
    assert problem.get_variable_names() == ["x1", "x2"]
    assert problem.c1 == 3.0
    assert problem.c2 == 5.0
    assert problem.evaluate_objective(2.0, 6.0) == pytest.approx(36.0)


def test_lpproblem_default_variables_and_signs() -> None:
    constrs = [
        Constraint(coefficients=[1.0, 1.0], sense=ConstraintSense.EQ, rhs=4.0),
        Constraint(coefficients=[2.0, -1.0], sense=ConstraintSense.GEQ, rhs=1.0),
    ]
    problem = LPProblem(
        objective_type=OptimizationType.MINIMIZE,
        objective_coefficients=[4.0, 1.0],
        constraints=constrs,
    )

    assert problem.get_variable_names() == ["x1", "x2"]
    assert problem.x1_var.sign == VariableSign.NON_NEGATIVE
    assert problem.x2_var.sign == VariableSign.NON_NEGATIVE

    free_problem = LPProblem(
        objective_type=OptimizationType.MAXIMIZE,
        objective_coefficients=[1.0, -2.0],
        variables=[
            Variable(name="x1", index=0, sign=VariableSign.FREE),
            Variable(name="x2", index=1, sign=VariableSign.NON_POSITIVE),
        ],
        constraints=constrs,
    )
    assert free_problem.x1_var.sign == VariableSign.FREE
    assert free_problem.x2_var.sign == VariableSign.NON_POSITIVE


def test_lpproblem_rejects_non_2d_variables() -> None:
    constrs = [Constraint(coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=5.0)]

    with pytest.raises(InvalidProblemError, match="exactamente 2 variables"):
        LPProblem(
            objective_type=OptimizationType.MAXIMIZE,
            objective_coefficients=[3.0, 2.0],
            variables=[Variable(name="x1", index=0)],
            constraints=constrs,
        )

    with pytest.raises(InvalidProblemError, match="exactamente 2 variables"):
        LPProblem(
            objective_type=OptimizationType.MAXIMIZE,
            objective_coefficients=[3.0, 2.0],
            variables=[
                Variable(name="x1", index=0),
                Variable(name="x2", index=1),
                Variable(name="x3", index=2),
            ],
            constraints=constrs,
        )


def test_invalid_objective_length() -> None:
    vars_list = [
        Variable(name="x1", index=0),
        Variable(name="x2", index=1),
    ]
    constrs = [Constraint(coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=5.0)]
    with pytest.raises(InvalidProblemError, match="coeficientes"):
        LPProblem(
            objective_type=OptimizationType.MAXIMIZE,
            objective_coefficients=[3.0],
            variables=vars_list,
            constraints=constrs,
        )


def test_invalid_constraint_length() -> None:
    with pytest.raises(ValueError, match="exactamente 2 coeficientes"):
        Constraint(coefficients=[1.0], sense=ConstraintSense.LEQ, rhs=5.0)

    with pytest.raises(ValueError, match="exactamente 2 coeficientes"):
        Constraint(coefficients=[1.0, 2.0, 3.0], sense=ConstraintSense.LEQ, rhs=5.0)


def test_duplicate_variable_names() -> None:
    vars_list = [
        Variable(name="x1", index=0),
        Variable(name="x1", index=1),
    ]
    constrs = [Constraint(coefficients=[1.0, 2.0], sense=ConstraintSense.LEQ, rhs=5.0)]
    with pytest.raises(InvalidProblemError, match="duplicado"):
        LPProblem(
            objective_type=OptimizationType.MAXIMIZE,
            objective_coefficients=[1.0, 2.0],
            variables=vars_list,
            constraints=constrs,
        )


def test_invalid_variable_index() -> None:
    vars_list = [
        Variable(name="x1", index=1),
        Variable(name="x2", index=0),
    ]
    constrs = [Constraint(coefficients=[1.0, 1.0], sense=ConstraintSense.LEQ, rhs=5.0)]
    with pytest.raises(InvalidProblemError, match="no coincide con su posición"):
        LPProblem(
            objective_type=OptimizationType.MAXIMIZE,
            objective_coefficients=[1.0, 1.0],
            variables=vars_list,
            constraints=constrs,
        )


def test_nan_or_inf_coefficients() -> None:
    with pytest.raises(ValueError, match="NaN o Inf"):
        Constraint(coefficients=[float("nan"), 1.0], sense=ConstraintSense.LEQ, rhs=5.0)

    with pytest.raises(ValueError, match="NaN o Inf"):
        Constraint(coefficients=[1.0, 2.0], sense=ConstraintSense.LEQ, rhs=float("inf"))


def test_graphical_result_and_step_structures() -> None:
    line = BoundaryLine(
        label="R1",
        a1=3.0,
        a2=2.0,
        rhs=18.0,
        sense=ConstraintSense.LEQ,
    )
    vertex = VertexEvaluation(
        label="V1",
        x1=2.0,
        x2=6.0,
        objective_value=36.0,
        is_feasible=True,
        is_optimal=True,
        intersecting_lines=("R2", "R3"),
    )
    step = GraphicalStep(
        step_number=1,
        title="Evaluación de vértices",
        description="Se evalúa la función objetivo en el vértice factible.",
        latex="Z(2, 6) = 3(2) + 5(6) = 36",
        details=["V1 = (2, 6) -> Z = 36"],
    )
    res = SolverResult(
        status=SolutionStatus.OPTIMAL,
        objective_value=36.0,
        optimal_point={"x1": 2.0, "x2": 6.0},
        optimal_vertices=[(2.0, 6.0)],
        feasible_vertices=[(0.0, 0.0), (4.0, 0.0), (4.0, 3.0), (2.0, 6.0), (0.0, 6.0)],
        all_candidates=[vertex],
        boundary_lines=[line],
        is_region_bounded=True,
        steps=[step],
        message="Solución óptima única encontrada.",
    )

    assert res.status == SolutionStatus.OPTIMAL
    assert res.objective_value == 36.0
    assert res.steps[0].step_number == 1
    assert res.all_candidates[0].is_optimal
