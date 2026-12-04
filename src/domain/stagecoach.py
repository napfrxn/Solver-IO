"""Modelos de dominio matemático para el Problema de la Diligencia (PD hacia atrás)."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.domain.enums import OptimizationType, SolutionStatus
from src.domain.exceptions import InvalidProblemError


class StageTransition(BaseModel):
    """Representa una transición dirigida entre un estado de etapa t y uno de etapa t+1."""

    model_config = ConfigDict(frozen=True)

    from_state: str = Field(..., min_length=1, description="Estado origen s_t en la etapa t")
    to_state: str = Field(..., min_length=1, description="Estado destino x_t en la etapa t+1")
    cost: float = Field(..., description="Costo o beneficio inmediato c(s_t, x_t)")

    @field_validator("from_state", "to_state")
    @classmethod
    def validate_state_name(cls, val: str) -> str:
        """Verifica que el nombre del estado no esté vacío tras eliminar espacios."""
        cleaned = val.strip()
        if not cleaned:
            raise ValueError("El nombre del estado en una transición no puede estar vacío.")
        return cleaned

    @field_validator("cost")
    @classmethod
    def validate_cost(cls, val: float) -> float:
        """Verifica que el costo de transición sea finito (sin NaN ni Inf)."""
        if math.isnan(val) or math.isinf(val):
            raise ValueError("El costo de la transición contiene NaN o Inf.")
        return float(val)


class StagecoachProblem(BaseModel):
    """Modelo completo e inmutable del Problema de la Diligencia por etapas."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(
        default="Problema de la Diligencia",
        description="Nombre identificador del problema",
    )
    objective_type: OptimizationType = Field(
        default=OptimizationType.MINIMIZE,
        description="Minimizar costo total o Maximizar beneficio acumulado",
    )
    stages: list[list[str]] = Field(
        ...,
        description="Niveles ordenados de estados desde origen (nivel 0) hasta destino (nivel N)",
    )
    transitions: list[StageTransition] = Field(
        default_factory=list,
        description="Lista de transiciones dirigidas entre niveles consecutivos",
    )

    @model_validator(mode="after")
    def validate_staged_network(self) -> StagecoachProblem:
        """Valida estructura estratificada, unicidad de estados y consistencia de aristas."""
        if len(self.stages) < 2:
            raise InvalidProblemError(
                f"El Problema de la Diligencia requiere al menos 2 niveles de nodos "
                f"(origen y destino), pero se recibieron {len(self.stages)}.",
                user_hint="Defina al menos una etapa inicial (origen) y una final (destino).",
            )

        state_to_level: dict[str, int] = {}
        cleaned_stages: list[list[str]] = []

        for level_idx, stage_states in enumerate(self.stages):
            if not stage_states:
                raise InvalidProblemError(
                    f"El nivel {level_idx + 1} no puede estar vacío.",
                    user_hint="Cada etapa o nivel debe contener al menos un estado.",
                )

            cleaned_level: list[str] = []
            for raw_name in stage_states:
                state_name = raw_name.strip()
                if not state_name:
                    raise InvalidProblemError(
                        f"Existe un nombre de estado vacío en el nivel {level_idx + 1}.",
                        user_hint="Asigne un nombre válido a cada estado.",
                    )
                if state_name in state_to_level:
                    raise InvalidProblemError(
                        f"El estado '{state_name}' está duplicado en la red.",
                        user_hint="Cada estado debe tener un nombre único en todo el problema.",
                    )
                state_to_level[state_name] = level_idx
                cleaned_level.append(state_name)
            cleaned_stages.append(cleaned_level)

        if len(cleaned_stages[0]) != 1:
            raise InvalidProblemError(
                f"El nivel inicial debe tener exactamente 1 estado origen "
                f"(tiene {len(cleaned_stages[0])}).",
                user_hint="Deje un único nodo de salida en la primera posición de la red.",
            )

        if len(cleaned_stages[-1]) != 1:
            raise InvalidProblemError(
                f"El nivel final debe tener exactamente 1 estado destino "
                f"(tiene {len(cleaned_stages[-1])}).",
                user_hint="Deje un único nodo de llegada en la última posición de la red.",
            )

        seen_edges: set[tuple[str, str]] = set()
        for edge in self.transitions:
            if edge.from_state not in state_to_level:
                raise InvalidProblemError(
                    f"El estado origen '{edge.from_state}' de una transición no existe.",
                    user_hint="Verifique que todas las transiciones usen estados definidos.",
                )
            if edge.to_state not in state_to_level:
                raise InvalidProblemError(
                    f"El estado destino '{edge.to_state}' de una transición no existe.",
                    user_hint="Verifique que todas las transiciones usen estados definidos.",
                )

            from_lvl = state_to_level[edge.from_state]
            to_lvl = state_to_level[edge.to_state]
            if to_lvl != from_lvl + 1:
                raise InvalidProblemError(
                    f"Transición inválida '{edge.from_state}' -> '{edge.to_state}': "
                    f"debe conectar niveles consecutivos (nivel {from_lvl + 1} a "
                    f"nivel {from_lvl + 2}).",
                    user_hint=(
                        "En el modelo clásico por etapas, cada arista conecta un estado "
                        "de la etapa t con uno de la etapa t+1."
                    ),
                )

            pair = (edge.from_state, edge.to_state)
            if pair in seen_edges:
                raise InvalidProblemError(
                    f"Transición duplicada '{edge.from_state}' -> '{edge.to_state}'.",
                    user_hint="Solo puede existir una transición directa entre dos estados.",
                )
            seen_edges.add(pair)

        return self

    @property
    def num_decision_stages(self) -> int:
        """Número total de etapas de decisión N (= len(stages) - 1)."""
        return len(self.stages) - 1

    @property
    def start_state(self) -> str:
        """Nombre del único estado inicial (origen)."""
        return self.stages[0][0]

    @property
    def target_state(self) -> str:
        """Nombre del único estado final (destino)."""
        return self.stages[-1][0]

    def get_state_level(self, state_name: str) -> int:
        """Retorna el índice 0-basado de nivel donde se ubica el estado dado."""
        for idx, level in enumerate(self.stages):
            if state_name in level:
                return idx
        raise InvalidProblemError(f"Estado '{state_name}' no encontrado en el modelo.")


