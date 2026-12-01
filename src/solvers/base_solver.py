"""Clase base abstracta para el algoritmo de resolución de Programación Lineal en 2D."""

from abc import ABC, abstractmethod

from src.domain.models import LPProblem, SolverResult


class BaseSolver(ABC):
    """Contrato base para el motor de resolución gráfica en R^2."""

    @abstractmethod
    def solve(self, problem: LPProblem) -> SolverResult:
        """Resuelve el problema de programación lineal bidimensional dado.

        Args:
            problem: Modelo del problema en 2 variables a optimizar.

        Returns:
            SolverResult con estado, punto óptimo, vértices, rectas frontera y pasos.

        Raises:
            SolverDomainError: Si ocurre un error en la formulación o cálculo geométrico.
        """
        raise NotImplementedError
