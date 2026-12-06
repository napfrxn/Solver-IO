# Arquitectura de Software — IO Educational Solver

## 1. Visión general

El proyecto implementa dos motores matemáticos educativos completamente independientes de la interfaz:

1. **Programación Lineal en $\mathbb{R}^2$** mediante el Método Gráfico (`GraphicalSolver`).
2. **Problema de la Diligencia** mediante Programación Dinámica clásica hacia atrás (`StagecoachSolver`).

La arquitectura sigue un estilo de **capas limpias** con una regla central: el dominio matemático y los algoritmos no conocen Streamlit, Plotly, pandas ni ningún solver externo. La interfaz consume modelos y resultados inmutables; la capa de visualización transforma esos resultados en figuras y cadenas LaTeX.

```text
+-----------------------------------------------------------------------------+
|                         CAPA DE INTERFAZ (Streamlit)                        |
|  src/ui/app.py  |  state.py / stagecoach_state.py  |  src/ui/components/*   |
+--------------------------------------+--------------------------------------+
                                       |
                       Invoca / consume | (modelos y resultados del dominio)
                                       v
+--------------------------------------+--------------------------------------+
|                    CAPA DE VISUALIZACIÓN Y FORMATO                          |
|  plotter_2d.py / latex_formatter.py  |  stagecoach_plotter.py / formatter   |
+--------------------------------------+--------------------------------------+
                                       |
                       Consume         | (SolverResult, StagecoachResult)
                                       v
+--------------------------------------+--------------------------------------+
|                          CAPA DE ALGORITMOS (SOLVERS)                       |
|  base_solver.py  |  graphical_solver.py  |  stagecoach_solver.py            |
+--------------------------------------+--------------------------------------+
                                       |
                       Opera sobre      | (modelos inmutables Pydantic v2)
                                       v
+-----------------------------------------------------------------------------+
|                         CAPA DE DOMINIO MATEMÁTICO                          |
|  models.py  |  stagecoach.py  |  enums.py  |  exceptions.py                 |
+--------------------------------------+--------------------------------------+
                                       |
                       Se apoya en     v
+-----------------------------------------------------------------------------+
|                           CAPA DE UTILIDADES BASE                           |
|  src/utils/numeric.py (EPSILON, comparaciones seguras, fracciones exactas)  |
+-----------------------------------------------------------------------------+
```

## 2. Principios de diseño

- **Separación estricta de responsabilidades:** el dominio describe el problema; los solvers calculan; la visualización presenta; la UI orquesta.
- **Inmutabilidad:** los modelos de dominio y resultado usan `ConfigDict(frozen=True)` de Pydantic v2.
- **Trazabilidad pedagógica:** cada ejecución produce pasos y tablas intermedias (`GraphicalStep`, `StageDPTable`, `StateDPDecision`) en lugar de solo un valor final.
- **Cero dependencia de optimizadores externos:** no se importan `scipy.optimize`, `pulp`, `ortools` ni `cvxpy`.
- **Tolerancia numérica explícita:** todas las comparaciones de flotantes pasan por `EPSILON = 1e-9` y los auxiliares de `src/utils/numeric.py`.
- **Presentación desacoplada:** las funciones de formato y graficación reciben modelos ya calculados y no modifican el estado del solver.

## 3. Estructura del repositorio