class CandidateTransitionEval(BaseModel):
    """Evaluación de una decisión candidata x_t desde el estado s_t en la etapa t."""

    model_config = ConfigDict(frozen=True)

    decision_state: str = Field(..., description="Estado destino candidato x_t")
    edge_cost: float = Field(..., description="Costo inmediato c(s_t, x_t)")
    future_value: float | None = Field(
        default=None,
        description="Valor acumulado óptimo f_{t+1}(x_t); None si x_t no alcanza destino",
    )
    total_value: float | None = Field(
        default=None,
        description="Suma c(s_t, x_t) + f_{t+1}(x_t); None si es inalcanzable",
    )
    is_reachable: bool = Field(
        default=True,
        description="True si x_t tiene al menos un camino válido hasta el destino",
    )
    is_optimal: bool = Field(
        default=False,
        description="True si esta decisión alcanza el valor óptimo f_t*(s_t)",
    )
    formula_latex: str = Field(
        default="",
        description="Cálculo de la suma en notación LaTeX",
    )


class StateDPDecision(BaseModel):
    """Fila de decisión de Programación Dinámica para un estado s_t en la etapa t."""

    model_config = ConfigDict(frozen=True)

    state: str = Field(..., description="Estado actual s_t")
    candidates: list[CandidateTransitionEval] = Field(
        default_factory=list,
        description="Evaluaciones candidato por candidato desde s_t",
    )
    optimal_value: float | None = Field(
        default=None,
        description="Valor óptimo acumulado f_t*(s_t); None si no alcanza destino",
    )
    optimal_decisions: list[str] = Field(
        default_factory=list,
        description="Lista de decisiones óptimas x_t*(s_t) (más de una si hay empate)",
    )
    is_reachable_to_target: bool = Field(
        default=True,
        description="True si existe al menos una ruta desde s_t al destino final",
    )
    has_tie: bool = Field(
        default=False,
        description="True si hay empate entre dos o más decisiones óptimas en s_t",
    )
    bellman_latex: str = Field(
        default="",
        description="Ecuación de Bellman instanciada para este estado en LaTeX",
    )


class StageDPTable(BaseModel):
    """Tabla completa e inmutable de la etapa t evaluada en PD hacia atrás."""

    model_config = ConfigDict(frozen=True)

    stage_number: int = Field(..., ge=1, description="Número de etapa de decisión t (N..1)")
    stage_label: str = Field(..., min_length=1, description="Etiqueta descriptiva de la etapa")
    input_states: list[str] = Field(
        ...,
        description="Estados de entrada s_t pertenecientes a la etapa t",
    )
    decision_states: list[str] = Field(
        ...,
        description="Estados de decisión posibles x_t en la etapa t+1",
    )
    rows: list[StateDPDecision] = Field(
        default_factory=list,
        description="Filas de evaluación para cada estado s_t de la etapa",
    )
    bellman_equation_latex: str = Field(
        default="",
        description="Ecuación general de Bellman para esta etapa",
    )
    explanation: str = Field(
        default="",
        description="Explicación pedagógica en español de los cálculos de la etapa",
    )


class StagecoachResult(BaseModel):
    """Resultado completo devuelto por StagecoachSolver (PD clásica hacia atrás)."""

    model_config = ConfigDict(frozen=True)

    status: SolutionStatus
    objective_type: OptimizationType
    optimal_value: float | None = None
    optimal_paths: list[list[str]] = Field(default_factory=list)
    stage_tables: list[StageDPTable] = Field(default_factory=list)
    state_values: dict[str, float | None] = Field(default_factory=dict)
    has_alternative_routes: bool = False
    warnings: list[str] = Field(default_factory=list)
    message: str = ""
