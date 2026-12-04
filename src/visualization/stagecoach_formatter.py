"""Formateadores puros en LaTeX y DataFrame para el Problema de la Diligencia (PD)."""

from __future__ import annotations

import pandas as pd

from src.domain.enums import OptimizationType
from src.domain.stagecoach import (
    StagecoachProblem,
    StagecoachResult,
    StageDPTable,
)
from src.visualization.latex_formatter import format_scalar


def format_stagecoach_problem_latex(
    problem: StagecoachProblem,
    use_fractions: bool = False,
    decimals: int = 4,
) -> str:
    """Genera el bloque LaTeX de formulación recursiva de Bellman para el modelo actual.

    Args:
        problem: Instancia validada de StagecoachProblem.
        use_fractions: Si es True, formatea valores numéricos como fracciones exactas.
        decimals: Decimales en modo flotante.

    Returns:
        Cadena LaTeX con la ecuación de Bellman, condición terminal y resumen de etapas.
    """
    n_stages = problem.num_decision_stages
    is_min = problem.objective_type == OptimizationType.MINIMIZE
    opt_word = "Minimizar" if is_min else "Maximizar"
    opt_op = r"\min" if is_min else r"\max"

    _ = (use_fractions, decimals)
    lines = [
        rf"\text{{{opt_word} }} f_1({problem.start_state})",
        (
            rf"f_t(s_t) = {opt_op}_{{x_t}} \left\{{ c(s_t, x_t) + f_{{t+1}}^*(x_t) \right\}}, "
            rf"\quad t = {n_stages}, \dots, 1"
        ),
        rf"f_{{{n_stages + 1}}}^*({problem.target_state}) = 0 \quad (\text{{Destino final}})",
        (
            rf"\text{{Etapas: }} {n_stages} \;\mid\; "
            rf"\text{{Estados totales: }} {sum(len(lvl) for lvl in problem.stages)} \;\mid\; "
            rf"\text{{Transiciones: }} {len(problem.transitions)}"
        ),
    ]
    body = " \\\\\n".join(lines)
    return f"\\begin{{aligned}}\n{body}\n\\end{{aligned}}"


def format_stage_dp_dataframe(
    stage_table: StageDPTable,
    use_fractions: bool = False,
    decimals: int = 4,
) -> pd.DataFrame:
    """Construye el DataFrame tabular clásico de Programación Dinámica para una etapa t.

    Args:
        stage_table: Tabla inmutable StageDPTable devuelta por StagecoachSolver.
        use_fractions: Si es True, formatea números como fracciones exactas.
        decimals: Cantidad de decimales en modo flotante.

    Returns:
        DataFrame con estado s_t, columnas de candidatos x_t, f_t*(s_t) y x_t*(s_t).
    """
    t_num = stage_table.stage_number
    rows_data: list[dict[str, str]] = []

    for row in stage_table.rows:
        cand_map = {c.decision_state: c for c in row.candidates}
        record: dict[str, str] = {f"Estado (s_{t_num})": row.state}

        for dec_state in stage_table.decision_states:
            if dec_state not in cand_map:
                record[dec_state] = "—"
                continue

            cand = cand_map[dec_state]
            c_txt = format_scalar(
                cand.edge_cost, use_fractions=use_fractions, decimals=decimals
            )
            if not cand.is_reachable or cand.future_value is None or cand.total_value is None:
                record[dec_state] = f"{c_txt} + ∞ = ∞"
            elif cand.future_value == 0.0 and all(
                other.future_value in (0.0, None) for other in row.candidates
            ):
                # Última etapa: f_{N+1}(destino) = 0, entonces f_N = c(s_N, x_N)
                record[dec_state] = c_txt
            else:
                f_txt = format_scalar(
                    cand.future_value, use_fractions=use_fractions, decimals=decimals
                )
                tot_txt = format_scalar(
                    cand.total_value, use_fractions=use_fractions, decimals=decimals
                )
                record[dec_state] = f"{c_txt} + {f_txt} = {tot_txt}"

        if row.optimal_value is None:
            record[f"f_{t_num}*(s_{t_num})"] = "∞ (Sin ruta)"
            record[f"x_{t_num}*(s_{t_num})"] = "—"
        else:
            record[f"f_{t_num}*(s_{t_num})"] = format_scalar(
                row.optimal_value, use_fractions=use_fractions, decimals=decimals
            )
            record[f"x_{t_num}*(s_{t_num})"] = ", ".join(row.optimal_decisions)

        rows_data.append(record)

    return pd.DataFrame(rows_data)


def format_stagecoach_routes_latex(
    problem: StagecoachProblem,
    result: StagecoachResult,
    use_fractions: bool = False,
    decimals: int = 4,
) -> list[str]:
    """Formatea cada ruta óptima reconstruida con desglose de costos en LaTeX.

    Args:
        problem: Problema original con los costos de cada transición.
        result: Resultado completo de StagecoachSolver.
        use_fractions: Si es True, muestra costos y totales como fracciones exactas.
        decimals: Decimales en modo flotante.

    Returns:
        Lista de cadenas LaTeX, una por cada ruta óptima reconstruida.
    """
    edge_costs = {(e.from_state, e.to_state): e.cost for e in problem.transitions}
    formatted: list[str] = []

    for idx, path in enumerate(result.optimal_paths, start=1):
        segments: list[str] = []
        costs_sum_terms: list[str] = []
        total_val = 0.0

        for pos, node in enumerate(path):
            if pos == 0:
                segments.append(rf"\text{{{node}}}")
            else:
                prev = path[pos - 1]
                cost = edge_costs[(prev, node)]
                total_val += cost
                c_tex = format_scalar(
                    cost, use_fractions=use_fractions, decimals=decimals, for_latex=True
                )
                costs_sum_terms.append(c_tex)
                segments.append(rf"\xrightarrow{{{c_tex}}} \text{{{node}}}")

        total_tex = format_scalar(
            total_val, use_fractions=use_fractions, decimals=decimals, for_latex=True
        )
        route_tex = " ".join(segments)
        sum_tex = " + ".join(costs_sum_terms)
        formatted.append(
            rf"\text{{Ruta {idx}: }} {route_tex} \quad \left({sum_tex} = {total_tex}\right)"
        )

    return formatted