```text
Solver-IO/
├── requirements.txt           # Dependencias de ejecución y pruebas
├── pytest.ini                 # Configuración de pytest
├── src/
│   ├── domain/                # Modelos, enums y excepciones
│   │   ├── enums.py
│   │   ├── exceptions.py
│   │   ├── models.py          # PL 2D
│   │   └── stagecoach.py      # PD Diligencia
│   ├── solvers/               # Motores de resolución
│   │   ├── base_solver.py
│   │   ├── graphical_solver.py
│   │   └── stagecoach_solver.py
│   ├── visualization/         # Plotly, pandas y LaTeX
│   │   ├── plotter_2d.py
│   │   ├── latex_formatter.py
│   │   ├── stagecoach_plotter.py
│   │   └── stagecoach_formatter.py
│   ├── ui/                    # Streamlit
│   │   ├── app.py
│   │   ├── state.py
│   │   ├── stagecoach_state.py
│   │   └── components/
│   │       ├── problem_form.py
│   │       ├── graph_viewer.py
│   │       ├── step_viewer.py
│   │       ├── stagecoach_form.py
│   │       └── stagecoach_viewer.py
│   └── utils/
│       └── numeric.py
├── examples/
│   ├── preset_problems.py     # 9 casos 2D
│   └── stagecoach_presets.py  # 4 casos de Diligencia
├── tests/
│   ├── test_models.py
│   ├── test_numeric.py
│   ├── test_graphical.py
│   ├── test_stagecoach.py
│   └── test_presets.py
└── docs/
    ├── arquitectura.md
    ├── especificacion_funcional.md
    ├── metodos_matematicos.md
    ├── casos_de_prueba.md
    └── diseño_ui.md
```

## 4. Responsabilidades por módulo

### 4.1 `src/domain/`

| Archivo | Responsabilidad |
| :--- | :--- |
| `enums.py` | Enumeraciones compartidas: `OptimizationType`, `ConstraintSense`, `VariableSign` y `SolutionStatus`. |
| `exceptions.py` | Jerarquía `SolverDomainError` con `InvalidProblemError`, `InfeasibleProblemError`, `UnboundedProblemError` y `NumericalInstabilityError`. Cada error incluye `message` y `user_hint`. |
| `models.py` | Modelos 2D: `Variable`, `Constraint`, `LPProblem`, `BoundaryLine`, `VertexEvaluation`, `GraphicalStep` y `SolverResult`. Valida exactamente dos variables, coeficientes finitos, nombres únicos e índices consistentes. |
| `stagecoach.py` | Modelos de la Diligencia: `StageTransition`, `StagecoachProblem`, `CandidateTransitionEval`, `StateDPDecision`, `StageDPTable` y `StagecoachResult`. Valida la red estratificada, origen/destino únicos, estados únicos y transiciones entre niveles consecutivos. |

### 4.2 `src/utils/`

| Archivo | Responsabilidad |
| :--- | :--- |
| `numeric.py` | `EPSILON = 1e-9`; funciones `is_zero`, `is_positive`, `is_negative`, `is_non_negative`, `is_non_positive`, `almost_equal` y `to_fraction_str` para fracciones exactas. |

### 4.3 `src/solvers/`

| Archivo | Responsabilidad |
| :--- | :--- |
| `base_solver.py` | Contrato genérico `BaseSolver(ABC, Generic[ProblemT, ResultT])` con `solve(problem) -> result`. |
| `graphical_solver.py` | Construye rectas frontera (restricciones + signos), calcula intersecciones $2 \times 2$ con `numpy.linalg`, filtra factibilidad, ordena vértices, analiza el cono de recesión, detecta degeneración y múltiples óptimos, y genera cinco `GraphicalStep`. |
| `stagecoach_solver.py` | Aplica Bellman desde $t = N$ hasta $t = 1$, registra tablas candidato por candidato, detecta empates dentro de `EPSILON`, identifica estados sin ruta y reconstruye todas las rutas óptimas mediante DFS. |

### 4.4 `src/visualization/`

| Archivo | Responsabilidad |
| :--- | :--- |
| `plotter_2d.py` | `compute_bounding_box` y `plot_graphical_2d`: región factible (polígono, segmento o punto), rectas, candidatos, vértices, isovalor $Z^*$, segmento/rayo de óptimos y dirección de mejora ilimitada. |
| `latex_formatter.py` | Formato de variables, escalares, restricciones, rectas, signos, modelo completo, evaluación de vértices y DataFrame comparativo. |
| `stagecoach_plotter.py` | `plot_stagecoach_network`: red por etapas con nodos coloreados, costos en aristas, valores $f_t^*(s_t)$ y rutas óptimas resaltadas. |
| `stagecoach_formatter.py` | Formulación de Bellman en LaTeX, DataFrame tabular por etapa y desglose LaTeX de cada ruta óptima. |

