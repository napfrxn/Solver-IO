"""Catálogo de problemas canónicos en 2D para carga rápida en la interfaz."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.enums import ConstraintSense, OptimizationType, VariableSign
from src.domain.models import Constraint, LPProblem, Variable


@dataclass(frozen=True, slots=True)
class PresetCase:
    """Describe un problema ejemplo listo para cargar desde la interfaz."""

    title: str
    summary: str
    problem: LPProblem


def _vars(
    sign1: VariableSign = VariableSign.NON_NEGATIVE,
    sign2: VariableSign = VariableSign.NON_NEGATIVE,
) -> list[Variable]:
    """Construye el par estándar de variables (x1, x2) con los signos indicados."""
    return [
        Variable(name="x1", index=0, sign=sign1),
        Variable(name="x2", index=1, sign=sign2),
    ]


def get_preset_cases() -> list[PresetCase]:
    """Retorna la lista ordenada de los casos de prueba 2D del catálogo oficial."""
    return [
        PresetCase(
            title="1. Maximización Estándar (Wyndor Glass)",
            summary=(
                "Caso clásico de maximización con restricciones <= y óptimo único en (2, 6)."
            ),
            problem=LPProblem(
                name="Caso 1: Wyndor Glass Co.",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[3.0, 5.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[1.0, 0.0],
                        sense=ConstraintSense.LEQ,
                        rhs=4.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[0.0, 2.0],
                        sense=ConstraintSense.LEQ,
                        rhs=12.0,
                    ),
                    Constraint(
                        name="R3",
                        coefficients=[3.0, 2.0],
                        sense=ConstraintSense.LEQ,
                        rhs=18.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="2. Minimización con >= (Región Abierta)",
            summary=(
                "Región factible no acotada hacia el primer cuadrante, pero con mínimo finito "
                "en (12, 0), Z* = 4.8."
            ),
            problem=LPProblem(
                name="Caso 2: Minimización Región Abierta",
                objective_type=OptimizationType.MINIMIZE,
                objective_coefficients=[0.4, 0.5],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[0.3, 0.1],
                        sense=ConstraintSense.GEQ,
                        rhs=2.7,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[0.5, 0.5],
                        sense=ConstraintSense.GEQ,
                        rhs=6.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="3. Restricción de Igualdad (=, Región 1D)",
            summary=(
                "La igualdad x1 + x2 = 4 reduce la región factible a un segmento de recta 1D."
            ),
            problem=LPProblem(
                name="Caso 3: Restricción de Igualdad",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[2.0, 3.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[1.0, 1.0],
                        sense=ConstraintSense.EQ,
                        rhs=4.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[2.0, 1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=6.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="4. Problema Mixto (=, >=, <=)",
            summary=(
                "Combinación de operadores con solución fraccionaria exacta (2/5, 9/5) y Z* = 17/5."
            ),
            problem=LPProblem(
                name="Caso 4: Modelo Mixto Clásico",
                objective_type=OptimizationType.MINIMIZE,
                objective_coefficients=[4.0, 1.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[3.0, 1.0],
                        sense=ConstraintSense.EQ,
                        rhs=3.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[4.0, 3.0],
                        sense=ConstraintSense.GEQ,
                        rhs=6.0,
                    ),
                    Constraint(
                        name="R3",
                        coefficients=[1.0, 2.0],
                        sense=ConstraintSense.LEQ,
                        rhs=4.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="5. Variable Libre y No Positiva (b < 0)",
            summary=(
                "Incluye x1 libre en R, x2 <= 0 y lado derecho negativo b1 = -2."
            ),
            problem=LPProblem(
                name="Caso 5: Signos Mixtos y b < 0",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[2.0, -3.0],
                variables=_vars(VariableSign.FREE, VariableSign.NON_POSITIVE),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[-1.0, 1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=-2.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[1.0, -2.0],
                        sense=ConstraintSense.LEQ,
                        rhs=6.0,
                    ),
                    Constraint(
                        name="R3",
                        coefficients=[1.0, 0.0],
                        sense=ConstraintSense.LEQ,
                        rhs=4.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="6. Múltiples Soluciones Óptimas",
            summary=(
                "Función objetivo paralela a R3: toda la arista entre (2, 6) y (4, 3) es óptima."
            ),
            problem=LPProblem(
                name="Caso 6: Múltiples Óptimos",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[6.0, 4.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[1.0, 0.0],
                        sense=ConstraintSense.LEQ,
                        rhs=4.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[0.0, 2.0],
                        sense=ConstraintSense.LEQ,
                        rhs=12.0,
                    ),
                    Constraint(
                        name="R3",
                        coefficients=[3.0, 2.0],
                        sense=ConstraintSense.LEQ,
                        rhs=18.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="7. Solución No Acotada (Unbounded)",
            summary=(
                "La dirección de recesión permite incrementar Z indefinidamente."
            ),
            problem=LPProblem(
                name="Caso 7: Problema No Acotado",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[2.0, 1.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[1.0, -1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=10.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[2.0, -1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=40.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="8. Región Factible Vacía (Infactible)",
            summary=(
                "Restricciones contradictorias (x1 + x2 <= 2 y 2x1 + 2x2 >= 8) sin solución común."
            ),
            problem=LPProblem(
                name="Caso 8: Problema Infactible",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[3.0, 2.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[1.0, 1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=2.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[2.0, 2.0],
                        sense=ConstraintSense.GEQ,
                        rhs=8.0,
                    ),
                ],
            ),
        ),
        PresetCase(
            title="9. Vértice Degenerado",
            summary=(
                "Tres rectas frontera concurren simultáneamente en el vértice óptimo (2, 2)."
            ),
            problem=LPProblem(
                name="Caso 9: Vértice Degenerado",
                objective_type=OptimizationType.MAXIMIZE,
                objective_coefficients=[2.0, 3.0],
                variables=_vars(),
                constraints=[
                    Constraint(
                        name="R1",
                        coefficients=[1.0, 1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=4.0,
                    ),
                    Constraint(
                        name="R2",
                        coefficients=[1.0, 0.0],
                        sense=ConstraintSense.LEQ,
                        rhs=2.0,
                    ),
                    Constraint(
                        name="R3",
                        coefficients=[0.0, 1.0],
                        sense=ConstraintSense.LEQ,
                        rhs=2.0,
                    ),
                ],
            ),
        ),
    ]


def get_preset_catalog() -> dict[str, LPProblem]:
    """Retorna un diccionario {título: LPProblem} con todos los presets 2D."""
    return {case.title: case.problem for case in get_preset_cases()}


PRESET_PROBLEMS: dict[str, LPProblem] = get_preset_catalog()
