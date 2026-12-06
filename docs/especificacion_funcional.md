# Especificación Funcional — IO Educational Solver

## 1. Propósito y alcance

La aplicación resuelve y explica pedagógicamente dos problemas clásicos de Investigación de Operaciones:

1. **Programación Lineal en dos variables** mediante el Método Gráfico.
2. **Problema de la Diligencia** mediante Programación Dinámica clásica hacia atrás.

El sistema está orientado a docencia, estudio autónomo y verificación de resultados. No pretende sustituir un solver profesional de optimización, sino mostrar el procedimiento completo: formulación, cálculos intermedios, detección de casos especiales y conclusión.

### 1.1 Módulos disponibles

| Módulo | Motor | Entrada principal |
| :--- | :--- | :--- |
| Método Gráfico (PL 2D) | `GraphicalSolver` | `LPProblem` |
| Problema de la Diligencia (PD Hacia Atrás) | `StagecoachSolver` | `StagecoachProblem` |

### 1.2 Fuera de alcance

- Problemas con más de dos variables de decisión.
- Programación entera, mixta o no lineal.
- Análisis de sensibilidad, dualidad o análisis post-óptimo.
- Optimización multiobjetivo.
- Persistencia en base de datos, autenticación o multiusuario.
- Uso de `scipy.optimize`, `pulp`, `ortools`, `cvxpy` o cualquier solver externo.

---

## 2. Actores

| Actor | Descripción |
| :--- | :--- |
| Estudiante | Carga o edita un modelo, lo resuelve y consulta la explicación paso a paso. |
| Docente | Usa los presets y las tablas intermedias para explicar el método en clase. |
| Desarrollador | Extiende el dominio, los solvers, la visualización o la UI respetando las capas. |

---

## 3. Historias de usuario

| ID | Historia |
| :--- | :--- |
| **HU-01** | Como estudiante, quiero ingresar un problema de PL con dos variables, restricciones `<=`, `>=`, `=` y signos de variable, para resolverlo sin usar software de optimización. |
| **HU-02** | Como estudiante, quiero ver la formulación matemática en LaTeX mientras edito el modelo, para verificar que lo ingresado es correcto. |
| **HU-03** | Como estudiante, quiero visualizar rectas, región factible, vértices e isovalor óptimo, para comprender geométricamente la solución. |
| **HU-04** | Como estudiante, quiero revisar el cálculo paso a paso, para reproducir el método a mano. |
| **HU-05** | Como estudiante, quiero que el sistema identifique óptimo único, múltiples óptimos, no acotado, infactible y degeneración, para interpretar casos especiales. |
| **HU-06** | Como docente, quiero cargar ejemplos con un clic y alternar decimales/fracciones, para adaptar la explicación al nivel del curso. |
| **HU-07** | Como estudiante, quiero definir una red por etapas con costos de transición, para resolver el Problema de la Diligencia con PD hacia atrás. |
| **HU-08** | Como estudiante, quiero ver las tablas de Bellman en orden inverso y todas las rutas óptimas, para entender los empates y la reconstrucción de decisiones. |

---

## 4. Requisitos funcionales

### 4.1 Módulo de Programación Lineal 2D

| ID | Requisito | Criterio de aceptación |
| :--- | :--- | :--- |
| **RF-01** | Configurar el modelo 2D | Permite definir nombre, `Maximizar`/`Minimizar` y coeficientes $[c_1, c_2]$. |
| **RF-02** | Definir signos de variable | Permite elegir $\ge 0$, $\le 0$ o libre para $x_1$ y $x_2$. |
| **RF-03** | Gestionar restricciones | Permite agregar y eliminar restricciones, manteniendo al menos una. Cada una tiene etiqueta, $[a_1, a_2]$, operador y lado derecho $b$. |
| **RF-04** | Vista previa LaTeX en vivo | Muestra el modelo completo formateado mientras el modelo sea válido. |
| **RF-05** | Resolver por Método Gráfico | Calcula rectas frontera, intersecciones $2 \times 2$, factibilidad, vértices y valor óptimo. |
| **RF-06** | Analizar acotación | Calcula direcciones de recesión y distingue región abierta con óptimo finito de problema no acotado. |
| **RF-07** | Detectar casos especiales | Reporta `OPTIMAL`, `MULTIPLE_OPTIMA`, `UNBOUNDED`, `INFEASIBLE` y degeneración. |
| **RF-08** | Graficar en Plotly | Dibuja bounding box dinámico, región factible (polígono, segmento o punto), rectas, candidatos, vértices, isovalor $Z^*$ y dirección de mejora ilimitada. |
| **RF-09** | Explicar paso a paso | Genera cinco `GraphicalStep`: rectas, intersecciones, factibilidad, acotación/evaluación y conclusión. |
| **RF-10** | Tabla de vértices | Muestra todos los candidatos con rectas de origen, coordenadas, factibilidad, $Z$ y estado. |
| **RF-11** | Resumen final | Presenta el estado, el punto óptimo, $Z^*$, advertencias y evaluación matemática de los vértices. |

