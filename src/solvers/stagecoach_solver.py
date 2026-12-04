"""Motor de Programación Dinámica clásica hacia atrás para el Problema de la Diligencia."""

from __future__ import annotations

from src.domain.enums import OptimizationType, SolutionStatus
from src.domain.stagecoach import (
    CandidateTransitionEval,
    StagecoachProblem,
    StagecoachResult,
    StageDPTable,
    StateDPDecision,
)
from src.solvers.base_solver import BaseSolver
from src.utils.numeric import EPSILON, almost_equal, is_zero


class StagecoachSolver(BaseSolver[StagecoachProblem, StagecoachResult]):
    """Solver desde cero del Problema de la Diligencia mediante PD clásica hacia atrás.

    Aplica la ecuación recursiva de Bellman desde la última etapa de decisión t = N
    hasta la primera t = 1, registrando candidato por candidato, detectando empates
    y reconstruyendo todas las rutas óptimas globales desde origen hasta destino.
    """

    def solve(self, problem: StagecoachProblem) -> StagecoachResult:
        """Resuelve el Problema de la Diligencia mediante Programación Dinámica hacia atrás.

        Complejidad temporal: O(N * |S| * |X|) donde N es el número de etapas de decisión,
        |S| el máximo de estados por etapa y |X| el máximo de transiciones salientes por estado;
        en términos de aristas |E| y nodos |V|, es O(|V| + |E|) para el cálculo de Bellman
        más el costo de enumerar rutas óptimas alternativas.
        Complejidad espacial: O(|V| + |E|) para almacenar tablas por etapa y valores óptimos.

        Args:
            problem: Instancia validada de StagecoachProblem.

        Returns:
            StagecoachResult con estado, valor óptimo, rutas óptimas y tablas DP en
            orden inverso (t = N, ..., 1).
        """
        n_stages = problem.num_decision_stages
        is_min = problem.objective_type == OptimizationType.MINIMIZE
        opt_op = r"\min" if is_min else r"\max"

        outgoing_by_state = self._build_adjacency(problem)

        # Condición terminal en el destino: f_{N+1}(target) = 0
        f_next: dict[str, float | None] = {problem.target_state: 0.0}
        state_values: dict[str, float | None] = {problem.target_state: 0.0}
        optimal_decisions_map: dict[str, list[str]] = {}

        stage_tables: list[StageDPTable] = []
        unreachable_states: list[str] = []
        tie_states: list[tuple[int, str, list[str]]] = []

        # Iteración hacia atrás: desde t = N hasta t = 1
        for stage_num in range(n_stages, 0, -1):
            input_states = list(problem.stages[stage_num - 1])
            decision_states = list(problem.stages[stage_num])
            is_last_stage = stage_num == n_stages

            if is_last_stage:
                bellman_eq = (
                    f"f_{{{stage_num}}}(s_{{{stage_num}}}) = {opt_op}_{{x_{{{stage_num}}}}} "
                    f"\\left\\{{ c(s_{{{stage_num}}}, x_{{{stage_num}}}) \\right\\}}"
                )
                stage_label = (
                    f"Etapa {stage_num} (Transición final hacia {problem.target_state})"
                )
            else:
                bellman_eq = (
                    f"f_{{{stage_num}}}(s_{{{stage_num}}}) = {opt_op}_{{x_{{{stage_num}}}}} "
                    f"\\left\\{{ c(s_{{{stage_num}}}, x_{{{stage_num}}}) + "
                    f"f_{{{stage_num + 1}}}^*(x_{{{stage_num}}}) \\right\\}}"
                )
                stage_label = (
                    f"Etapa {stage_num} (Estados {', '.join(input_states)} "
                    f"→ {', '.join(decision_states)})"
                )

            rows: list[StateDPDecision] = []
            f_curr: dict[str, float | None] = {}

            for state in input_states:
                outgoing = outgoing_by_state.get(state, {})
                raw_evals: list[CandidateTransitionEval] = []
                reachable_totals: list[float] = []

                for dec_state in decision_states:
                    if dec_state not in outgoing:
                        continue

                    edge_cost = outgoing[dec_state]
                    future_val = f_next.get(dec_state)
                    if future_val is None:
                        raw_evals.append(
                            CandidateTransitionEval(
                                decision_state=dec_state,
                                edge_cost=edge_cost,
                                future_value=None,
                                total_value=None,
                                is_reachable=False,
                                is_optimal=False,
                                formula_latex=f"{self._fmt(edge_cost)} + \\infty = \\infty",
                            )
                        )
                    else:
                        total_val = self._clean_zero(edge_cost + future_val)
                        reachable_totals.append(total_val)
                        if is_last_stage:
                            formula_tex = self._fmt(edge_cost)
                        else:
                            formula_tex = (
                                f"{self._fmt(edge_cost)} + {self._fmt(future_val)} = "
                                f"{self._fmt(total_val)}"
                            )
                        raw_evals.append(
                            CandidateTransitionEval(
                                decision_state=dec_state,
                                edge_cost=edge_cost,
                                future_value=future_val,
                                total_value=total_val,
                                is_reachable=True,
                                is_optimal=False,
                                formula_latex=formula_tex,
                            )
                        )

                if not reachable_totals:
                    unreachable_states.append(state)
                    f_curr[state] = None
                    state_values[state] = None
                    optimal_decisions_map[state] = []
                    bellman_state_tex = (
                        f"f_{{{stage_num}}}({state}) = "
                        r"\text{Sin transición factible hacia el destino}"
                    )
                    rows.append(
                        StateDPDecision(
                            state=state,
                            candidates=raw_evals,
                            optimal_value=None,
                            optimal_decisions=[],
                            is_reachable_to_target=False,
                            has_tie=False,
                            bellman_latex=bellman_state_tex,
                        )
                    )
                    continue

                best_val = min(reachable_totals) if is_min else max(reachable_totals)
                best_val = self._clean_zero(best_val)
                tol = EPSILON * max(
                    1.0,
                    abs(best_val),
                    *(abs(v) for v in reachable_totals),
                )

                final_evals: list[CandidateTransitionEval] = []
                opt_decisions: list[str] = []
                for cand in raw_evals:
                    is_opt = (
                        cand.is_reachable
                        and cand.total_value is not None
                        and almost_equal(cand.total_value, best_val, eps=tol)
                    )
                    if is_opt:
                        opt_decisions.append(cand.decision_state)
                    final_evals.append(cand.model_copy(update={"is_optimal": is_opt}))

                has_tie = len(opt_decisions) > 1
                if has_tie:
                    tie_states.append((stage_num, state, opt_decisions))

                f_curr[state] = best_val
                state_values[state] = best_val
                optimal_decisions_map[state] = opt_decisions

                terms_tex = r",\; ".join(cand.formula_latex for cand in final_evals)
                decs_tex = ", ".join(opt_decisions)
                bellman_state_tex = (
                    f"f_{{{stage_num}}}({state}) = {opt_op}\\left({terms_tex}\\right) = "
                    f"{self._fmt(best_val)} \\quad (x_{{{stage_num}}}^* = {decs_tex})"
                )

                rows.append(
                    StateDPDecision(
                        state=state,
                        candidates=final_evals,
                        optimal_value=best_val,
                        optimal_decisions=opt_decisions,
                        is_reachable_to_target=True,
                        has_tie=has_tie,
                        bellman_latex=bellman_state_tex,
                    )
                )

            explanation = self._build_stage_explanation(
                stage_num=stage_num,
                is_last_stage=is_last_stage,
                is_min=is_min,
                target_state=problem.target_state,
                rows=rows,
            )

            stage_tables.append(
                StageDPTable(
                    stage_number=stage_num,
                    stage_label=stage_label,
                    input_states=input_states,
                    decision_states=decision_states,
                    rows=rows,
                    bellman_equation_latex=bellman_eq,
                    explanation=explanation,
                )
            )
            f_next = f_curr

        # Reconstrucción hacia adelante de todas las rutas óptimas origen -> destino
        start_val = state_values.get(problem.start_state)
        if start_val is None:
            warnings = [
                f"No existe ninguna secuencia de transiciones desde '{problem.start_state}' "
                f"hasta '{problem.target_state}'."
            ]
            msg = (
                f"Red infactible: no hay camino disponible entre el origen "
                f"'{problem.start_state}' y el destino '{problem.target_state}'."
            )
            return StagecoachResult(
                status=SolutionStatus.INFEASIBLE,
                objective_type=problem.objective_type,
                optimal_value=None,
                optimal_paths=[],
                stage_tables=stage_tables,
                state_values=state_values,
                has_alternative_routes=False,
                warnings=warnings,
                message=msg,
            )

        optimal_paths = self._reconstruct_optimal_paths(
            start_state=problem.start_state,
            target_state=problem.target_state,
            optimal_decisions_map=optimal_decisions_map,
        )

        warnings: list[str] = []
        if unreachable_states:
            warnings.append(
                "Estados sin camino hacia el destino final: "
                + ", ".join(unreachable_states)
                + "."
            )
        for t_num, st_name, decs in tie_states:
            warnings.append(
                f"Empate en Etapa {t_num} para el estado '{st_name}': "
                f"decisiones equivalentes {', '.join(decs)}."
            )

        has_alt = len(optimal_paths) > 1
        status = SolutionStatus.MULTIPLE_OPTIMA if has_alt else SolutionStatus.OPTIMAL
        opt_word = "mínimo" if is_min else "máximo"
        val_txt = self._fmt(start_val)

        if has_alt:
            routes_txt = " | ".join(" → ".join(path) for path in optimal_paths)
            msg = (
                f"Se encontraron {len(optimal_paths)} rutas óptimas alternativas con valor "
                f"{opt_word} f₁*({problem.start_state}) = {val_txt}: {routes_txt}."
            )
        else:
            route_txt = " → ".join(optimal_paths[0])
            msg = (
                f"Ruta óptima única encontrada con valor {opt_word} "
                f"f₁*({problem.start_state}) = {val_txt}: {route_txt}."
            )

        return StagecoachResult(
            status=status,
            objective_type=problem.objective_type,
            optimal_value=start_val,
            optimal_paths=optimal_paths,
            stage_tables=stage_tables,
            state_values=state_values,
            has_alternative_routes=has_alt,
            warnings=warnings,
            message=msg,
        )

    @staticmethod
    def _clean_zero(val: float) -> float:
        """Normaliza -0.0 o valores dentro de EPSILON a 0.0."""
        return 0.0 if is_zero(val) else float(val)

    @staticmethod
    def _fmt(val: float) -> str:
        """Formatea un valor numérico de manera compacta para LaTeX y mensajes."""
        cleaned = 0.0 if is_zero(val) else val
        if almost_equal(cleaned, round(cleaned)):
            return str(int(round(cleaned)))
        return f"{cleaned:.4f}".rstrip("0").rstrip(".")

    @staticmethod
    def _build_adjacency(problem: StagecoachProblem) -> dict[str, dict[str, float]]:
        """Construye un mapa {from_state: {to_state: cost}} a partir de las transiciones."""
        adj: dict[str, dict[str, float]] = {}
        for edge in problem.transitions:
            adj.setdefault(edge.from_state, {})[edge.to_state] = edge.cost
        return adj

    @classmethod
    def _build_stage_explanation(
        cls,
        stage_num: int,
        is_last_stage: bool,
        is_min: bool,
        target_state: str,
        rows: list[StateDPDecision],
    ) -> str:
        """Redacta una explicación pedagógica en español para la etapa evaluada."""
        action = "el menor costo total" if is_min else "el mayor beneficio acumulado"
        if is_last_stage:
            base_text = (
                f"En la última etapa de decisión (Etapa {stage_num}), cada estado transita "
                f"directamente al destino final '{target_state}' con f_{stage_num + 1}*"
                f"({target_state}) = 0, por lo que f_{stage_num}(s_{stage_num}) = "
                f"c(s_{stage_num}, {target_state})."
            )
        else:
            base_text = (
                f"En la Etapa {stage_num} (calculando hacia atrás), se suma cada costo "
                f"inmediato c(s_{stage_num}, x_{stage_num}) con el valor óptimo acumulado "
                f"f_{stage_num + 1}*(x_{stage_num}) y se selecciona {action}."
            )

        summaries: list[str] = []
        for row in rows:
            if not row.is_reachable_to_target or row.optimal_value is None:
                summaries.append(f"{row.state}: sin ruta al destino")
            else:
                decs = "/".join(row.optimal_decisions)
                tie_note = " (empate)" if row.has_tie else ""
                summaries.append(
                    f"{row.state} → {decs} con f* = {cls._fmt(row.optimal_value)}{tie_note}"
                )
        return f"{base_text} Resultados: {'; '.join(summaries)}."

    @staticmethod
    def _reconstruct_optimal_paths(
        start_state: str,
        target_state: str,
        optimal_decisions_map: dict[str, list[str]],
    ) -> list[list[str]]:
        """Reconstruye todas las rutas óptimas origen -> destino mediante DFS."""
        paths: list[list[str]] = []

        def dfs(current: str, current_path: list[str]) -> None:
            if current == target_state:
                paths.append(list(current_path))
                return
            for next_state in optimal_decisions_map.get(current, []):
                if next_state in current_path:
                    continue
                current_path.append(next_state)
                dfs(next_state, current_path)
                current_path.pop()

        dfs(start_state, [start_state])
        return paths