> `matplotlib` figura en `requirements.txt` como soporte secundario, pero el flujo actual usa Plotly para las visualizaciones y pandas para las tablas.

### 4.5 `src/ui/`

| Archivo | Responsabilidad |
| :--- | :--- |
| `app.py` | Punto de entrada. Configura la página, inicializa estados, renderiza la barra lateral y despacha al módulo seleccionado. |
| `state.py` | Estado de sesión del módulo 2D: inicialización, carga de presets, alta/baja de restricciones, construcción del `LPProblem` y guardado del resultado. |
| `stagecoach_state.py` | Estado de sesión del módulo de Diligencia: etapas como texto, mapa de costos, construcción del `StagecoachProblem` y guardado del resultado. |
| `components/problem_form.py` | Formulario 2D, validación en vivo, vista previa LaTeX y botón de resolución. |
| `components/graph_viewer.py` | Gráfica 2D y tabla de vértices con estilos por estado. |
| `components/step_viewer.py` | Pasos pedagógicos y resumen final 2D. |
| `components/stagecoach_form.py` | Constructor de niveles, matrices de costos por etapa, vista previa de Bellman y resolución. |
| `components/stagecoach_viewer.py` | Red, tablas DP inversas, resaltado de decisiones y reconstrucción de rutas. |

### 4.6 `examples/`

Los presets son datos puros de dominio, sin dependencia de Streamlit:

- `preset_problems.py`: nueve problemas 2D canónicos y casos especiales.
- `stagecoach_presets.py`: cuatro redes de Diligencia (clásica, logística, maximización y red desconectada).

## 5. Flujos de datos

### 5.1 Método Gráfico 2D

```text
Formulario Streamlit
        │
        ▼
build_problem_from_state() ──► LPProblem (Pydantic, inmutable)
        │
        ▼
GraphicalSolver.solve(problem) ──► SolverResult
        │                              │
        │                              ├── boundary_lines
        │                              ├── all_candidates / feasible_vertices
        │                              ├── optimal_vertices / recession_directions
        │                              └── steps (GraphicalStep)
        ▼
plot_graphical_2d() + format_vertices_dataframe() + format_lp_problem_latex()
        │
        ▼
Streamlit: pestañas de gráfica, pasos y resumen
```

### 5.2 Problema de la Diligencia (PD hacia atrás)

```text
Formulario Streamlit (etapas + matriz de costos)
        │
        ▼
build_stagecoach_problem_from_state() ──► StagecoachProblem (Pydantic, inmutable)
        │
        ▼
StagecoachSolver.solve(problem) ──► StagecoachResult
        │                              │
        │                              ├── stage_tables (t = N … 1)
        │                              ├── state_values
        │                              ├── optimal_paths
        │                              └── warnings (empates, estados sin ruta)
        ▼
plot_stagecoach_network() + format_stage_dp_dataframe() + format_stagecoach_routes_latex()
        │
        ▼
Streamlit: red, tablas DP y reconstrucción de rutas
```

## 6. Reglas de dependencia

| Capa | Puede importar | No puede importar |
| :--- | :--- | :--- |
| `src/domain` | `pydantic`, stdlib, `src.utils`, `src.domain` | Streamlit, Plotly, pandas, matplotlib, solvers, UI, optimizadores externos |
| `src/solvers` | `numpy`, stdlib, `src.domain`, `src.utils` | Streamlit, Plotly, pandas, matplotlib, UI |
| `src/visualization` | `plotly`, `pandas`, stdlib, `src.domain`, `src.utils` | Streamlit, solvers, UI |
| `src/ui` | `streamlit`, `pandas`, `examples`, `src.domain`, `src.solvers`, `src.visualization`, `src.utils` | — (es la capa superior) |
| `examples` | `src.domain`, stdlib | Streamlit, Plotly, solvers |

La prueba `test_architecture_isolation_no_forbidden_imports` verifica con AST que `src/domain` y `src/solvers` no importen `streamlit`, `plotly`, `matplotlib`, `pandas`, `scipy`, `pulp`, `ortools`, `cvxpy`, `src.ui` ni `src.visualization`.

