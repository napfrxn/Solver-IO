"""Componente de formulario constructor del modelo lineal en 2 variables (x1, x2)."""

from __future__ import annotations

import streamlit as st

from src.domain.enums import ConstraintSense, OptimizationType, VariableSign
from src.domain.exceptions import SolverDomainError
from src.domain.models import LPProblem
from src.solvers.graphical_solver import GraphicalSolver
from src.ui.state import (
    add_constraint_row,
    build_problem_from_state,
    remove_constraint_row,
    save_solver_result,
)
from src.visualization.latex_formatter import format_lp_problem_latex

_SIGN_LABELS: dict[VariableSign, str] = {
    VariableSign.NON_NEGATIVE: "≥ 0 (No negativa)",
    VariableSign.NON_POSITIVE: "≤ 0 (No positiva)",
    VariableSign.FREE: "∈ ℝ (Libre)",
}

_SENSE_OPTIONS: list[ConstraintSense] = [
    ConstraintSense.LEQ,
    ConstraintSense.GEQ,
    ConstraintSense.EQ,
]


def render_problem_form() -> LPProblem | None:
    """Renderiza el constructor del modelo 2D, vista previa LaTeX y botón de resolución.

    Returns:
        El LPProblem validado si la formulación actual es válida, o None si hay error.
    """
    ver = int(st.session_state["form_version"])

    st.subheader("1. Constructor del Modelo Lineal en ℝ² (x₁, x₂)")

    col_name, col_obj, col_c1, col_c2 = st.columns([2.2, 1.4, 1.2, 1.2])
    with col_name:
        st.session_state["problem_name"] = st.text_input(
            "Nombre del problema",
            value=st.session_state["problem_name"],
            key=f"wf_name_{ver}",
        )
    with col_obj:
        opt_options = [OptimizationType.MAXIMIZE, OptimizationType.MINIMIZE]
        st.session_state["objective_type"] = st.selectbox(
            "Objetivo",
            options=opt_options,
            index=opt_options.index(st.session_state["objective_type"]),
            format_func=lambda opt: (
                "Maximizar (Max Z)"
                if opt == OptimizationType.MAXIMIZE
                else "Minimizar (Min Z)"
            ),
            key=f"wf_obj_{ver}",
        )
    with col_c1:
        st.session_state["c1"] = st.number_input(
            "Coeficiente c₁ (x₁)",
            value=float(st.session_state["c1"]),
            step=0.5,
            format="%.4g",
            key=f"wf_c1_{ver}",
        )
    with col_c2:
        st.session_state["c2"] = st.number_input(
            "Coeficiente c₂ (x₂)",
            value=float(st.session_state["c2"]),
            step=0.5,
            format="%.4g",
            key=f"wf_c2_{ver}",
        )

    st.markdown("**Restricciones de signo de las variables**")
    sign_options = [
        VariableSign.NON_NEGATIVE,
        VariableSign.NON_POSITIVE,
        VariableSign.FREE,
    ]
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.session_state["x1_sign"] = st.selectbox(
            "Signo de x₁",
            options=sign_options,
            index=sign_options.index(st.session_state["x1_sign"]),
            format_func=lambda s: _SIGN_LABELS[s],
            key=f"wf_sign1_{ver}",
        )
    with col_s2:
        st.session_state["x2_sign"] = st.selectbox(
            "Signo de x₂",
            options=sign_options,
            index=sign_options.index(st.session_state["x2_sign"]),
            format_func=lambda s: _SIGN_LABELS[s],
            key=f"wf_sign2_{ver}",
        )

    st.markdown("**Restricciones lineales**")
    h_name, h_a1, h_a2, h_sense, h_rhs, h_del = st.columns([1.1, 1.3, 1.3, 1.0, 1.3, 0.7])
    h_name.caption("Etiqueta")
    h_a1.caption("Coef. x₁ (a₁)")
    h_a2.caption("Coef. x₂ (a₂)")
    h_sense.caption("Operador")
    h_rhs.caption("Lado derecho (b)")
    h_del.caption("Quitar")

    constraints = st.session_state["constraints"]
    can_delete = len(constraints) > 1
    row_to_delete: int | None = None

    for idx, row in enumerate(constraints):
        c_name, c_a1, c_a2, c_sense, c_rhs, c_del = st.columns([1.1, 1.3, 1.3, 1.0, 1.3, 0.7])
        with c_name:
            row["name"] = st.text_input(
                f"Etiqueta R{idx + 1}",
                value=str(row["name"]),
                label_visibility="collapsed",
                key=f"wf_rname_{ver}_{idx}",
            )
        with c_a1:
            row["a1"] = st.number_input(
                f"a1_{idx}",
                value=float(row["a1"]),
                step=0.5,
                format="%.4g",
                label_visibility="collapsed",
                key=f"wf_ra1_{ver}_{idx}",
            )
        with c_a2:
            row["a2"] = st.number_input(
                f"a2_{idx}",
                value=float(row["a2"]),
                step=0.5,
                format="%.4g",
                label_visibility="collapsed",
                key=f"wf_ra2_{ver}_{idx}",
            )
        with c_sense:
            row["sense"] = st.selectbox(
                f"sense_{idx}",
                options=_SENSE_OPTIONS,
                index=_SENSE_OPTIONS.index(row["sense"]),
                format_func=lambda s: s.value,
                label_visibility="collapsed",
                key=f"wf_rsense_{ver}_{idx}",
            )
        with c_rhs:
            row["rhs"] = st.number_input(
                f"rhs_{idx}",
                value=float(row["rhs"]),
                step=0.5,
                format="%.4g",
                label_visibility="collapsed",
                key=f"wf_rrhs_{ver}_{idx}",
            )
        with c_del:
            if st.button(
                "🗑️",
                key=f"wf_rdel_{ver}_{idx}",
                disabled=not can_delete,
                help="Eliminar esta restricción",
            ):
                row_to_delete = idx

    if row_to_delete is not None:
        remove_constraint_row(row_to_delete)
        st.rerun()

    col_add, col_solve = st.columns([1.4, 2.6])
    with col_add:
        if st.button("➕ Añadir restricción", use_container_width=True):
            add_constraint_row()
            st.rerun()

    # Validación y vista previa en vivo en LaTeX
    validated_problem: LPProblem | None = None
    try:
        validated_problem = build_problem_from_state()
    except SolverDomainError as err:
        st.error(f"**Error en el modelo:** {err.message}\n\n💡 {err.user_hint}")
    except ValueError as err:
        st.error(f"**Dato numérico inválido:** {err}")

    if validated_problem is not None:
        with st.container(border=True):
            st.caption("Vista previa matemática en vivo (LaTeX)")
            latex_model = format_lp_problem_latex(
                validated_problem,
                use_fractions=bool(st.session_state["use_fractions"]),
                decimals=int(st.session_state["decimals"]),
            )
            st.latex(latex_model)

    with col_solve:
        solve_clicked = st.button(
            "🚀 Resolver Gráficamente",
            type="primary",
            use_container_width=True,
            disabled=validated_problem is None,
        )

    if solve_clicked and validated_problem is not None:
        try:
            result = GraphicalSolver().solve(validated_problem)
            save_solver_result(validated_problem, result)
        except SolverDomainError as err:
            st.error(f"**No se pudo resolver el problema:** {err.message}\n\n💡 {err.user_hint}")

    return validated_problem
