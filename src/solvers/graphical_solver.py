"""Motor del Método Gráfico para Programación Lineal en 2 variables (R^2)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from src.domain.enums import (
    ConstraintSense,
    OptimizationType,
    SolutionStatus,
    VariableSign,
)
from src.domain.models import (
    BoundaryLine,
    GraphicalStep,
    LPProblem,
    SolverResult,
    VertexEvaluation,
)
from src.solvers.base_solver import BaseSolver
from src.utils.numeric import (
    EPSILON,
    almost_equal,
    is_negative,
    is_non_negative,
    is_non_positive,
    is_positive,
    is_zero,
)


@dataclass(frozen=True, slots=True)
class _NormalizedCondition:
    """Representación interna de una restricción explícita o de signo para evaluación."""

    label: str
    a1: float
    a2: float
    sense: ConstraintSense
    rhs: float
    is_sign_boundary: bool = False

    def tolerance(self) -> float:
        """Calcula una tolerancia escalada respecto a la magnitud de los coeficientes."""
        scale = max(1.0, math.hypot(self.a1, self.a2), abs(self.rhs))
        return EPSILON * scale

    def is_satisfied(self, x1: float, x2: float) -> bool:
        """Verifica si el punto (x1, x2) satisface esta condición dentro de la tolerancia."""
        lhs = self.a1 * x1 + self.a2 * x2
        diff = lhs - self.rhs
        tol = self.tolerance()

        if self.sense == ConstraintSense.LEQ:
            return is_non_positive(diff, eps=tol)
        if self.sense == ConstraintSense.GEQ:
            return is_non_negative(diff, eps=tol)
        return is_zero(diff, eps=tol)

    def is_active(self, x1: float, x2: float) -> bool:
        """Indica si el punto (x1, x2) pertenece a la recta frontera de esta condición."""
        lhs = self.a1 * x1 + self.a2 * x2
        return is_zero(lhs - self.rhs, eps=self.tolerance())

    def is_recession_satisfied(self, d1: float, d2: float) -> bool:
        """Verifica si la dirección (d1, d2) satisface la versión homogénea de la condición."""
        val = self.a1 * d1 + self.a2 * d2
        tol = EPSILON * max(1.0, math.hypot(self.a1, self.a2))

        if self.sense == ConstraintSense.LEQ:
            return is_non_positive(val, eps=tol)
        if self.sense == ConstraintSense.GEQ:
            return is_non_negative(val, eps=tol)
        return is_zero(val, eps=tol)


class GraphicalSolver(BaseSolver[LPProblem, SolverResult]):
    """Solver educativo desde cero para Programación Lineal en R^2 por Método Gráfico.

    Resuelve problemas con exactamente dos variables de decisión (x1, x2), soportando
    restricciones <=, >=, =, lados derechos negativos y signos de variable (>= 0, <= 0, libre).
    """

    def solve(self, problem: LPProblem) -> SolverResult:
        """Resuelve un problema lineal 2D mediante análisis geométrico y algebraico.

        Complejidad temporal: O(L^3) en el número de rectas frontera L (L = m + signos <= 2),
        debido al cálculo de O(L^2) intersecciones por pares y su verificación contra L condiciones.
        Complejidad espacial: O(L^2) para almacenar los candidatos de intersección.

        Args:
            problem: Instancia validada de LPProblem en exactamente 2 variables.

        Returns:
            SolverResult con estado final, óptimo, vértices, rectas, direcciones de recesión
            y lista inmutable de GraphicalStep pedagógicos.
        """
        conditions, boundary_lines = self._build_conditions_and_lines(problem)
        steps: list[GraphicalStep] = []
        warnings: list[str] = []

        # Paso 1: Identificación de rectas frontera y cortes con los ejes
        steps.append(self._build_step_boundary_lines(problem, boundary_lines))

        # Verificar restricciones triviales (0*x1 + 0*x2 op rhs)
        trivial_violations = [
            cond.label for cond in conditions if is_zero(cond.a1) and is_zero(cond.a2)
            and not cond.is_satisfied(0.0, 0.0)
        ]

        # Paso 2: Cálculo de intersecciones 2x2 y deduplicación
        raw_intersections = self._compute_pairwise_intersections(boundary_lines)
        unique_points = self._deduplicate_points(raw_intersections)

        steps.append(self._build_step_intersections(problem, unique_points))

        # Paso 3: Evaluación de factibilidad de cada intersección
        feasible_raw: list[tuple[float, float, tuple[str, str]]] = []
        infeasible_raw: list[tuple[float, float, tuple[str, str], list[str]]] = []

        for x1_val, x2_val, pair in unique_points:
            violated = [
                cond.label for cond in conditions if not cond.is_satisfied(x1_val, x2_val)
            ]
            if not violated:
                feasible_raw.append((x1_val, x2_val, pair))
            else:
                infeasible_raw.append((x1_val, x2_val, pair, violated))

        # Caso especial sin vértices: semiplano, franja paralela o recta única sin cruces
        witness_point: tuple[float, float] | None = None
        if not trivial_violations and not feasible_raw:
            witness_point = self._find_vertexless_feasible_point(conditions, boundary_lines)
            if witness_point is not None:
                warnings.append(
                    "La región factible no posee vértices (corresponde a una recta, "
                    "franja entre rectas paralelas o semiplano abierto)."
                )

        # Región factible vacía -> INFEASIBLE
        if trivial_violations or (not feasible_raw and witness_point is None):
            all_candidates = self._build_candidate_evaluations(
                problem=problem,
                feasible_ordered=[],
                infeasible_items=infeasible_raw,
                optimal_coords=[],
            )
            steps.append(self._build_step_feasibility(all_candidates, is_feasible=False))
            steps.append(self._build_step_objective_evaluation(problem, [], None))
            infeasible_msg = (
                "El problema es infactible: ninguna combinación (x1, x2) satisface "
                "simultáneamente todas las restricciones y signos de variable."
            )
            steps.append(
                GraphicalStep(
                    step_number=5,
                    title="Conclusión final",
                    description=infeasible_msg,
                    latex=r"\mathcal{F} = \emptyset \implies \text{Problema Infactible}",
                )
            )
            return SolverResult(
                status=SolutionStatus.INFEASIBLE,
                objective_value=None,
                optimal_point={},
                optimal_vertices=[],
                feasible_vertices=[],
                all_candidates=all_candidates,
                boundary_lines=boundary_lines,
                is_region_bounded=True,
                recession_directions=[],
                is_degenerate=False,
                steps=steps,
                warnings=warnings,
                message=infeasible_msg,
            )

        # Ordenar vértices factibles angularmente (si >= 3) o por coordenadas
        feasible_coords = [(x1, x2) for x1, x2, _ in feasible_raw]
        ordered_coords = self._order_feasible_vertices(feasible_coords)
        coord_to_pair = {
            self._point_key(x1, x2): pair for x1, x2, pair in feasible_raw
        }
        feasible_ordered_with_pair = [
            (x1, x2, coord_to_pair[self._point_key(x1, x2)]) for x1, x2 in ordered_coords
        ]

        # Detección de degeneración (>= 3 rectas frontera distintas concurriendo en un vértice)
        is_degenerate = self._detect_degeneracy(ordered_coords, boundary_lines)
        if is_degenerate:
            warnings.append(
                "Se detectó degeneración geométrica: tres o más rectas frontera "
                "concurren en al menos un vértice factible."
            )

        # Paso 4: Análisis de acotación mediante direcciones de recesión
        recession_dirs = self._compute_recession_directions(problem, conditions, boundary_lines)
        is_region_bounded = len(recession_dirs) == 0

        # Verificar si alguna dirección de recesión mejora indefinidamente Z
        is_unbounded = self._is_objective_unbounded(problem, recession_dirs)

        if is_unbounded:
            all_candidates = self._build_candidate_evaluations(
                problem=problem,
                feasible_ordered=feasible_ordered_with_pair,
                infeasible_items=infeasible_raw,
                optimal_coords=[],
            )
            steps.append(self._build_step_feasibility(all_candidates, is_feasible=True))
            steps.append(
                self._build_step_objective_evaluation(
                    problem,
                    [c for c in all_candidates if c.is_feasible],
                    None,
                    recession_dirs=recession_dirs,
                    is_unbounded=True,
                )
            )
            unbounded_msg = (
                "El problema es no acotado (UNBOUNDED): existe una dirección de recesión "
                "factible en la cual la función objetivo mejora indefinidamente."
            )
            improving_dir = self._first_improving_direction(problem, recession_dirs)
            dir_latex = (
                f"\\mathbf{{d}} = ({self._fmt_num(improving_dir[0])}, "
                f"{self._fmt_num(improving_dir[1])})"
                if improving_dir is not None
                else r"\mathbf{d}"
            )
            steps.append(
                GraphicalStep(
                    step_number=5,
                    title="Conclusión final",
                    description=unbounded_msg,
                    latex=(
                        f"{dir_latex} \\in C_{{\\text{{rec}}}} \\implies "
                        r"Z \to \pm\infty \text{ (No Acotado)}"
                    ),
                )
            )
            return SolverResult(
                status=SolutionStatus.UNBOUNDED,
                objective_value=None,
                optimal_point={},
                optimal_vertices=[],
                feasible_vertices=ordered_coords,
                all_candidates=all_candidates,
                boundary_lines=boundary_lines,
                is_region_bounded=False,
                recession_directions=recession_dirs,
                is_degenerate=is_degenerate,
                steps=steps,
                warnings=warnings,
                message=unbounded_msg,
            )

        # Determinar puntos de evaluación (vértices factibles o punto testigo sin vértices)
        if feasible_ordered_with_pair:
            eval_points = feasible_ordered_with_pair
        else:
            assert witness_point is not None
            eval_points = [
                (witness_point[0], witness_point[1], ("Región abierta", "Sin vértices"))
            ]

        # Evaluar Z en los vértices factibles y determinar óptimo(s)
        z_values = [problem.evaluate_objective(x1, x2) for x1, x2, _ in eval_points]
        best_z = (
            max(z_values)
            if problem.objective_type == OptimizationType.MAXIMIZE
            else min(z_values)
        )
        best_z = self._clean_zero(best_z)
        obj_scale = max(1.0, abs(problem.c1), abs(problem.c2), abs(best_z))
        obj_tol = EPSILON * obj_scale

        optimal_coords = [
            (x1, x2)
            for (x1, x2, _), z_val in zip(eval_points, z_values)
            if almost_equal(z_val, best_z, eps=obj_tol)
        ]
        if len(optimal_coords) >= 2:
            optimal_coords.sort(
                key=lambda pt: pt[0] * (-problem.c2) + pt[1] * problem.c1
            )

        # Verificar múltiples óptimos: >= 2 vértices óptimos o rayo paralelo a Z
        slope_tol = EPSILON * max(1.0, abs(problem.c1), abs(problem.c2))
        has_zero_slope_ray = any(
            is_zero(problem.c1 * d1 + problem.c2 * d2, eps=slope_tol)
            for d1, d2 in recession_dirs
        )
        is_multiple = len(optimal_coords) >= 2 or (
            len(optimal_coords) >= 1 and has_zero_slope_ray
        )

        status = SolutionStatus.MULTIPLE_OPTIMA if is_multiple else SolutionStatus.OPTIMAL

        all_candidates = self._build_candidate_evaluations(
            problem=problem,
            feasible_ordered=feasible_ordered_with_pair,
            infeasible_items=infeasible_raw,
            optimal_coords=optimal_coords,
        )
        evaluated_points = [c for c in all_candidates if c.is_feasible]

        steps.append(self._build_step_feasibility(all_candidates, is_feasible=True))
        steps.append(
            self._build_step_objective_evaluation(
                problem,
                evaluated_points,
                best_z,
                recession_dirs=recession_dirs,
                is_unbounded=False,
            )
        )

        primary_opt = optimal_coords[0]
        v1_name, v2_name = problem.get_variable_names()
        optimal_point = {
            v1_name: self._clean_zero(primary_opt[0]),
            v2_name: self._clean_zero(primary_opt[1]),
        }

        if status == SolutionStatus.MULTIPLE_OPTIMA:
            if len(optimal_coords) >= 2:
                pts_str = ", ".join(
                    f"({self._fmt_num(x1)}, {self._fmt_num(x2)})" for x1, x2 in optimal_coords
                )
                conclusion_msg = (
                    f"Existen múltiples soluciones óptimas con valor Z* = {self._fmt_num(best_z)} "
                    f"a lo largo del segmento que une los vértices {pts_str}."
                )
            else:
                conclusion_msg = (
                    f"Existen múltiples soluciones óptimas con valor Z* = {self._fmt_num(best_z)} "
                    f"a lo largo de un rayo óptimo que parte de "
                    f"({self._fmt_num(primary_opt[0])}, {self._fmt_num(primary_opt[1])})."
                )
        else:
            conclusion_msg = (
                f"Solución óptima única en {v1_name}* = {self._fmt_num(primary_opt[0])}, "
                f"{v2_name}* = {self._fmt_num(primary_opt[1])} con Z* = {self._fmt_num(best_z)}."
            )

        if not is_region_bounded:
            warnings.append(
                "La región factible es geométricamente abierta (no acotada), pero la función "
                "objetivo alcanza un valor óptimo finito."
            )

        steps.append(
            GraphicalStep(
                step_number=5,
                title="Conclusión final",
                description=conclusion_msg,
                latex=(
                    f"({v1_name}^*, {v2_name}^*) = "
                    f"({self._fmt_num(primary_opt[0])}, {self._fmt_num(primary_opt[1])}), "
                    f"\\quad Z^* = {self._fmt_num(best_z)}"
                ),
            )
        )

        return SolverResult(
            status=status,
            objective_value=best_z,
            optimal_point=optimal_point,
            optimal_vertices=optimal_coords,
            feasible_vertices=ordered_coords,
            all_candidates=all_candidates,
            boundary_lines=boundary_lines,
            is_region_bounded=is_region_bounded,
            recession_directions=recession_dirs,
            is_degenerate=is_degenerate,
            steps=steps,
            warnings=warnings,
            message=conclusion_msg,
        )

    @staticmethod
    def _clean_zero(val: float) -> float:
        """Normaliza -0.0 o valores dentro de EPSILON a 0.0."""
        return 0.0 if is_zero(val) else float(val)

    @staticmethod
    def _fmt_num(val: float) -> str:
        """Formatea un número real de forma compacta para descripciones pedagógicas."""
        cleaned = 0.0 if is_zero(val) else val
        if almost_equal(cleaned, round(cleaned)):
            return str(int(round(cleaned)))
        return f"{cleaned:.4f}".rstrip("0").rstrip(".")

    @staticmethod
    def _point_key(x1: float, x2: float) -> tuple[int, int]:
        """Clave cuantizada de respaldo para asociar puntos ya deduplicados."""
        return (round(x1 * 1e7), round(x2 * 1e7))

    def _build_conditions_and_lines(
        self, problem: LPProblem
    ) -> tuple[list[_NormalizedCondition], list[BoundaryLine]]:
        """Construye la lista completa de condiciones y rectas frontera (restricciones + signos)."""
        conditions: list[_NormalizedCondition] = []
        boundary_lines: list[BoundaryLine] = []

        for idx, constr in enumerate(problem.constraints):
            label = constr.name.strip() or f"R{idx + 1}"
            cond = _NormalizedCondition(
                label=label,
                a1=constr.a1,
                a2=constr.a2,
                sense=constr.sense,
                rhs=constr.rhs,
                is_sign_boundary=False,
            )
            conditions.append(cond)

            if not constr.is_trivial_zero:
                boundary_lines.append(
                    BoundaryLine(
                        label=label,
                        a1=constr.a1,
                        a2=constr.a2,
                        rhs=constr.rhs,
                        sense=constr.sense,
                        is_sign_boundary=False,
                    )
                )

        # Fronteras implícitas según el signo de x1 y x2
        for var in problem.variables:
            if var.sign == VariableSign.FREE:
                continue

            a1 = 1.0 if var.index == 0 else 0.0
            a2 = 1.0 if var.index == 1 else 0.0
            sense = (
                ConstraintSense.GEQ
                if var.sign == VariableSign.NON_NEGATIVE
                else ConstraintSense.LEQ
            )
            label = f"Eje {var.name} = 0"

            conditions.append(
                _NormalizedCondition(
                    label=label,
                    a1=a1,
                    a2=a2,
                    sense=sense,
                    rhs=0.0,
                    is_sign_boundary=True,
                )
            )
            boundary_lines.append(
                BoundaryLine(
                    label=label,
                    a1=a1,
                    a2=a2,
                    rhs=0.0,
                    sense=sense,
                    is_sign_boundary=True,
                )
            )

        return conditions, boundary_lines

    def _compute_pairwise_intersections(
        self, boundary_lines: list[BoundaryLine]
    ) -> list[tuple[float, float, tuple[str, str]]]:
        """Resuelve todos los sistemas 2x2 entre pares de rectas frontera no paralelas."""
        intersections: list[tuple[float, float, tuple[str, str]]] = []
        n_lines = len(boundary_lines)

        for i in range(n_lines):
            line_p = boundary_lines[i]
            norm_p = math.hypot(line_p.a1, line_p.a2)
            for j in range(i + 1, n_lines):
                line_q = boundary_lines[j]
                norm_q = math.hypot(line_q.a1, line_q.a2)

                coeff_matrix = np.array(
                    [[line_p.a1, line_p.a2], [line_q.a1, line_q.a2]],
                    dtype=float,
                )
                det = float(np.linalg.det(coeff_matrix))
                det_tol = EPSILON * max(1.0, norm_p * norm_q)

                if is_zero(det, eps=det_tol):
                    continue

                rhs_vec = np.array([line_p.rhs, line_q.rhs], dtype=float)
                sol = np.linalg.solve(coeff_matrix, rhs_vec)
                x1_val = self._clean_zero(float(sol[0]))
                x2_val = self._clean_zero(float(sol[1]))
                intersections.append((x1_val, x2_val, (line_p.label, line_q.label)))

        return intersections

    def _deduplicate_points(
        self, points: list[tuple[float, float, tuple[str, str]]]
    ) -> list[tuple[float, float, tuple[str, str]]]:
        """Elimina puntos de intersección duplicados dentro de la tolerancia EPSILON."""
        unique: list[tuple[float, float, tuple[str, str]]] = []
        for x1_val, x2_val, pair in points:
            pt_tol = EPSILON * max(1.0, abs(x1_val), abs(x2_val))
            already_exists = any(
                almost_equal(x1_val, ux, eps=pt_tol) and almost_equal(x2_val, uy, eps=pt_tol)
                for ux, uy, _ in unique
            )
            if not already_exists:
                unique.append((x1_val, x2_val, pair))
        return unique

    def _find_vertexless_feasible_point(
        self,
        conditions: list[_NormalizedCondition],
        boundary_lines: list[BoundaryLine],
    ) -> tuple[float, float] | None:
        """Busca un punto factible testigo cuando la región no posee vértices (p.ej. franja)."""
        candidates: list[tuple[float, float]] = [(0.0, 0.0)]
        for line in boundary_lines:
            denom = line.a1 * line.a1 + line.a2 * line.a2
            if not is_zero(denom):
                px = self._clean_zero((line.rhs * line.a1) / denom)
                py = self._clean_zero((line.rhs * line.a2) / denom)
                candidates.append((px, py))

        for px, py in candidates:
            if all(cond.is_satisfied(px, py) for cond in conditions):
                return (px, py)
        return None

    @staticmethod
    def _order_feasible_vertices(
        coords: list[tuple[float, float]]
    ) -> list[tuple[float, float]]:
        """Ordena vértices factibles angularmente respecto al centroide para formar el polígono."""
        if len(coords) <= 2:
            return sorted(coords, key=lambda pt: (pt[0], pt[1]))

        cx = sum(pt[0] for pt in coords) / len(coords)
        cy = sum(pt[1] for pt in coords) / len(coords)
        return sorted(
            coords,
            key=lambda pt: (
                math.atan2(pt[1] - cy, pt[0] - cx),
                math.hypot(pt[0] - cx, pt[1] - cy),
            ),
        )

    @staticmethod
    def _normalized_line_signature(line: BoundaryLine) -> tuple[float, float, float]:
        """Normaliza una recta frontera a vector unitario canónico para distinguir duplicados."""
        norm = math.hypot(line.a1, line.a2)
        u1 = line.a1 / norm
        u2 = line.a2 / norm
        ur = line.rhs / norm
        # Orientación canónica para evitar diferenciar L y -L
        if is_negative(u1) or (is_zero(u1) and is_negative(u2)):
            u1, u2, ur = -u1, -u2, -ur
        return (u1, u2, ur)

    def _detect_degeneracy(
        self,
        feasible_coords: list[tuple[float, float]],
        boundary_lines: list[BoundaryLine],
    ) -> bool:
        """Detecta degeneración cuando >= 3 rectas frontera distintas pasan por un vértice."""
        distinct_lines: list[BoundaryLine] = []
        signatures: list[tuple[float, float, float]] = []
        for line in boundary_lines:
            sig = self._normalized_line_signature(line)
            if not any(
                almost_equal(sig[0], s[0])
                and almost_equal(sig[1], s[1])
                and almost_equal(sig[2], s[2])
                for s in signatures
            ):
                distinct_lines.append(line)
                signatures.append(sig)

        for x1_val, x2_val in feasible_coords:
            active_count = 0
            for line in distinct_lines:
                tol = EPSILON * max(1.0, math.hypot(line.a1, line.a2), abs(line.rhs))
                if is_zero(line.a1 * x1_val + line.a2 * x2_val - line.rhs, eps=tol):
                    active_count += 1
            if active_count >= 3:
                return True
        return False

    def _compute_recession_directions(
        self,
        problem: LPProblem,
        conditions: list[_NormalizedCondition],
        boundary_lines: list[BoundaryLine],
    ) -> list[tuple[float, float]]:
        """Calcula analíticamente las direcciones unitarias del cono de recesión factible."""
        candidate_dirs: list[tuple[float, float]] = [
            (1.0, 0.0),
            (0.0, 1.0),
            (-1.0, 0.0),
            (0.0, -1.0),
        ]

        # Dirección de mejora del objetivo
        c_norm = math.hypot(problem.c1, problem.c2)
        if not is_zero(c_norm):
            sign = 1.0 if problem.objective_type == OptimizationType.MAXIMIZE else -1.0
            candidate_dirs.append(
                (sign * problem.c1 / c_norm, sign * problem.c2 / c_norm)
            )

        # Tangentes e inward normals de cada recta frontera
        for line in boundary_lines:
            norm = math.hypot(line.a1, line.a2)
            if is_zero(norm):
                continue
            t_pos = (-line.a2 / norm, line.a1 / norm)
            t_neg = (line.a2 / norm, -line.a1 / norm)
            candidate_dirs.extend([t_pos, t_neg])

            if line.sense == ConstraintSense.LEQ:
                candidate_dirs.append((-line.a1 / norm, -line.a2 / norm))
            elif line.sense == ConstraintSense.GEQ:
                candidate_dirs.append((line.a1 / norm, line.a2 / norm))

        valid_dirs: list[tuple[float, float]] = []
        for d1, d2 in candidate_dirs:
            d_norm = math.hypot(d1, d2)
            if is_zero(d_norm):
                continue
            u1 = self._clean_zero(d1 / d_norm)
            u2 = self._clean_zero(d2 / d_norm)
            if all(cond.is_recession_satisfied(u1, u2) for cond in conditions):
                if not any(
                    almost_equal(u1, vx) and almost_equal(u2, vy) for vx, vy in valid_dirs
                ):
                    valid_dirs.append((u1, u2))

        valid_dirs.sort(key=lambda d: math.atan2(d[1], d[0]))
        return valid_dirs

    @classmethod
    def _is_objective_unbounded(
        cls, problem: LPProblem, recession_dirs: list[tuple[float, float]]
    ) -> bool:
        """Verifica si alguna dirección de recesión mejora indefinidamente Z."""
        return cls._first_improving_direction(problem, recession_dirs) is not None

    @staticmethod
    def _first_improving_direction(
        problem: LPProblem, recession_dirs: list[tuple[float, float]]
    ) -> tuple[float, float] | None:
        """Retorna la primera dirección de recesión que mejora Z indefinidamente."""
        obj_tol = EPSILON * max(1.0, abs(problem.c1), abs(problem.c2))
        is_max = problem.objective_type == OptimizationType.MAXIMIZE
        for d1, d2 in recession_dirs:
            slope = problem.c1 * d1 + problem.c2 * d2
            if is_max and is_positive(slope, eps=obj_tol):
                return (d1, d2)
            if not is_max and is_negative(slope, eps=obj_tol):
                return (d1, d2)
        return None

    def _build_candidate_evaluations(
        self,
        problem: LPProblem,
        feasible_ordered: list[tuple[float, float, tuple[str, str]]],
        infeasible_items: list[tuple[float, float, tuple[str, str], list[str]]],
        optimal_coords: list[tuple[float, float]],
    ) -> list[VertexEvaluation]:
        """Construye la lista ordenada de objetos VertexEvaluation (factibles e infactibles)."""
        candidates: list[VertexEvaluation] = []

        for idx, (x1_val, x2_val, pair) in enumerate(feasible_ordered, start=1):
            z_val = self._clean_zero(problem.evaluate_objective(x1_val, x2_val))
            pt_tol = EPSILON * max(1.0, abs(x1_val), abs(x2_val))
            is_opt = any(
                almost_equal(x1_val, ox, eps=pt_tol) and almost_equal(x2_val, oy, eps=pt_tol)
                for ox, oy in optimal_coords
            )
            candidates.append(
                VertexEvaluation(
                    label=f"V{idx}",
                    x1=x1_val,
                    x2=x2_val,
                    objective_value=z_val,
                    is_feasible=True,
                    is_optimal=is_opt,
                    intersecting_lines=pair,
                    violated_constraints=[],
                )
            )

        for idx, (x1_val, x2_val, pair, violated) in enumerate(infeasible_items, start=1):
            z_val = self._clean_zero(problem.evaluate_objective(x1_val, x2_val))
            candidates.append(
                VertexEvaluation(
                    label=f"P{idx}",
                    x1=x1_val,
                    x2=x2_val,
                    objective_value=z_val,
                    is_feasible=False,
                    is_optimal=False,
                    intersecting_lines=pair,
                    violated_constraints=violated,
                )
            )

        return candidates

    def _build_step_boundary_lines(
        self, problem: LPProblem, boundary_lines: list[BoundaryLine]
    ) -> GraphicalStep:
        """Genera el Paso 1 pedagógico: rectas frontera y cortes con los ejes."""
        v1, v2 = problem.get_variable_names()
        details: list[str] = []
        latex_lines: list[str] = []

        for line in boundary_lines:
            eq_str = (
                f"{self._fmt_num(line.a1)}{v1} + {self._fmt_num(line.a2)}{v2} = "
                f"{self._fmt_num(line.rhs)}"
            )
            intercepts: list[str] = []
            if not is_zero(line.a1):
                x1_int = self._clean_zero(line.rhs / line.a1)
                intercepts.append(f"corte {v1}: ({self._fmt_num(x1_int)}, 0)")
            if not is_zero(line.a2):
                x2_int = self._clean_zero(line.rhs / line.a2)
                intercepts.append(f"corte {v2}: (0, {self._fmt_num(x2_int)})")
            if not intercepts:
                intercepts.append("recta constante")
            details.append(f"{line.label}: {eq_str} -> {', '.join(intercepts)}")

            a1_tex = self._fmt_num(line.a1)
            a2_tex = self._fmt_num(line.a2)
            rhs_tex = self._fmt_num(line.rhs)
            latex_lines.append(
                f"\\text{{{line.label}}}:\\; {a1_tex}x_1 + {a2_tex}x_2 = {rhs_tex}"
            )

        return GraphicalStep(
            step_number=1,
            title="Rectas frontera y cortes con los ejes",
            description=(
                "Se convierten las restricciones y condiciones de signo de las variables "
                f"{v1} y {v2} en ecuaciones de rectas frontera y se calculan sus interceptos."
            ),
            latex=" \\\\ ".join(latex_lines),
            details=details,
        )

    def _build_step_intersections(
        self,
        problem: LPProblem,
        unique_points: list[tuple[float, float, tuple[str, str]]],
    ) -> GraphicalStep:
        """Genera el Paso 2 pedagógico: intersecciones 2x2 calculadas."""
        v1, v2 = problem.get_variable_names()
        details = [
            f"({self._fmt_num(x1)}, {self._fmt_num(x2)}) de {pair[0]} ∩ {pair[1]}"
            for x1, x2, pair in unique_points
        ]
        if unique_points:
            pts_latex = ",\\; ".join(
                f"({self._fmt_num(x1)}, {self._fmt_num(x2)})"
                for x1, x2, _ in unique_points
            )
            latex = f"\\text{{Candidatos}} ({v1}, {v2}) = \\{{{pts_latex}\\}}"
        else:
            latex = r"\text{No hay intersecciones únicas entre pares de rectas no paralelas.}"

        return GraphicalStep(
            step_number=2,
            title="Intersecciones entre pares de rectas",
            description=(
                f"Se resolvieron los sistemas lineales 2×2 para cada pareja de rectas "
                f"no paralelas, obteniendo {len(unique_points)} puntos candidatos únicos."
            ),
            latex=latex,
            details=details,
        )

    def _build_step_feasibility(
        self, all_candidates: list[VertexEvaluation], is_feasible: bool
    ) -> GraphicalStep:
        """Genera el Paso 3 pedagógico: filtrado de vértices factibles."""
        feasible_pts = [c for c in all_candidates if c.is_feasible]
        infeasible_pts = [c for c in all_candidates if not c.is_feasible]

        details: list[str] = []
        for c in feasible_pts:
            details.append(
                f"{c.label} ({self._fmt_num(c.x1)}, {self._fmt_num(c.x2)}): Factible"
            )
        for c in infeasible_pts:
            viol = ", ".join(c.violated_constraints)
            details.append(
                f"{c.label} ({self._fmt_num(c.x1)}, {self._fmt_num(c.x2)}): "
                f"Infactible (incumple: {viol})"
            )

        if not is_feasible:
            desc = (
                "Ningún punto candidato satisface simultáneamente todas las restricciones "
                "y signos de las variables; la región factible es vacía."
            )
            latex = r"\mathcal{F} = \emptyset"
        else:
            verts_tex = ",\\; ".join(
                f"{c.label}({self._fmt_num(c.x1)}, {self._fmt_num(c.x2)})"
                for c in feasible_pts
            )
            desc = (
                f"Se validaron {len(feasible_pts)} vértice(s) factible(s) y se descartaron "
                f"{len(infeasible_pts)} punto(s) infactible(s)."
            )
            latex = (
                f"\\text{{Vértices factibles}} = \\{{{verts_tex}\\}}"
                if feasible_pts
                else r"\mathcal{F} \neq \emptyset \text{ (sin vértices)}"
            )

        return GraphicalStep(
            step_number=3,
            title="Filtrado de factibilidad",
            description=desc,
            latex=latex,
            details=details,
        )

    def _build_step_objective_evaluation(
        self,
        problem: LPProblem,
        feasible_evals: list[VertexEvaluation],
        best_z: float | None,
        recession_dirs: list[tuple[float, float]] | None = None,
        is_unbounded: bool = False,
    ) -> GraphicalStep:
        """Genera el Paso 4 pedagógico: acotación y evaluación de Z en vértices factibles."""
        c1_str = self._fmt_num(problem.c1)
        c2_str = self._fmt_num(problem.c2)
        v1, v2 = problem.get_variable_names()

        details: list[str] = []
        eval_tex: list[str] = []

        for v in feasible_evals:
            x1_s = self._fmt_num(v.x1)
            x2_s = self._fmt_num(v.x2)
            z_s = self._fmt_num(v.objective_value)
            mark = " [ÓPTIMO]" if v.is_optimal else ""
            details.append(f"{v.label} ({x1_s}, {x2_s}) -> Z = {z_s}{mark}")
            eval_tex.append(
                f"Z({v.label}) = ({c1_str})({x1_s}) + ({c2_str})({x2_s}) = {z_s}"
            )

        if is_unbounded:
            desc = (
                "La región factible es no acotada y posee al menos una dirección de recesión "
                f"donde Z = {c1_str}{v1} + {c2_str}{v2} mejora indefinidamente."
            )
            if recession_dirs:
                dirs_txt = ", ".join(
                    f"({self._fmt_num(d1)}, {self._fmt_num(d2)})" for d1, d2 in recession_dirs
                )
                details.append(f"Direcciones de recesión factibles: {dirs_txt}")
            latex = r"C_{\text{rec}} \text{ permite mejora ilimitada de } Z"
        elif best_z is None:
            desc = "No es posible evaluar la función objetivo porque la región factible es vacía."
            latex = r"\text{Sin puntos factibles para evaluar } Z"
        else:
            action = (
                "máximo"
                if problem.objective_type == OptimizationType.MAXIMIZE
                else "mínimo"
            )
            desc = (
                f"Se evaluó Z = {c1_str}{v1} + {c2_str}{v2} en cada vértice factible "
                f"y se verificó la acotación, obteniendo el valor {action} "
                f"Z* = {self._fmt_num(best_z)}."
            )
            latex = " \\\\ ".join(eval_tex) if eval_tex else f"Z^* = {self._fmt_num(best_z)}"

        return GraphicalStep(
            step_number=4,
            title="Análisis de acotación y evaluación de Z",
            description=desc,
            latex=latex,
            details=details,
        )
