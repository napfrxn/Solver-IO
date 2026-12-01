"""Formateadores puros en LaTeX y tablas DataFrame para modelos y resultados 2D."""

from __future__ import annotations

import re

import pandas as pd

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    VariableSign,
)
from src.domain.models import (
    BoundaryLine,
    Constraint,
    LPProblem,
    SolverResult,
    VertexEvaluation,
)
from src.utils.numeric import EPSILON, almost_equal, is_negative, is_zero, to_fraction_str

_SENSE_LATEX: dict[ConstraintSense, str] = {
    ConstraintSense.LEQ: r"\le",
    ConstraintSense.GEQ: r"\ge",
    ConstraintSense.EQ: "=",
}


def format_var_latex(name: str) -> str:
    """Convierte un nombre de variable como 'x1' o 'x_1' a notación LaTeX con subíndice.

    Args:
        name: Nombre identificador de la variable.

    Returns:
        Cadena LaTeX formateada (ej. 'x_{1}').
    """
    match = re.fullmatch(r"([A-Za-z]+)_?(\d+)", name.strip())
    if match:
        prefix, idx = match.groups()
        return f"{prefix}_{{{idx}}}"
    return name.strip()


def format_scalar(
    val: float,
    use_fractions: bool = False,
    decimals: int = 4,
    for_latex: bool = False,
) -> str:
    """Formatea un valor numérico en decimal redondeado o fracción exacta.

    Args:
        val: Número flotante a formatear.
        use_fractions: Si es True, utiliza fracciones exactas mediante Fraction.
        decimals: Cantidad máxima de decimales en modo decimal.
        for_latex: Si es True, convierte las fracciones a sintaxis LaTeX \\frac{a}{b}.

    Returns:
        Cadena formateada sin signos '-0'.
    """
    cleaned = 0.0 if is_zero(val) else float(val)
    if use_fractions:
        frac_str = to_fraction_str(cleaned, eps=EPSILON)
        if for_latex and "/" in frac_str:
            num, den = frac_str.split("/")
            if num.startswith("-"):
                return f"-\\frac{{{num[1:]}}}{{{den}}}"
            return f"\\frac{{{num}}}{{{den}}}"
        return frac_str

    if almost_equal(cleaned, round(cleaned)):
        return str(int(round(cleaned)))
    return f"{cleaned:.{decimals}f}".rstrip("0").rstrip(".")


def format_linear_expression_latex(
    a1: float,
    a2: float,
    var1: str = "x1",
    var2: str = "x2",
    use_fractions: bool = False,
    decimals: int = 4,
) -> str:
    """Formatea la expresión lineal a1*x1 + a2*x2 en LaTeX limpio.

    Args:
        a1: Coeficiente de la primera variable.
        a2: Coeficiente de la segunda variable.
        var1: Nombre de la primera variable.
        var2: Nombre de la segunda variable.
        use_fractions: Indica si se usan fracciones exactas.
        decimals: Decimales para modo flotante.

    Returns:
        Expresión LaTeX de la combinación lineal (o '0' si ambos coeficientes son nulos).
    """
    terms: list[tuple[float, str]] = [
        (a1, format_var_latex(var1)),
        (a2, format_var_latex(var2)),
    ]

    parts: list[str] = []
    for coeff, var_tex in terms:
        if is_zero(coeff):
            continue

        abs_val = abs(coeff)
        if almost_equal(abs_val, 1.0):
            coeff_tex = ""
        else:
            coeff_tex = format_scalar(
                abs_val, use_fractions=use_fractions, decimals=decimals, for_latex=True
            )

        term_str = f"{coeff_tex}{var_tex}"
        if not parts:
            parts.append(f"-{term_str}" if is_negative(coeff) else term_str)
        else:
            sign = "-" if is_negative(coeff) else "+"
            parts.append(f" {sign} {term_str}")

    if not parts:
        return "0"
    return "".join(parts)


