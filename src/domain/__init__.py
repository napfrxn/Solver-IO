"""Capa de Dominio de Programación Lineal en 2D (Método Gráfico)."""

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    SolutionStatus,
    VariableSign,
)
from src.domain.exceptions import (
    InfeasibleProblemError,
    InvalidProblemError,
    NumericalInstabilityError,
    SolverDomainError,
    UnboundedProblemError,
)
from src.domain.models import (
    BoundaryLine,
    Constraint,
    GraphicalStep,
    LPProblem,
    SolverResult,
    Variable,
    VertexEvaluation,
)

__all__ = [
    "ConstraintSense",
    "OptimizationType",
    "SolutionStatus",
    "VariableSign",
    "SolverDomainError",
    "InvalidProblemError",
    "InfeasibleProblemError",
    "UnboundedProblemError",
    "NumericalInstabilityError",
    "Variable",
    "Constraint",
    "LPProblem",
    "BoundaryLine",
    "VertexEvaluation",
    "GraphicalStep",
    "SolverResult",
]
