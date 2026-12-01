"""Enumeraciones fuertemente tipadas para el dominio de Programación Lineal en 2D."""

from enum import Enum


class OptimizationType(str, Enum):
    """Sentido de optimización de la función objetivo."""

    MAXIMIZE = "MAXIMIZE"
    MINIMIZE = "MINIMIZE"


class ConstraintSense(str, Enum):
    """Operador relacional de una restricción lineal."""

    LEQ = "<="
    GEQ = ">="
    EQ = "="


class VariableSign(str, Enum):
    """Restricción de signo para una variable de decisión."""

    NON_NEGATIVE = "NON_NEGATIVE"  # x_j >= 0
    NON_POSITIVE = "NON_POSITIVE"  # x_j <= 0
    FREE = "FREE"                  # x_j libre en R


class SolutionStatus(str, Enum):
    """Estado final del proceso de optimización gráfica."""

    OPTIMAL = "OPTIMAL"
    MULTIPLE_OPTIMA = "MULTIPLE_OPTIMA"
    UNBOUNDED = "UNBOUNDED"
    INFEASIBLE = "INFEASIBLE"