### 4.2 Módulo del Problema de la Diligencia

| ID | Requisito | Criterio de aceptación |
| :--- | :--- | :--- |
| **RF-12** | Definir etapas | Permite construir niveles con origen y destino únicos, y agregar o quitar etapas intermedias. |
| **RF-13** | Definir transiciones | Muestra una matriz de costos por etapa; una celda vacía indica que no existe conexión directa. |
| **RF-14** | Validar la red | Rechaza niveles vacíos, estados duplicados, origen/destino múltiples, transiciones entre niveles no consecutivos, aristas duplicadas y costos no finitos. |
| **RF-15** | Vista previa de Bellman | Muestra la ecuación recursiva, la condición terminal y un resumen de etapas, estados y transiciones. |
| **RF-16** | Resolver PD hacia atrás | Evalúa Bellman desde $t = N$ hasta $t = 1$ con $f_{N+1}^*(\text{destino}) = 0$, para minimización o maximización. |
| **RF-17** | Registrar tablas inversas | Genera una `StageDPTable` por etapa, con filas por estado, candidatos evaluados, valor óptimo y decisión óptima. |
| **RF-18** | Detectar empates y multi-ruta | Registra todas las decisiones óptimas dentro de `EPSILON` y reconstruye todas las rutas origen $\to$ destino. |
| **RF-19** | Graficar la red | Dibuja nodos por nivel, costos en aristas, valores $f_t^*(s_t)$, rutas óptimas resaltadas y estados sin ruta. |
| **RF-20** | Reconstruir rutas | Muestra cada ruta óptima con el costo acumulado etapa por etapa y el desglose LaTeX. |

### 4.3 Requisitos transversales

| ID | Requisito | Criterio de aceptación |
| :--- | :--- | :--- |
| **RF-21** | Catálogo de presets | Incluye nueve casos 2D y cuatro casos de Diligencia, cargables desde la barra lateral. |
| **RF-22** | Formato de salida | Permite alternar decimales (1 a 6) y fracciones exactas en gráficas, tablas y LaTeX. |
| **RF-23** | Mostrar intersecciones infactibles | En 2D, permite mostrar u ocultar los candidatos infactibles en la gráfica. |
| **RF-24** | Avisar resultados obsoletos | Si el modelo cambia después de resolver, la UI advierte que debe volver a ejecutar el solver. |
| **RF-25** | Mensajes de error pedagógicos | Los errores de validación muestran un mensaje técnico y una sugerencia (`user_hint`). |

---

## 5. Requisitos no funcionales

| ID | Requisito |
| :--- | :--- |
| **RNF-01** | **Cero solvers externos:** prohibido importar `scipy.optimize`, `pulp`, `ortools` y `cvxpy`. |
| **RNF-02** | **Desacoplamiento:** `src/domain/` y `src/solvers/` no importan Streamlit, Plotly, matplotlib, pandas ni módulos de UI/visualización. |
| **RNF-03** | **Precisión numérica:** todas las comparaciones de flotantes usan `EPSILON = 1e-9` y utilidades de `src/utils/numeric.py`. |
| **RNF-04** | **Rendimiento interactivo:** los algoritmos son polinomiales y están pensados para problemas docentes de hasta decenas de restricciones y redes de tamaño moderado. |
| **RNF-05** | **Reproducibilidad:** no hay aleatoriedad; los mismos datos producen los mismos resultados y el mismo orden de tablas. |
| **RNF-06** | **Trazabilidad:** cada resultado conserva pasos, candidatos, tablas y advertencias intermedias. |
| **RNF-07** | **Tipado:** Python 3.11+ con anotaciones estáticas y modelos Pydantic v2. |
| **RNF-08** | **Idioma:** nombres de código en inglés; textos de interfaz, docstrings pedagógicos y documentación en español. |
| **RNF-09** | **Mantenibilidad:** dominio, solvers, visualización y UI separados en carpetas con dependencias unidireccionales. |
| **RNF-10** | **Pruebas:** suite de pytest con pruebas de dominio, numéricas, de solvers, de presets, de visualización y de UI. |

---

## 6. Reglas de validación

### 6.1 Modelo 2D (`LPProblem`)

