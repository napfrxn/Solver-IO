"""Gestión centralizada y segura del estado de sesión (st.session_state) en Streamlit."""

from __future__ import annotations

from typing import Any

import streamlit as st

from examples.preset_problems import get_preset_cases
from src.domain.enums import ConstraintSense, OptimizationType, VariableSign
from src.domain.models import Constraint, LPProblem, SolverResult, Variable

_WIDGET_PREFIX = "wf_"


def _clear_widget_keys() -> None:
    """Elimina claves temporales de widgets para evitar conflictos al recargar presets o filas."""
    stale_keys = [key for key in st.session_state.keys() if str(key).startswith(_WIDGET_PREFIX)]
    for key in stale_keys:
        del st.session_state[key]


def _problem_to_constraint_dicts(problem: LPProblem) -> list[dict[str, Any]]:
    """Convierte las restricciones de un LPProblem en diccionarios editables para la UI."""
    rows: list[dict[str, Any]] = []
    for idx, constr in enumerate(problem.constraints, start=1):
        rows.append(
            {
                "name": constr.name or f"R{idx}",
                "a1": float(constr.a1),
                "a2": float(constr.a2),
                "sense": constr.sense,
                "rhs": float(constr.rhs),
            }
        )
    return rows


def init_session_state() -> None:
    """Inicializa st.session_state con valores por defecto basados en el primer preset 2D."""
    if st.session_state.get("initialized"):
        return

    default_case = get_preset_cases()[0]
    problem = default_case.problem

    st.session_state["initialized"] = True
    st.session_state["form_version"] = 0
    st.session_state["selected_preset"] = default_case.title
    st.session_state["problem_name"] = problem.name
    st.session_state["objective_type"] = problem.objective_type
    st.session_state["c1"] = float(problem.c1)
    st.session_state["c2"] = float(problem.c2)
    st.session_state["x1_sign"] = problem.x1_var.sign
    st.session_state["x2_sign"] = problem.x2_var.sign
    st.session_state["constraints"] = _problem_to_constraint_dicts(problem)
    st.session_state["use_fractions"] = False
    st.session_state["decimals"] = 4
    st.session_state["show_infeasible"] = True
    st.session_state["solver_result"] = None
    st.session_state["last_solved_problem"] = None


def load_preset_into_state(problem: LPProblem, preset_title: str) -> None:
    """Carga un problema predefinido en el estado actual reiniciando claves de widgets.

    Args:
        problem: Instancia validada de LPProblem 2D.
        preset_title: Título del preset seleccionado en la barra lateral.
    """
    _clear_widget_keys()
    st.session_state["form_version"] = int(st.session_state.get("form_version", 0)) + 1
    st.session_state["selected_preset"] = preset_title
    st.session_state["problem_name"] = problem.name
    st.session_state["objective_type"] = problem.objective_type
    st.session_state["c1"] = float(problem.c1)
    st.session_state["c2"] = float(problem.c2)
    st.session_state["x1_sign"] = problem.x1_var.sign
    st.session_state["x2_sign"] = problem.x2_var.sign
    st.session_state["constraints"] = _problem_to_constraint_dicts(problem)
    st.session_state["solver_result"] = None
    st.session_state["last_solved_problem"] = None


def add_constraint_row() -> None:
    """Añade una nueva restricción lineal por defecto al modelo actual."""
    constraints: list[dict[str, Any]] = st.session_state["constraints"]
    next_idx = len(constraints) + 1
    constraints.append(
        {
            "name": f"R{next_idx}",
            "a1": 1.0,
            "a2": 1.0,
            "sense": ConstraintSense.LEQ,
            "rhs": 10.0,
        }
    )


def remove_constraint_row(index: int) -> None:
    """Elimina la restricción en el índice dado (si queda al menos una) y renumera claves."""
    constraints: list[dict[str, Any]] = st.session_state["constraints"]
    if len(constraints) <= 1 or not (0 <= index < len(constraints)):
        return

    constraints.pop(index)
    for idx, row in enumerate(constraints, start=1):
        if row["name"].startswith("R") and row["name"][1:].isdigit():
            row["name"] = f"R{idx}"

    _clear_widget_keys()
    st.session_state["form_version"] = int(st.session_state.get("form_version", 0)) + 1


def build_problem_from_state() -> LPProblem:
    """Construye y valida un objeto LPProblem a partir del estado actual de la sesión.

    Returns:
        Instancia inmutable y validada de LPProblem en 2 variables.

    Raises:
        InvalidProblemError: Si la formulación resulta inválida según Pydantic v2.
        ValueError: Si algún coeficiente o lado derecho no es finito.
    """
    variables = [
        Variable(name="x1", index=0, sign=st.session_state["x1_sign"]),
        Variable(name="x2", index=1, sign=st.session_state["x2_sign"]),
    ]

    constraints = [
        Constraint(
            name=str(row.get("name", f"R{idx}")).strip() or f"R{idx}",
            coefficients=[float(row["a1"]), float(row["a2"])],
            sense=row["sense"],
            rhs=float(row["rhs"]),
        )
        for idx, row in enumerate(st.session_state["constraints"], start=1)
    ]

    return LPProblem(
        name=str(st.session_state.get("problem_name", "Modelo 2D")).strip() or "Modelo 2D",
        objective_type=st.session_state["objective_type"],
        objective_coefficients=[
            float(st.session_state["c1"]),
            float(st.session_state["c2"]),
        ],
        variables=variables,
        constraints=constraints,
    )


def save_solver_result(problem: LPProblem, result: SolverResult) -> None:
    """Almacena en sesión el último modelo resuelto y su SolverResult."""
    st.session_state["last_solved_problem"] = problem
    st.session_state["solver_result"] = result