def format_constraint_latex(
    constraint: Constraint,
    var_names: list[str] | None = None,
    use_fractions: bool = False,
    decimals: int = 4,
) -> str:
    """Convierte una restricción lineal 2D a una ecuación o desigualdad en LaTeX.

    Args:
        constraint: Restricción del dominio en 2 variables.
        var_names: Nombres opcionales de las dos variables. Por defecto ['x1', 'x2'].
        use_fractions: Si es True, muestra coeficientes fraccionarios.
        decimals: Decimales cuando use_fractions es False.

    Returns:
        Cadena LaTeX completa de la restricción.
    """
    v1, v2 = var_names if var_names and len(var_names) == 2 else ["x1", "x2"]
    lhs = format_linear_expression_latex(
        constraint.a1,
        constraint.a2,
        var1=v1,
        var2=v2,
        use_fractions=use_fractions,
        decimals=decimals,
    )
    rhs = format_scalar(
        constraint.rhs, use_fractions=use_fractions, decimals=decimals, for_latex=True
    )
    sense_tex = _SENSE_LATEX[constraint.sense]
    return f"{lhs} {sense_tex} {rhs}"


def format_boundary_line_latex(
    line: BoundaryLine,
    var_names: list[str] | None = None,
    use_fractions: bool = False,
    decimals: int = 4,
) -> str:
    """Formatea la ecuación de una recta frontera a1*x1 + a2*x2 = b en LaTeX.

    Args:
        line: Recta frontera del método gráfico.
        var_names: Nombres opcionales de las dos variables.
        use_fractions: Si es True, muestra coeficientes fraccionarios.
        decimals: Decimales en modo flotante.

    Returns:
        Cadena LaTeX con etiqueta y ecuación de igualdad de la recta.
    """
    v1, v2 = var_names if var_names and len(var_names) == 2 else ["x1", "x2"]
    lhs = format_linear_expression_latex(
        line.a1,
        line.a2,
        var1=v1,
        var2=v2,
        use_fractions=use_fractions,
        decimals=decimals,
    )
    rhs = format_scalar(
        line.rhs, use_fractions=use_fractions, decimals=decimals, for_latex=True
    )
    return f"\\text{{{line.label}}}:\\; {lhs} = {rhs}"


def format_variable_signs_latex(problem: LPProblem) -> str:
    """Genera la línea LaTeX de condiciones de signo para x1 y x2.

    Args:
        problem: Problema de Programación Lineal en 2D.

    Returns:
        Cadena LaTeX combinando las restricciones de signo de ambas variables.
    """
    sign_parts: list[str] = []
    for var in problem.variables:
        v_tex = format_var_latex(var.name)
        if var.sign == VariableSign.NON_NEGATIVE:
            sign_parts.append(f"{v_tex} \\ge 0")
        elif var.sign == VariableSign.NON_POSITIVE:
            sign_parts.append(f"{v_tex} \\le 0")
        else:
            sign_parts.append(f"{v_tex} \\in \\mathbb{{R}}")
    return r",\; ".join(sign_parts)


def format_lp_problem_latex(
    problem: LPProblem,
    use_fractions: bool = False,
    decimals: int = 4,
) -> str:
    """Convierte un modelo LPProblem 2D completo en un bloque aligned de LaTeX.

    Args:
        problem: Modelo validado de Programación Lineal en 2 variables.
        use_fractions: Si es True, formatea coeficientes como fracciones exactas.
        decimals: Cantidad de decimales cuando use_fractions es False.

    Returns:
        Bloque LaTeX completo listo para renderizarse con st.latex().
    """
    v1, v2 = problem.get_variable_names()
    opt_word = (
        "Maximizar" if problem.objective_type == OptimizationType.MAXIMIZE else "Minimizar"
    )
    obj_expr = format_linear_expression_latex(
        problem.c1,
        problem.c2,
        var1=v1,
        var2=v2,
        use_fractions=use_fractions,
        decimals=decimals,
    )

    lines = [
        f"\\text{{{opt_word} }} Z &= {obj_expr} \\\\",
    ]

    for idx, constr in enumerate(problem.constraints):
        c_tex = format_constraint_latex(
            constr,
            var_names=[v1, v2],
            use_fractions=use_fractions,
            decimals=decimals,
        )
        prefix = r"\text{sujeto a:} \quad &" if idx == 0 else "&"
        lines.append(f"{prefix} {c_tex} \\\\")

    signs_tex = format_variable_signs_latex(problem)
    lines.append(f"& {signs_tex}")

    body = "\n".join(lines)
    return f"\\begin{{aligned}}\n{body}\n\\end{{aligned}}"


