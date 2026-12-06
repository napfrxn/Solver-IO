# Casos de Prueba — IO Educational Solver

## 1. Estrategia de pruebas

La suite verifica cuatro niveles:

1. **Dominio:** validaciones de Pydantic, enums, excepciones y estructuras de resultado.
2. **Utilidades numéricas:** tolerancias, comparaciones y fracciones exactas.
3. **Algoritmos:** resultados finales, pasos intermedios, empates, degeneración y casos especiales.
4. **Integración:** presets, Plotly, formateadores LaTeX/DataFrame y ejecución de la app Streamlit con `AppTest`.

Los valores se comparan con `pytest.approx(..., abs=1e-5)` para evitar dependencias de la representación binaria de los flotantes.

### 1.1 Comandos

```bash
# Ejecutar toda la suite
pytest

# Ejecutar por archivo
pytest tests/test_graphical.py
pytest tests/test_stagecoach.py

# Cobertura
pytest --cov=src --cov-report=term-missing
```

La configuración está en `pytest.ini`:

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short
```

---

## 2. Presets 2D

Los casos están definidos en `examples/preset_problems.py` y se validan en `tests/test_presets.py`.

| # | Preset | Formulación resumida | Estado esperado | $Z^*$ | Punto / observación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Maximización Estándar (Wyndor Glass) | $\max 3x_1 + 5x_2$ s.a. $x_1 \le 4$, $2x_2 \le 12$, $3x_1 + 2x_2 \le 18$ | `OPTIMAL` | 36 | $(2, 6)$; 5 vértices factibles; región acotada. |
| 2 | Minimización con $\ge$ (Región Abierta) | $\min 0.4x_1 + 0.5x_2$ s.a. $0.3x_1 + 0.1x_2 \ge 2.7$, $0.5x_1 + 0.5x_2 \ge 6$ | `OPTIMAL` | 4.8 | $(12, 0)$; región no acotada con óptimo finito. |
| 3 | Restricción de Igualdad (=, Región 1D) | $\max 2x_1 + 3x_2$ s.a. $x_1 + x_2 = 4$, $2x_1 + x_2 \le 6$ | `OPTIMAL` | 12 | $(0, 4)$; región factible es un segmento. |
| 4 | Problema Mixto (=, $\ge$, $\le$) | $\min 4x_1 + x_2$ s.a. $3x_1 + x_2 = 3$, $4x_1 + 3x_2 \ge 6$, $x_1 + 2x_2 \le 4$ | `OPTIMAL` | 3.4 | $(2/5, 9/5) = (0.4, 1.8)$; 2 vértices factibles. |
| 5 | Variable Libre y No Positiva ($b < 0$) | $\max 2x_1 - 3x_2$ s.a. $-x_1 + x_2 \le -2$, $x_1 - 2x_2 \le 6$, $x_1 \le 4$; $x_1$ libre, $x_2 \le 0$ | `OPTIMAL` | 11 | $(4, -1)$; 4 vértices; solo una frontera de signo. |
| 6 | Múltiples Soluciones Óptimas | $\max 6x_1 + 4x_2$ s.a. $x_1 \le 4$, $2x_2 \le 12$, $3x_1 + 2x_2 \le 18$ | `MULTIPLE_OPTIMA` | 36 | Arista óptima entre $(2, 6)$ y $(4, 3)$. |
| 7 | Solución No Acotada | $\max 2x_1 + x_2$ s.a. $x_1 - x_2 \le 10$, $2x_1 - x_2 \le 40$ | `UNBOUNDED` | — | Existe dirección de recesión que mejora $Z$ indefinidamente. |
| 8 | Región Factible Vacía | $\max 3x_1 + 2x_2$ s.a. $x_1 + x_2 \le 2$, $2x_1 + 2x_2 \ge 8$ | `INFEASIBLE` | — | Restricciones contradictorias. |
| 9 | Vértice Degenerado | $\max 2x_1 + 3x_2$ s.a. $x_1 + x_2 \le 4$, $x_1 \le 2$, $x_2 \le 2$ | `OPTIMAL` | 10 | $(2, 2)$; tres rectas activas; `is_degenerate=True`. |

### 2.1 Verificaciones adicionales 2D

| Caso | Datos | Resultado esperado |
| :--- | :--- | :--- |
| Punto único 0D | $\max 5x_1 + 2x_2$ s.a. $x_1 + x_2 = 4$, $x_1 - x_2 = 0$ | `OPTIMAL`, $(2, 2)$, $Z^* = 14$; traza `Región factible (punto único)`. |
| Semiplano libre no acotado | $\max x_1 + x_2$ s.a. $x_1 + x_2 \ge 2$, $x_1, x_2$ libres | `UNBOUNDED`; figura Plotly válida. |
| Restricción trivial imposible | $0x_1 + 0x_2 \ge 5$ | `INFEASIBLE`. |
| Múltiples óptimos en rayo | $\min x_1$ s.a. $x_1 \ge 2$, $x_2 \ge 0$ | `MULTIPLE_OPTIMA`, $Z^* = 2$; traza `Rayo de óptimos múltiples`. |
| Variables con nombres personalizados | $u, v$ en lugar de $x_1, x_2$ | El origen se etiqueta con `Eje u = 0` y `Eje v = 0`. |
| Mínimo interior | $\min 0.6x_1 + 0.5x_2$ con las restricciones del preset 2 | `OPTIMAL`, $(7.5, 4.5)$, $Z^* = 6.75$. |
| Formato LaTeX | Modelo con $c = [0.5, -1]$, $x_1$ libre, $x_2 \le 0$ | El LaTeX contiene `\frac{1}{2}x_{1} - x_{2}`, `\frac{3}{2}`, `x_{1} \in \mathbb{R}` y `x_{2} \le 0`. |
| Aislamiento arquitectónico | AST sobre `src/domain` y `src/solvers` | No hay imports de Streamlit, Plotly, matplotlib, pandas ni optimizadores externos. |

---

## 3. Presets del Problema de la Diligencia

Los casos están definidos en `examples/stagecoach_presets.py` y se validan en `tests/test_stagecoach.py`.

| # | Preset | Etapas | Estado esperado | Valor óptimo | Ruta(s) / observación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Diligencia Clásico (Hillier & Lieberman) | A → B,C,D → E,F,G → H,I → J | `MULTIPLE_OPTIMA` | 11 | 3 rutas: A-C-E-H-J, A-D-E-H-J, A-D-F-I-J. |
| 2 | Red Logística (Ruta Única) | S → P1,P2 → Q1,Q2 → T | `OPTIMAL` | 10.5 | S → P2 → Q1 → T. |
| 3 | Maximización de Beneficio | O → N1,N2 → M1,M2 → D | `OPTIMAL` | 19 | O → N2 → M2 → D. |
| 4 | Red Desconectada | A → B,C → D,E → F | `INFEASIBLE` | — | No existe camino A → F. |

### 3.1 Valores por estado del caso clásico

| Estado | $f_t^*(s_t)$ |
| :--- | :--- |
| J | 0 |
| H | 3 |
| I | 4 |
| E | 4 |
| F | 7 |
| G | 6 |
| B | 11 |
| C | 7 |
| D | 8 |
| A | 11 |

Empates esperados:

- Etapa 2, estado B: decisiones E y F.
- Etapa 2, estado D: decisiones E y F.
- Etapa 1, estado A: decisiones C y D.

### 3.2 Verificaciones adicionales de Diligencia

| Caso | Datos | Resultado esperado |
| :--- | :--- | :--- |
| Rama muerta | A → B,C → D,E → Z; B-D existe pero D no llega a Z; C-E y E-Z existen | `OPTIMAL`, ruta A-C-E-Z con valor 9; `state_values["B"]` y `state_values["D"]` son `None`. |
| Empate dentro de `EPSILON` | A-B = 2, A-C = 2, B-Z = 3, C-Z = 3 + 1e-11 | `MULTIPLE_OPTIMA`, 2 rutas. |
| Red sin transiciones | Dos o más niveles sin aristas | `INFEASIBLE`, `optimal_paths=[]`. |
| Validaciones estructurales | Niveles vacíos, estados duplicados, origen/destino múltiples, aristas duplicadas, saltos de nivel, costos NaN/Inf | `InvalidProblemError` o `ValueError` según el caso. |
| Visualización | Caso clásico y caso infactible | `plot_stagecoach_network` devuelve un `go.Figure` válido. |
| Formato LaTeX y DataFrames | Caso clásico | La formulación contiene `f_{5}^*(J) = 0`; la etapa 2 tiene columnas E, F, G y `x_2*(s_2) = "E, F"`. |
| UI | Cambio de módulo, resolución del preset clásico y del de maximización | Sin excepciones; estado `MULTIPLE_OPTIMA` con 11 y luego `OPTIMAL` con 19. |

---

## 4. Mapeo de la suite

| Archivo | Funciones | Cobertura principal |
| :--- | :--- | :--- |
| `tests/test_models.py` | 9 | Creación válida de `LPProblem`, variables por defecto, rechazo de modelos no 2D, longitudes inválidas, nombres duplicados, índices inconsistentes, NaN/Inf y estructuras de resultado. |
| `tests/test_numeric.py` | 7 | `is_zero`, `is_positive`, `is_negative`, `is_non_negative`, `is_non_positive`, `almost_equal` y `to_fraction_str`. |
| `tests/test_graphical.py` | 14 | Presets 1-9, región 1D, punto único, variable libre/no positiva, RHS negativo, no acotado, infactible, restricción trivial, múltiples óptimos (arista y rayo), degeneración, LaTeX/DataFrame y aislamiento AST. |
| `tests/test_presets.py` | 2 | Parametrización de los 9 presets 2D y ejecución de la app Streamlit con `AppTest`. |
| `tests/test_stagecoach.py` | 8 | Validaciones de dominio, caso clásico con 3 rutas, ruta única, maximización, red desconectada, rama muerta, empate dentro de `EPSILON`, visualización/formato, parametrización de los 4 presets y UI. |
| **Total** | **40 funciones** | Con parametrización, la suite ejecuta además un caso por cada preset 2D y de Diligencia. |

### 4.1 Pruebas de interfaz

- `test_ui_app_import_and_streamlit_execution`: inicia la app, resuelve Wyndor Glass, agrega una restricción, carga el preset de múltiples óptimos y vuelve a resolver.
- `test_ui_stagecoach_module_execution`: cambia al módulo de Diligencia, resuelve el caso clásico, carga el preset de maximización, resuelve y agrega una etapa intermedia.

### 4.2 Prueba de aislamiento

`test_architecture_isolation_no_forbidden_imports` recorre con `ast` todos los archivos de `src/domain` y `src/solvers` y falla si aparece un import prohibido. También verifica que los optimizadores externos no estén cargados en `sys.modules`.

---

## 5. Criterios de regresión

Un cambio se considera seguro si:

1. Los 9 presets 2D mantienen estado y $Z^*$.
2. Los 4 presets de Diligencia mantienen estado, valor y rutas.
3. El caso clásico conserva exactamente sus 3 rutas óptimas.
4. Los empates se detectan dentro de `EPSILON`.
5. La app Streamlit inicia y resuelve sin excepciones.
6. Las pruebas de aislamiento arquitectónico siguen pasando.
7. Los formatos decimal y fraccionario siguen siendo coherentes.

> Los valores de este documento provienen de las aserciones de la suite. Si se modifica un preset, actualice también su caso de prueba y esta tabla.
