"""Gestión aislada de st.session_state para el módulo de la Diligencia (PD)."""

from __future__ import annotations

import streamlit as st

from examples.stagecoach_presets import get_stagecoach_preset_cases
from src.domain.enums import OptimizationType
from src.domain.stagecoach import (
    StagecoachProblem,
    StagecoachResult,
    StageTransition,
)

_SC_WIDGET_PREFIX = "sc_wf_"


def _clear_sc_widget_keys() -> None:
    """Elimina claves temporales de widgets del módulo de la Diligencia."""
    stale = [k for k in st.session_state.keys() if str(k).startswith(_SC_WIDGET_PREFIX)]
    for key in stale:
        del st.session_state[key]


def _problem_to_stages_text(problem: StagecoachProblem) -> list[str]:
    """Convierte las listas de estados por nivel en cadenas separadas por comas."""
    return [", ".join(level) for level in problem.stages]


def _problem_to_transition_map(
    problem: StagecoachProblem,
) -> dict[tuple[str, str], float]:
    """Convierte la lista de transiciones en un diccionario {(origen, destino): costo}."""
    return {(e.from_state, e.to_state): float(e.cost) for e in problem.transitions}


def init_stagecoach_state() -> None:
    """Inicializa el estado de sesión del Problema de la Diligencia con el preset clásico."""
    if st.session_state.get("sc_initialized"):
        return

    default_case = get_stagecoach_preset_cases()[0]
    problem = default_case.problem

    st.session_state["sc_initialized"] = True
    st.session_state["sc_form_version"] = 0
    st.session_state["sc_selected_preset"] = default_case.title
    st.session_state["sc_problem_name"] = problem.name
    st.session_state["sc_objective_type"] = problem.objective_type
    st.session_state["sc_stages_text"] = _problem_to_stages_text(problem)
    st.session_state["sc_transition_costs"] = _problem_to_transition_map(problem)
    st.session_state["sc_result"] = None
    st.session_state["sc_last_problem"] = None


def load_stagecoach_preset(problem: StagecoachProblem, preset_title: str) -> None:
    """Carga un preset de la Diligencia reiniciando claves de widgets sin colisiones."""
    _clear_sc_widget_keys()
    st.session_state["sc_form_version"] = (
        int(st.session_state.get("sc_form_version", 0)) + 1
    )
    st.session_state["sc_selected_preset"] = preset_title
    st.session_state["sc_problem_name"] = problem.name
    st.session_state["sc_objective_type"] = problem.objective_type
    st.session_state["sc_stages_text"] = _problem_to_stages_text(problem)
    st.session_state["sc_transition_costs"] = _problem_to_transition_map(problem)
    st.session_state["sc_result"] = None
    st.session_state["sc_last_problem"] = None


def add_intermediate_stage() -> None:
    """Inserta una nueva etapa intermedia antes del destino final."""
    stages_text: list[str] = st.session_state["sc_stages_text"]
    existing_states = {
        part.strip()
        for raw in stages_text
        for part in raw.split(",")
        if part.strip()
    }
    counter = len(stages_text)
    candidate = f"S{counter}_1"
    while candidate in existing_states:
        counter += 1
        candidate = f"S{counter}_1"

    stages_text.insert(-1, candidate)
    _clear_sc_widget_keys()
    st.session_state["sc_form_version"] = (
        int(st.session_state.get("sc_form_version", 0)) + 1
    )


def remove_intermediate_stage(level_idx: int) -> None:
    """Elimina una etapa intermedia (respetando al menos origen y destino)."""
    stages_text: list[str] = st.session_state["sc_stages_text"]
    if len(stages_text) <= 2 or not (0 < level_idx < len(stages_text) - 1):
        return
    stages_text.pop(level_idx)
    _clear_sc_widget_keys()
    st.session_state["sc_form_version"] = (
        int(st.session_state.get("sc_form_version", 0)) + 1
    )


def parse_stages_from_state() -> list[list[str]]:
    """Convierte las cadenas de etapas en listas de nombres de estado por nivel."""
    parsed: list[list[str]] = []
    for raw_level in st.session_state["sc_stages_text"]:
        states = [s.strip() for s in str(raw_level).split(",") if s.strip()]
        parsed.append(states)
    return parsed


def build_stagecoach_problem_from_state() -> StagecoachProblem:
    """Construye y valida un StagecoachProblem desde el estado de la sesión actual."""
    stages = parse_stages_from_state()
    cost_map: dict[tuple[str, str], float] = st.session_state["sc_transition_costs"]

    transitions: list[StageTransition] = []
    for lvl_idx in range(len(stages) - 1):
        for from_state in stages[lvl_idx]:
            for to_state in stages[lvl_idx + 1]:
                edge_cost = cost_map.get((from_state, to_state))
                if edge_cost is not None:
                    transitions.append(
                        StageTransition(
                            from_state=from_state,
                            to_state=to_state,
                            cost=float(edge_cost),
                        )
                    )

    return StagecoachProblem(
        name=str(st.session_state.get("sc_problem_name", "Diligencia")).strip()
        or "Diligencia",
        objective_type=st.session_state.get(
            "sc_objective_type", OptimizationType.MINIMIZE
        ),
        stages=stages,
        transitions=transitions,
    )


def save_stagecoach_result(
    problem: StagecoachProblem, result: StagecoachResult
) -> None:
    """Guarda en sesión el último StagecoachProblem resuelto y su StagecoachResult."""
    st.session_state["sc_last_problem"] = problem
    st.session_state["sc_result"] = result
