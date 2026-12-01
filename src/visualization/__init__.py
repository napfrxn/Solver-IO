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

__all__ = [
    "compute_bounding_box",
    "plot_graphical_2d",
    "format_var_latex",
    "format_scalar",
    "format_linear_expression_latex",
    "format_constraint_latex",
    "format_boundary_line_latex",
    "format_variable_signs_latex",
    "format_lp_problem_latex",
    "format_vertex_evaluation_latex",
    "format_vertices_dataframe",
]