## 7. Decisiones de diseño (ADR)

### ADR-01 — Tolerancia numérica global `EPSILON = 1e-9`

Se centraliza en `src/utils/numeric.py`. Los solvers escalan la tolerancia según la magnitud de los coeficientes, el lado derecho o los valores objetivo para evitar falsos positivos/negativos en:

- Determinantes de sistemas $2 \times 2$.
- Factibilidad de vértices.
- Deduplicación de intersecciones.
- Comparación de valores $Z$ y detección de múltiples óptimos.
- Empates de Bellman.
- Detección de rectas activas en un vértice degenerado.

### ADR-02 — Separar región no acotada de objetivo no acotado

`SolverResult.is_region_bounded` describe la geometría de la región factible. `SolutionStatus.UNBOUNDED` describe el comportamiento de la función objetivo. Esto permite representar correctamente una región abierta con óptimo finito (por ejemplo, un mínimo en un vértice) sin marcarla como no acotada.

### ADR-03 — Red estratificada acíclica para la Diligencia

`StagecoachProblem` exige que cada transición conecte un estado del nivel $t$ con uno del nivel $t+1$. Esto garantiza un DAG estratificado, habilita el barrido exacto $t = N \to 1$ y evita ciclos o aristas que salten etapas.

### ADR-04 — Reconstrucción multi-ruta mediante DFS

El solver guarda, por estado, todas las decisiones óptimas `x_t^*(s_t)` dentro de la tolerancia. Luego un DFS desde el origen reconstruye todas las rutas óptimas, no solo una. La misma estructura permite reportar empates y rutas alternativas.

### ADR-05 — Modelos inmutables y resultados trazables

Los modelos y resultados son `frozen=True`. Los pasos intermedios se registran en objetos inmutables (`GraphicalStep`, `StageDPTable`, `StateDPDecision`), lo que facilita pruebas deterministas, auditoría pedagógica y renderizado sin efectos colaterales.

### ADR-06 — Formato decimal y fraccionario desacoplado

Los solvers calculan con `float`. La decisión de mostrar decimales o fracciones exactas se toma en la capa de visualización mediante `format_scalar`, `to_fraction_str` y el estado de sesión (`use_fractions`, `decimals`). Así el cálculo no se contamina con decisiones de presentación.

## 8. Manejo de errores

- **Dominio:** Pydantic valida longitudes, tipos y valores finitos. Los errores de formulación se elevan como `InvalidProblemError` con un `user_hint` pedagógico.
- **UI:** los formularios capturan `SolverDomainError` y `ValueError`, muestran el mensaje y la sugerencia, y deshabilitan el botón de resolución mientras el modelo sea inválido.
- **Solver:** no se silencian excepciones. Los estados especiales (infactible, no acotado, empate, estado inalcanzable) se representan como resultados estructurados, no como errores de ejecución.
- **Pruebas:** los mensajes de error se verifican con `pytest.raises(..., match=...)`.

## 9. Complejidad

| Motor | Tiempo | Espacio |
| :--- | :--- | :--- |
| `GraphicalSolver` | $O(L^3)$ con $L = m + \text{fronteras de signo} \le m + 2$: $O(L^2)$ intersecciones y verificación contra $L$ condiciones. | $O(L^2)$ para candidatos e intersecciones. |
| `StagecoachSolver` | $O(N \cdot \lvert S \rvert \cdot \lvert X \rvert)$ para Bellman, equivalente a $O(V + E)$ sobre la red, más el costo de enumerar las rutas óptimas. | $O(V + E)$ para tablas por etapa, valores y mapa de decisiones. |

## 10. Puntos de extensión

- Nuevos presets: agregar datos en `examples/preset_problems.py` o `examples/stagecoach_presets.py`.
- Nuevos formatos de salida: extender `src/visualization/` sin tocar dominio ni solvers.
- Nuevas reglas de validación: agregar validadores en los modelos Pydantic.
- Nuevos módulos de IO: implementar `BaseSolver` con un nuevo par de modelos de problema/resultado.
