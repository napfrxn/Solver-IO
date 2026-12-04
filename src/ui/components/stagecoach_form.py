"""Componente de formulario editable para el Problema de la Diligencia (PD)."""

from __future__ import annotations

import streamlit as st

from src.domain.enums import OptimizationType
from src.domain.exceptions import SolverDomainError
from src.domain.stagecoach import StagecoachProblem
from src.solvers.stagecoach_solver import StagecoachSolver
from src.ui.stagecoach_state import (
    add_intermediate_stage,
    build_stagecoach_problem_from_state,
    parse_stages_from_state,
    remove_intermediate_stage,
    save_stagecoach_result,
)
from src.visualization.stagecoach_formatter import format_stagecoach_problem_latex


def render_stagecoach_form() -> StagecoachProblem | None:
    """Renderiza el constructor por etapas y matriz de costos para la Diligencia.

    Returns:
        Instancia validada de StagecoachProblem si el modelo actual es válido, o None.
    """
    ver = int(st.session_state["sc_form_version"])

    st.subheader("1. Constructor del Problema de la Diligencia (Red por Etapas)")

    col_name, col_obj = st.columns([2.2, 1.3])
    with col_name:
        st.session_state["sc_problem_name"] = st.text_input(
            "Nombre del problema",
            value=str(st.session_state["sc_problem_name"]),
            key=f"sc_wf_name_{ver}",
        )
    with col_obj:
        opt_options = [OptimizationType.MINIMIZE, OptimizationType.MAXIMIZE]
        st.session_state["sc_objective_type"] = st.selectbox(
            "Criterio de optimización",
            options=opt_options,
            index=opt_options.index(st.session_state["sc_objective_type"]),
            format_func=lambda opt: (
                "Minimizar costo total (Min)"
                if opt == OptimizationType.MINIMIZE
                else "Maximizar beneficio acumulado (Max)"
            ),
            key=f"sc_wf_obj_{ver}",
        )

    st.markdown("**Definición de niveles / etapas y estados (separados por comas)**")
    stages_text: list[str] = st.session_state["sc_stages_text"]
    stage_to_delete: int | None = None

    for lvl_idx in range(len(stages_text)):
        if lvl_idx == 0:
            lvl_label = "Origen (Nivel 1)"
            can_del = False
        elif lvl_idx == len(stages_text) - 1:
            lvl_label = f"Destino final (Nivel {lvl_idx + 1})"
            can_del = False
        else:
            lvl_label = f"Nivel intermedio {lvl_idx + 1}"
            can_del = len(stages_text) > 2

        col_lbl, col_txt, col_btn = st.columns([1.4, 3.2, 0.6])
        with col_lbl:
            st.markdown(f"**{lvl_label}**")
        with col_txt:
            stages_text[lvl_idx] = st.text_input(
                lvl_label,
                value=str(stages_text[lvl_idx]),
                label_visibility="collapsed",
                key=f"sc_wf_lvl_{ver}_{lvl_idx}",
                help="Separe múltiples estados con comas, por ejemplo: B, C, D",
            )
        with col_btn:
            if st.button(
                "🗑️",
                key=f"sc_wf_del_lvl_{ver}_{lvl_idx}",
                disabled=not can_del,
                help="Eliminar esta etapa intermedia",
            ):
                stage_to_delete = lvl_idx

    if stage_to_delete is not None:
        remove_intermediate_stage(stage_to_delete)
        st.rerun()

    if st.button("➕ Añadir etapa intermedia"):
        add_intermediate_stage()
        st.rerun()

    parsed_stages = parse_stages_from_state()
    cost_map: dict[tuple[str, str], float] = st.session_state["sc_transition_costs"]

    st.markdown("**Costos / Beneficios de transición c(sₜ, xₜ) por etapa**")
    st.caption("Deje una celda vacía (—) si no existe conexión directa entre ambos estados.")

    if len(parsed_stages) >= 2 and all(len(lvl) > 0 for lvl in parsed_stages):
        stage_tabs = st.tabs(
            [
                f"Etapa {t + 1}: {', '.join(parsed_stages[t])} → {', '.join(parsed_stages[t + 1])}"
                for t in range(len(parsed_stages) - 1)
            ]
        )
        for t_idx, tab in enumerate(stage_tabs):
            with tab:
                from_states = parsed_stages[t_idx]
                to_states = parsed_stages[t_idx + 1]
                header_cols = st.columns([1.1] + [1.2] * len(to_states))
                header_cols[0].caption(f"Desde s_{t_idx + 1}")
                for col_idx, dest in enumerate(to_states, start=1):
                    header_cols[col_idx].caption(f"Hacia {dest}")

                for src in from_states:
                    row_cols = st.columns([1.1] + [1.2] * len(to_states))
                    row_cols[0].markdown(f"**{src}**")
                    for col_idx, dest in enumerate(to_states, start=1):
                        existing = cost_map.get((src, dest))
                        val = row_cols[col_idx].number_input(
                            f"{src} -> {dest}",
                            value=float(existing) if existing is not None else None,
                            step=1.0,
                            format="%.4g",
                            placeholder="—",
                            label_visibility="collapsed",
                            key=f"sc_wf_edge_{ver}_{t_idx}_{src}_{dest}",
                        )
                        if val is None:
                            cost_map.pop((src, dest), None)
                        else:
                            cost_map[(src, dest)] = float(val)

    validated_problem: StagecoachProblem | None = None
    try:
        validated_problem = build_stagecoach_problem_from_state()
    except SolverDomainError as err:
        st.error(f"**Error en el modelo:** {err.message}\n\n💡 {err.user_hint}")
    except ValueError as err:
        st.error(f"**Dato inválido en las transiciones:** {err}")

    if validated_problem is not None:
        with st.container(border=True):
            st.caption("Formulación recursiva de Bellman en vivo (LaTeX)")
            st.latex(
                format_stagecoach_problem_latex(
                    validated_problem,
                    use_fractions=bool(st.session_state["use_fractions"]),
                    decimals=int(st.session_state["decimals"]),
                )
            )

    solve_clicked = st.button(
        "🚀 Resolver por Programación Dinámica (Hacia Atrás)",
        type="primary",
        use_container_width=True,
        disabled=validated_problem is None,
    )

    if solve_clicked and validated_problem is not None:
        try:
            result = StagecoachSolver().solve(validated_problem)
            save_stagecoach_result(validated_problem, result)
        except SolverDomainError as err:
            st.error(f"**No se pudo resolver la red:** {err.message}\n\n💡 {err.user_hint}")

    return validated_problem
