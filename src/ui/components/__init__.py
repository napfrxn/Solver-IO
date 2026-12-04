"""Componentes modulares de la interfaz Streamlit."""

from src.ui.components.graph_viewer import render_graph_and_vertices
from src.ui.components.problem_form import render_problem_form
from src.ui.components.stagecoach_form import render_stagecoach_form
from src.ui.components.stagecoach_viewer import (
    render_stagecoach_dp_tables,
    render_stagecoach_graph_and_routes,
    render_stagecoach_route_reconstruction,
)
from src.ui.components.step_viewer import render_solution_summary, render_step_by_step

__all__ = [
    "render_problem_form",
    "render_graph_and_vertices",
    "render_step_by_step",
    "render_solution_summary",
    "render_stagecoach_form",
    "render_stagecoach_graph_and_routes",
    "render_stagecoach_dp_tables",
    "render_stagecoach_route_reconstruction",
]