| Regla | Comportamiento |
| :--- | :--- |
| Exactamente dos variables | `InvalidProblemError` si hay 1 o 3+. |
| Nombres de variable únicos | `InvalidProblemError` si se repiten. |
| Índice de variable consistente | `InvalidProblemError` si `index` no coincide con la posición. |
| Exactamente dos coeficientes objetivo | `InvalidProblemError` si la longitud no es 2. |
| Coeficientes objetivo finitos | `InvalidProblemError` si hay `NaN` o `Inf`. |
| Al menos una restricción | Pydantic rechaza lista vacía. |
| Exactamente dos coeficientes por restricción | `ValueError` si la longitud no es 2. |
| Coeficientes y RHS finitos | `ValueError` si hay `NaN` o `Inf`. |
| Restricción trivial | `0x_1 + 0x_2 \le 0` es válida y no genera recta; `0x_1 + 0x_2 \ge b` con $b > 0$ produce infactibilidad. |

### 6.2 Red de la Diligencia (`StagecoachProblem`)

| Regla | Comportamiento |
| :--- | :--- |
| Al menos dos niveles | `InvalidProblemError` si hay menos de 2. |
| Niveles no vacíos | `InvalidProblemError` si algún nivel no tiene estados. |
| Estados no vacíos y únicos | `InvalidProblemError` si hay nombres vacíos o duplicados. |
| Origen único | `InvalidProblemError` si el primer nivel no tiene exactamente un estado. |
| Destino único | `InvalidProblemError` si el último nivel no tiene exactamente un estado. |
| Transiciones a estados existentes | `InvalidProblemError` si referencia un estado inexistente. |
| Transiciones entre niveles consecutivos | `InvalidProblemError` si salta un nivel o va hacia atrás. |
| Sin aristas duplicadas | `InvalidProblemError` si se repite `(from_state, to_state)`. |
| Costos finitos | `ValueError` si hay `NaN` o `Inf`. |
| Red sin transiciones | Es un modelo válido, pero el resultado será `INFEASIBLE` si no hay ruta. |

---

## 7. Entradas y salidas

### 7.1 Entradas 2D

- `name`, `objective_type`, `objective_coefficients`.
- Dos `Variable` con `name`, `index` y `sign`.
- Lista de `Constraint` con `name`, `coefficients`, `sense` y `rhs`.

### 7.2 Salidas 2D (`SolverResult`)

| Campo | Descripción |
| :--- | :--- |
| `status` | `OPTIMAL`, `MULTIPLE_OPTIMA`, `UNBOUNDED` o `INFEASIBLE`. |
| `objective_value` | $Z^*$ o `None` si no existe. |
| `optimal_point` | Diccionario `{nombre_variable: valor}`. |
| `optimal_vertices` | Vértices que alcanzan el óptimo. |
| `feasible_vertices` | Vértices factibles ordenados. |
| `all_candidates` | Todos los candidatos evaluados, factibles e infactibles. |
| `boundary_lines` | Rectas frontera de restricciones y signos. |
| `is_region_bounded` | Si la región factible es acotada. |
| `recession_directions` | Direcciones de recesión factibles. |
| `is_degenerate` | Si hay un vértice con 3+ rectas activas. |
| `steps` | Cinco pasos pedagógicos. |
| `warnings` | Advertencias de casos especiales. |
| `message` | Conclusión legible en español. |

### 7.3 Entradas de la Diligencia

- `name`, `objective_type`.
- `stages`: lista de listas de nombres de estado.
- `transitions`: lista de `StageTransition(from_state, to_state, cost)`.

### 7.4 Salidas de la Diligencia (`StagecoachResult`)

| Campo | Descripción |
| :--- | :--- |
| `status` | `OPTIMAL`, `MULTIPLE_OPTIMA` o `INFEASIBLE`. |
| `objective_type` | Minimización o maximización. |
| `optimal_value` | $f_1^*(\text{origen})$ o `None`. |
| `optimal_paths` | Todas las rutas óptimas reconstruidas. |
| `stage_tables` | Tablas en orden inverso $t = N, \dots, 1$. |
| `state_values` | Valor óptimo por estado (`None` si es inalcanzable). |
| `has_alternative_routes` | Si hay más de una ruta óptima. |
| `warnings` | Empates y estados sin ruta. |
| `message` | Conclusión legible en español. |

---

## 8. Criterios de aceptación globales

1. **Resolución correcta:** los presets documentados producen el estado y el valor esperado en `docs/casos_de_prueba.md`.
2. **Trazabilidad:** cada ejecución 2D genera exactamente cinco pasos; cada ejecución PD genera una tabla por etapa en orden inverso.
3. **Casos especiales:** óptimo único, múltiples óptimos, no acotado, infactible y degeneración se detectan sin excepciones no controladas.
4. **Aislamiento:** la prueba AST confirma que dominio y solvers no importan capas prohibidas.
5. **Interfaz:** la aplicación Streamlit inicia sin excepciones, permite cargar presets, resolver y cambiar de módulo.
6. **Formato:** el modo fraccionario y el modo decimal producen representaciones coherentes en tablas y LaTeX.
7. **Validación:** los modelos inválidos muestran error y no permiten ejecutar el solver.
