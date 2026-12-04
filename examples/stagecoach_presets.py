"""Catálogo de problemas ejemplo para el Problema de la Diligencia (PD hacia atrás)."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.enums import OptimizationType
from src.domain.stagecoach import StagecoachProblem, StageTransition


@dataclass(frozen=True, slots=True)
class StagecoachPresetCase:
    """Describe un caso ejemplo del Problema de la Diligencia para carga rápida."""

    title: str
    summary: str
    problem: StagecoachProblem


def get_stagecoach_preset_cases() -> list[StagecoachPresetCase]:
    """Retorna el catálogo ordenado de casos de prueba del Problema de la Diligencia."""
    return [
        StagecoachPresetCase(
            title="1. Diligencia Clásico (Hillier & Lieberman)",
            summary=(
                "Caso clásico de 4 etapas (A -> J) con costo mínimo f1*(A) = 11 "
                "y 3 rutas óptimas alternativas por empates."
            ),
            problem=StagecoachProblem(
                name="Diligencia Clásico (Hillier & Lieberman)",
                objective_type=OptimizationType.MINIMIZE,
                stages=[
                    ["A"],
                    ["B", "C", "D"],
                    ["E", "F", "G"],
                    ["H", "I"],
                    ["J"],
                ],
                transitions=[
                    StageTransition(from_state="A", to_state="B", cost=2.0),
                    StageTransition(from_state="A", to_state="C", cost=4.0),
                    StageTransition(from_state="A", to_state="D", cost=3.0),
                    StageTransition(from_state="B", to_state="E", cost=7.0),
                    StageTransition(from_state="B", to_state="F", cost=4.0),
                    StageTransition(from_state="B", to_state="G", cost=6.0),
                    StageTransition(from_state="C", to_state="E", cost=3.0),
                    StageTransition(from_state="C", to_state="F", cost=2.0),
                    StageTransition(from_state="C", to_state="G", cost=4.0),
                    StageTransition(from_state="D", to_state="E", cost=4.0),
                    StageTransition(from_state="D", to_state="F", cost=1.0),
                    StageTransition(from_state="D", to_state="G", cost=5.0),
                    StageTransition(from_state="E", to_state="H", cost=1.0),
                    StageTransition(from_state="E", to_state="I", cost=4.0),
                    StageTransition(from_state="F", to_state="H", cost=6.0),
                    StageTransition(from_state="F", to_state="I", cost=3.0),
                    StageTransition(from_state="G", to_state="H", cost=3.0),
                    StageTransition(from_state="G", to_state="I", cost=3.0),
                    StageTransition(from_state="H", to_state="J", cost=3.0),
                    StageTransition(from_state="I", to_state="J", cost=4.0),
                ],
            ),
        ),
        StagecoachPresetCase(
            title="2. Red Logística (Ruta Óptima Única)",
            summary=(
                "Red de 3 etapas con costos decimales y una única ruta óptima "
                "(S -> P2 -> Q1 -> T, costo 10.5)."
            ),
            problem=StagecoachProblem(
                name="Red Logística de Costo Mínimo",
                objective_type=OptimizationType.MINIMIZE,
                stages=[
                    ["S"],
                    ["P1", "P2"],
                    ["Q1", "Q2"],
                    ["T"],
                ],
                transitions=[
                    StageTransition(from_state="S", to_state="P1", cost=5.5),
                    StageTransition(from_state="S", to_state="P2", cost=3.0),
                    StageTransition(from_state="P1", to_state="Q1", cost=2.5),
                    StageTransition(from_state="P1", to_state="Q2", cost=4.0),
                    StageTransition(from_state="P2", to_state="Q1", cost=4.5),
                    StageTransition(from_state="P2", to_state="Q2", cost=6.0),
                    StageTransition(from_state="Q1", to_state="T", cost=3.0),
                    StageTransition(from_state="Q2", to_state="T", cost=2.0),
                ],
            ),
        ),
        StagecoachPresetCase(
            title="3. Maximización de Beneficio Acumulado",
            summary=(
                "Variante de maximización con Bellman (f1*(O) = 19 por ruta O -> N2 -> M2 -> D)."
            ),
            problem=StagecoachProblem(
                name="Maximización de Utilidad por Etapas",
                objective_type=OptimizationType.MAXIMIZE,
                stages=[
                    ["O"],
                    ["N1", "N2"],
                    ["M1", "M2"],
                    ["D"],
                ],
                transitions=[
                    StageTransition(from_state="O", to_state="N1", cost=4.0),
                    StageTransition(from_state="O", to_state="N2", cost=6.0),
                    StageTransition(from_state="N1", to_state="M1", cost=7.0),
                    StageTransition(from_state="N1", to_state="M2", cost=3.0),
                    StageTransition(from_state="N2", to_state="M1", cost=5.0),
                    StageTransition(from_state="N2", to_state="M2", cost=8.0),
                    StageTransition(from_state="M1", to_state="D", cost=6.0),
                    StageTransition(from_state="M2", to_state="D", cost=5.0),
                ],
            ),
        ),
        StagecoachPresetCase(
            title="4. Red Desconectada (Infactible)",
            summary=(
                "Ninguna secuencia de transiciones conecta el origen con el destino final."
            ),
            problem=StagecoachProblem(
                name="Red Desconectada (Sin Ruta)",
                objective_type=OptimizationType.MINIMIZE,
                stages=[
                    ["A"],
                    ["B", "C"],
                    ["D", "E"],
                    ["F"],
                ],
                transitions=[
                    StageTransition(from_state="A", to_state="B", cost=2.0),
                    StageTransition(from_state="B", to_state="D", cost=5.0),
                    StageTransition(from_state="C", to_state="E", cost=3.0),
                    StageTransition(from_state="E", to_state="F", cost=4.0),
                ],
            ),
        ),
    ]


def get_stagecoach_preset_catalog() -> dict[str, StagecoachProblem]:
    """Retorna un diccionario {título: StagecoachProblem} con los presets de Diligencia."""
    return {case.title: case.problem for case in get_stagecoach_preset_cases()}


STAGECOACH_PRESETS: dict[str, StagecoachProblem] = get_stagecoach_preset_catalog()
