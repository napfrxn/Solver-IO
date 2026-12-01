"""Modelos de dominio matemático en R^2 y validación con Pydantic v2."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    SolutionStatus,
    VariableSign,
)
from src.domain.exceptions import InvalidProblemError
from src.utils.numeric import is_zero


class Variable(BaseModel):
    """Representa una de las dos variables de decisión (x1 o x2) en el modelo 2D."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(..., min_length=1, description="Nombre único de la variable (ej. x1, x2)")
    index: int = Field(..., ge=0, description="Índice 0-basado de la variable (0 o 1)")
    sign: VariableSign = Field(
        default=VariableSign.NON_NEGATIVE,
        description="Restricción de signo (>= 0, <= 0 o Libre)",
    )


class Constraint(BaseModel):
    """Representa una restricción lineal en 2 variables: a1*x1 + a2*x2 (<=, >=, =) b."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(default="", description="Nombre opcional o etiqueta de la restricción")
    coefficients: list[float] = Field(
        ...,
        description="Exactamente 2 coeficientes [a1, a2] correspondientes a x1 y x2",
    )
    sense: ConstraintSense = Field(
        ...,
        description="Operador de desigualdad o igualdad (<=, >=, =)",
    )
    rhs: float = Field(..., description="Lado derecho o término constante (b) de la restricción")

    @field_validator("coefficients")
    @classmethod
    def validate_coefficients(cls, coeffs: list[float]) -> list[float]:
        """Verifica que existan exactamente 2 coeficientes finitos (sin NaN ni Inf)."""
        if len(coeffs) != 2:
            raise ValueError(
                f"Cada restricción debe tener exactamente 2 coeficientes (x1 y x2), "
                f"pero se recibieron {len(coeffs)}."
            )
        for i, val in enumerate(coeffs):
            if math.isnan(val) or math.isinf(val):
                raise ValueError(f"El coeficiente en el índice {i} contiene NaN o Inf.")
        return [float(coeffs[0]), float(coeffs[1])]

    @field_validator("rhs")
    @classmethod
    def validate_rhs(cls, val: float) -> float:
        """Verifica que el lado derecho sea un número finito (sin NaN ni Inf)."""
        if math.isnan(val) or math.isinf(val):
            raise ValueError("El lado derecho (RHS) contiene NaN o Inf.")
        return float(val)

    @property
    def a1(self) -> float:
        """Coeficiente de la primera variable (x1)."""
        return self.coefficients[0]

    @property
    def a2(self) -> float:
        """Coeficiente de la segunda variable (x2)."""
        return self.coefficients[1]

    @property
    def is_trivial_zero(self) -> bool:
        """Indica si ambos coeficientes de la restricción son numéricamente cero."""
        return is_zero(self.a1) and is_zero(self.a2)


def _default_2d_variables() -> list[Variable]:
    """Genera las dos variables estándar por defecto: x1 >= 0 y x2 >= 0."""
    return [
        Variable(name="x1", index=0, sign=VariableSign.NON_NEGATIVE),
        Variable(name="x2", index=1, sign=VariableSign.NON_NEGATIVE),
    ]


class LPProblem(BaseModel):
    """Modelo completo e inmutable de un Problema de Programación Lineal en R^2."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(default="LP_Problem_2D", description="Nombre del problema")
    objective_type: OptimizationType = Field(..., description="Maximizar o Minimizar")
    objective_coefficients: list[float] = Field(
        ...,
        description="Exactamente 2 coeficientes [c1, c2] de la función objetivo",
    )
    variables: list[Variable] = Field(
        default_factory=_default_2d_variables,
        description="Exactamente 2 variables de decisión (x1 y x2)",
    )
    constraints: list[Constraint] = Field(
        ...,
        min_length=1,
        description="Lista no vacía de restricciones lineales en 2 variables",
    )

    @model_validator(mode="after")
    def validate_2d_model(self) -> LPProblem:
        """Valida que el problema esté bien formulado en exactamente 2 dimensiones."""
        if len(self.variables) != 2:
            raise InvalidProblemError(
                f"El Método Gráfico solo admite exactamente 2 variables de decisión "
                f"(se recibieron {len(self.variables)}).",
                user_hint="Defina exactamente 2 variables de decisión (x1 y x2).",
            )

        if len(self.objective_coefficients) != 2:
            raise InvalidProblemError(
                f"La función objetivo tiene {len(self.objective_coefficients)} coeficientes, "
                f"pero se esperaban exactamente 2 para (x1, x2).",
                user_hint="Ingrese un coeficiente objetivo para x1 y otro para x2.",
            )

        for i, c_val in enumerate(self.objective_coefficients):
            if math.isnan(c_val) or math.isinf(c_val):
                raise InvalidProblemError(
                    f"El coeficiente objetivo en la posición {i} es inválido (NaN o Inf)."
                )

        seen_names: set[str] = set()
        for idx, var in enumerate(self.variables):
            if var.name in seen_names:
                raise InvalidProblemError(
                    f"Nombre de variable duplicado: '{var.name}'.",
                    user_hint="Cada variable debe tener un nombre único.",
                )
            seen_names.add(var.name)

            if var.index != idx:
                raise InvalidProblemError(
                    f"El índice de la variable '{var.name}' ({var.index}) no coincide "
                    f"con su posición ({idx})."
                )

        for r_idx, constr in enumerate(self.constraints):
            if len(constr.coefficients) != 2:
                label = constr.name or f"Restricción #{r_idx + 1}"
                raise InvalidProblemError(
                    f"{label} tiene {len(constr.coefficients)} coeficientes (se esperaban 2).",
                    user_hint="Cada restricción debe tener 2 coeficientes (x1 y x2).",
                )

        return self

    @property
    def num_variables(self) -> int:
        """Número total de variables de decisión (siempre 2)."""
        return len(self.variables)

    @property
    def num_constraints(self) -> int:
        """Número total de restricciones explícitas."""
        return len(self.constraints)

    @property
    def c1(self) -> float:
        """Coeficiente de x1 en la función objetivo."""
        return self.objective_coefficients[0]

    @property
    def c2(self) -> float:
        """Coeficiente de x2 en la función objetivo."""
        return self.objective_coefficients[1]

    @property
    def x1_var(self) -> Variable:
        """Primera variable de decisión."""
        return self.variables[0]

    @property
    def x2_var(self) -> Variable:
        """Segunda variable de decisión."""
        return self.variables[1]

    def is_2d(self) -> bool:
        """Confirma si el problema es bidimensional (siempre True en modelos válidos)."""
        return len(self.variables) == 2

    def get_variable_names(self) -> list[str]:
        """Retorna la lista de nombres de las dos variables en orden."""
        return [v.name for v in self.variables]

    def evaluate_objective(self, x1: float, x2: float) -> float:
        """Evalúa la función objetivo Z(x1, x2) = c1*x1 + c2*x2 en un punto dado.

        Args:
            x1: Valor de la primera variable.
            x2: Valor de la segunda variable.

        Returns:
            Valor escalar de la función objetivo.
        """
        return self.c1 * x1 + self.c2 * x2


