"""Capa de visualización interactiva en Plotly y formateo matemático en LaTeX."""

from src.visualization.latex_formatter import (
    format_boundary_line_latex,
    format_constraint_latex,
    format_linear_expression_latex,
    format_lp_problem_latex,
    format_scalar,
    format_var_latex,
    format_variable_signs_latex,
    format_vertex_evaluation_latex,
    format_vertices_dataframe,
)
from src.visualization.plotter_2d import compute_bounding_box, plot_graphical_2d
from src.visualization.stagecoach_formatter import (
    format_stage_dp_dataframe,
    format_stagecoach_problem_latex,
    format_stagecoach_routes_latex,
)
from src.visualization.stagecoach_plotter import plot_stagecoach_network

__all__ = [
    "compute_bounding_box",
    "plot_graphical_2d",
    "plot_stagecoach_network",
    "format_var_latex",
    "format_scalar",
    "format_linear_expression_latex",
    "format_constraint_latex",
    "format_boundary_line_latex",
    "format_variable_signs_latex",
    "format_lp_problem_latex",
    "format_vertex_evaluation_latex",
    "format_vertices_dataframe",
    "format_stagecoach_problem_latex",
    "format_stage_dp_dataframe",
    "format_stagecoach_routes_latex",
]
