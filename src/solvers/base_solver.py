"""Clase base abstracta para los algoritmos de resolución matemática del sistema."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

ProblemT = TypeVar("ProblemT")
ResultT = TypeVar("ResultT")


class BaseSolver(ABC, Generic[ProblemT, ResultT]):
    """Contrato base genérico para los motores de resolución matemática."""

    @abstractmethod
    def solve(self, problem: ProblemT) -> ResultT:
        """Resuelve el problema matemático estructurado dado.

        Args:
            problem: Instancia validada del modelo de dominio a resolver.

        Returns:
            Resultado estructurado con solución óptima y trazabilidad paso a paso.

        Raises:
            SolverDomainError: Si ocurre un error en la formulación o cálculo.
        """
        raise NotImplementedError