def format_vertex_evaluation_latex(
    vertex: VertexEvaluation,
    problem: LPProblem,
    use_fractions: bool = False,
    decimals: int = 4,
) -> str:
    """Formatea en LaTeX la sustitución y evaluación de Z en un punto candidato o vértice.

    Args:
        vertex: Punto candidato evaluado.
        problem: Modelo original con coeficientes objetivo.
        use_fractions: Si es True, muestra valores en fracciones exactas.
        decimals: Decimales en modo flotante.

    Returns:
        Cadena LaTeX con coordenadas y cálculo de Z.
    """
    x1_s = format_scalar(
        vertex.x1, use_fractions=use_fractions, decimals=decimals, for_latex=True
    )
    x2_s = format_scalar(
        vertex.x2, use_fractions=use_fractions, decimals=decimals, for_latex=True
    )
    c1_s = format_scalar(
        problem.c1, use_fractions=use_fractions, decimals=decimals, for_latex=True
    )
    c2_s = format_scalar(
        problem.c2, use_fractions=use_fractions, decimals=decimals, for_latex=True
    )
    z_s = format_scalar(
        vertex.objective_value,
        use_fractions=use_fractions,
        decimals=decimals,
        for_latex=True,
    )
    status_note = (
        r"\text{ (Óptimo)}"
        if vertex.is_optimal
        else (r"\text{ (Factible)}" if vertex.is_feasible else r"\text{ (Infactible)}")
    )
    return (
        f"{vertex.label}\\left({x1_s},\\, {x2_s}\\right): \\quad "
        f"Z = ({c1_s})({x1_s}) + ({c2_s})({x2_s}) = {z_s}{status_note}"
    )


def format_vertices_dataframe(
    result: SolverResult,
    problem: LPProblem,
    use_fractions: bool = False,
    decimals: int = 4,
) -> pd.DataFrame:
    """Genera un DataFrame comparativo con todos los candidatos evaluados por el solver.

    Args:
        result: Resultado completo de GraphicalSolver.
        problem: Modelo LPProblem original.
        use_fractions: Si es True, expresa coordenadas y Z en fracciones exactas.
        decimals: Decimales en modo flotante.

    Returns:
        DataFrame con columnas estándar para la tabla comparativa de vértices.
    """
    v1, v2 = problem.get_variable_names()
    rows: list[dict[str, str]] = []

    for pt in result.all_candidates:
        x1_s = format_scalar(pt.x1, use_fractions=use_fractions, decimals=decimals)
        x2_s = format_scalar(pt.x2, use_fractions=use_fractions, decimals=decimals)
        z_s = format_scalar(
            pt.objective_value, use_fractions=use_fractions, decimals=decimals
        )

        if pt.is_optimal:
            estado = "Óptimo"
        elif pt.is_feasible:
            estado = "Factible"
        else:
            viol = ", ".join(pt.violated_constraints)
            estado = f"Infactible ({viol})" if viol else "Infactible"

        rows.append(
            {
                "Vértice": pt.label,
                "Rectas": f"{pt.intersecting_lines[0]} ∩ {pt.intersecting_lines[1]}",
                f"Coordenada ({v1}, {v2})": f"({x1_s}, {x2_s})",
                "¿Es Factible?": "Sí" if pt.is_feasible else "No",
                "Evaluación Z": z_s,
                "Estado": estado,
            }
        )

    return pd.DataFrame(rows)