class BoundaryLine(BaseModel):
    """Representa una recta frontera en R^2 asociada a una restricción o signo de variable."""

    model_config = ConfigDict(frozen=True)

    label: str = Field(..., min_length=1, description="Etiqueta identificadora de la recta")
    a1: float = Field(..., description="Coeficiente de x1 en la ecuación a1*x1 + a2*x2 = rhs")
    a2: float = Field(..., description="Coeficiente de x2 en la ecuación a1*x1 + a2*x2 = rhs")
    rhs: float = Field(..., description="Término constante (lado derecho)")
    sense: ConstraintSense = Field(..., description="Sentido de la restricción asociada")
    is_sign_boundary: bool = Field(
        default=False,
        description="Indica si proviene de una restricción de signo (ej. x1 >= 0 o x2 <= 0)",
    )


class VertexEvaluation(BaseModel):
    """Representa un punto de intersección candidato evaluado en el Método Gráfico."""

    model_config = ConfigDict(frozen=True)

    label: str = Field(..., min_length=1, description="Identificador del vértice o punto (ej. V1)")
    x1: float = Field(..., description="Coordenada en el eje horizontal")
    x2: float = Field(..., description="Coordenada en el eje vertical")
    objective_value: float = Field(..., description="Valor evaluado de Z(x1, x2)")
    is_feasible: bool = Field(..., description="True si satisface todas las restricciones y signos")
    is_optimal: bool = Field(
        default=False,
        description="True si pertenece al conjunto de soluciones óptimas",
    )
    intersecting_lines: tuple[str, str] = Field(
        ...,
        description="Etiquetas del par de rectas frontera que generan la intersección",
    )
    violated_constraints: list[str] = Field(
        default_factory=list,
        description="Etiquetas de las restricciones o signos incumplidos cuando es infactible",
    )


class GraphicalStep(BaseModel):
    """Paso pedagógico e inmutable del procedimiento de resolución por Método Gráfico."""

    model_config = ConfigDict(frozen=True)

    step_number: int = Field(..., ge=1, description="Número secuencial del paso")
    title: str = Field(..., min_length=1, description="Título corto del paso")
    description: str = Field(..., min_length=1, description="Explicación pedagógica en español")
    latex: str = Field(default="", description="Fórmula o desarrollo matemático en LaTeX")
    details: list[str] = Field(
        default_factory=list,
        description="Lista de cálculos o hallazgos detallados dentro del paso",
    )


class SolverResult(BaseModel):
    """Resultado completo y trazable devuelto por el solver de Método Gráfico en R^2."""

    model_config = ConfigDict(frozen=True)

    status: SolutionStatus
    objective_value: float | None = None
    optimal_point: dict[str, float] = Field(default_factory=dict)
    optimal_vertices: list[tuple[float, float]] = Field(default_factory=list)
    feasible_vertices: list[tuple[float, float]] = Field(default_factory=list)
    all_candidates: list[VertexEvaluation] = Field(default_factory=list)
    boundary_lines: list[BoundaryLine] = Field(default_factory=list)
    is_region_bounded: bool = True
    recession_directions: list[tuple[float, float]] = Field(default_factory=list)
    is_degenerate: bool = False
    steps: list[GraphicalStep] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    message: str = ""
