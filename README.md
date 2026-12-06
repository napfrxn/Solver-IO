# IO Educational Solver — PL 2D & PD Diligencia

Aplicación educativa en Python para resolver y explicar, paso a paso y en LaTeX, dos paradigmas clásicos de Investigación de Operaciones:

- **Programación Lineal en $\mathbb{R}^2$** mediante el Método Gráfico.
- **Problema de la Diligencia** mediante Programación Dinámica clásica hacia atrás.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31%2B-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-5.18%2B-3F4F75?logo=plotly&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)

---

## Tabla de contenidos

- [¿Qué es?](#qué-es)
- [Módulos](#módulos)
- [Características principales](#características-principales)
- [Inicio rápido](#inicio-rápido)
- [Uso de la interfaz](#uso-de-la-interfaz)
- [Uso como biblioteca](#uso-como-biblioteca)
- [Presets incluidos](#presets-incluidos)
- [Arquitectura](#arquitectura)
- [Fundamento matemático](#fundamento-matemático)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Pruebas](#pruebas)
- [Documentación](#documentación)
- [Convenciones de desarrollo](#convenciones-de-desarrollo)
- [Limitaciones](#limitaciones)

---

## ¿Qué es?

`Solver-IO` es un laboratorio educativo, no un solver industrial. Su objetivo es mostrar **cómo se llega** al resultado:

- Convierte restricciones en rectas frontera.
- Calcula intersecciones $2 \times 2$ y evalúa factibilidad.
- Construye la tabla de vértices y detecta casos especiales.
- Aplica la ecuación de Bellman etapa por etapa, desde el destino hasta el origen.
- Reconstruye todas las rutas óptimas cuando hay empates.
- Presenta cada cálculo en LaTeX, con soporte de decimales o fracciones exactas.

Todo el cálculo se implementa desde cero. No se usan `scipy.optimize`, `pulp`, `ortools`, `cvxpy` ni bibliotecas equivalentes.

---

## Módulos

| Módulo | Motor | Qué resuelve |
| :--- | :--- | :--- |
| **Método Gráfico (PL 2D)** | `GraphicalSolver` | Problemas lineales con exactamente dos variables, restricciones `<=`, `>=`, `=` y signos de variable. |
| **Problema de la Diligencia (PD)** | `StagecoachSolver` | Redes estratificadas por etapas, con costos/beneficios y reconstrucción de rutas óptimas. |

Ambos motores son independientes de Streamlit y Plotly: se pueden usar directamente en scripts, notebooks o pruebas.

---

## Características principales

### Programación Lineal 2D

- Restricciones `<=`, `>=`, `=`, incluyendo lados derechos negativos.
- Signos de variable: $x_j \ge 0$, $x_j \le 0$ o $x_j \in \mathbb{R}$.
- Rectas frontera para restricciones y ejes de signo.
- Intersecciones $2 \times 2$ con `numpy.linalg`, deduplicadas con tolerancia.
- Factibilidad, ordenamiento angular de vértices y evaluación de $Z$.
- Detección de:
  - Óptimo único.
  - Múltiples óptimos (arista o rayo).
  - Problema no acotado.
  - Región factible vacía.
  - Degeneración (3+ rectas activas en un vértice).
- Gráfica Plotly con región factible 2D, segmento 1D o punto 0D.
- Isovalor $Z^*$, estrella del óptimo y dirección de mejora ilimitada.

### Problema de la Diligencia

- Red estratificada con origen y destino únicos.
- Minimización de costo total o maximización de beneficio acumulado.
- Ecuación de Bellman evaluada desde $t = N$ hasta $t = 1$.
- Tablas inversas con evaluación candidato por candidato.
- Detección de empates dentro de `EPSILON`.
- Reconstrucción de **todas** las rutas óptimas origen $\to$ destino.
- Identificación de estados sin ruta al destino.
- Grafo Plotly con costos, valores $f_t^*(s_t)$ y rutas resaltadas.

### Transversales

- Modelos inmutables con **Pydantic v2** (`frozen=True`).
- Precisión numérica centralizada con `EPSILON = 1e-9`.
- Formato decimal configurable o fracciones exactas.
- Nueve presets 2D y cuatro presets de Diligencia.
- Explicaciones pedagógicas en español y fórmulas en LaTeX.
- Suite de 40 funciones de prueba, incluyendo `AppTest` de Streamlit y una prueba AST de aislamiento arquitectónico.

---

## Inicio rápido

### Requisitos

- Python **3.11+**
- `pip`

### Instalación

```bash
git clone <url-del-repositorio>
cd Solver-IO

python -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

Dependencias principales:

```text
numpy>=1.26.0
pandas>=2.1.0
pydantic>=2.5.0
plotly>=5.18.0
matplotlib>=3.8.0
streamlit>=1.31.0
pytest>=8.0.0
pytest-cov>=4.1.0
```

### Ejecutar la aplicación

```bash
streamlit run src/ui/app.py
```

La app se abre en el navegador. Selecciona el módulo en la barra lateral, carga un preset o edita el modelo y presiona el botón de resolución.

> Ejecuta los comandos desde la raíz del repositorio. Los imports usan el paquete `src.*`.

---

## Uso de la interfaz

### Método Gráfico (PL 2D)

1. Define nombre, objetivo y coeficientes $c_1, c_2$.
2. Elige el signo de $x_1$ y $x_2$.
3. Edita las restricciones: etiqueta, coeficientes, operador y lado derecho.
4. Revisa la vista previa LaTeX en vivo.
5. Presiona **🚀 Resolver Gráficamente**.
6. Explora las pestañas:
   - **📊 Gráfica 2D y Vértices**
   - **📝 Solución Paso a Paso**
   - **✅ Resumen y Conclusión**

### Problema de la Diligencia

1. Define los niveles como listas de estados separadas por comas.
2. Agrega o elimina etapas intermedias.
3. Completa la matriz de costos por etapa; deja una celda vacía si no hay conexión.
4. Revisa la formulación de Bellman en vivo.
5. Presiona **🚀 Resolver por Programación Dinámica (Hacia Atrás)**.
6. Explora las pestañas:
   - **🗺️ Red de Etapas y Ruta(s) Óptima(s)**
   - **📊 Tablas PD Hacia Atrás (Etapa N → 1)**
   - **🧭 Reconstrucción de Ruta(s)**

En la barra lateral puedes alternar entre decimales y fracciones exactas, y mostrar u ocultar las intersecciones infactibles en el módulo 2D.

---

## Uso como biblioteca

### Programación Lineal 2D

```python
from src.domain.enums import ConstraintSense, OptimizationType
from src.domain.models import Constraint, LPProblem
from src.solvers.graphical_solver import GraphicalSolver

problem = LPProblem(
    name="Wyndor Glass",
    objective_type=OptimizationType.MAXIMIZE,
    objective_coefficients=[3.0, 5.0],
    constraints=[
        Constraint(
            name="R1",
            coefficients=[1.0, 0.0],
            sense=ConstraintSense.LEQ,
            rhs=4.0,
        ),
        Constraint(
            name="R2",
            coefficients=[0.0, 2.0],
            sense=ConstraintSense.LEQ,
            rhs=12.0,
        ),
        Constraint(
            name="R3",
            coefficients=[3.0, 2.0],
            sense=ConstraintSense.LEQ,
            rhs=18.0,
        ),
    ],
)

result = GraphicalSolver().solve(problem)

print(result.status)              # SolutionStatus.OPTIMAL
print(result.optimal_point)       # {'x1': 2.0, 'x2': 6.0}
print(result.objective_value)     # 36.0
print(len(result.steps))          # 5
```

Para graficar:

```python
from src.visualization.plotter_2d import plot_graphical_2d

fig = plot_graphical_2d(problem, result)
fig.show()
```

### Problema de la Diligencia

```python
from src.domain.enums import OptimizationType
from src.domain.stagecoach import StagecoachProblem, StageTransition
from src.solvers.stagecoach_solver import StagecoachSolver

problem = StagecoachProblem(
    name="Red Logística",
    objective_type=OptimizationType.MINIMIZE,
    stages=[
        ["S"],
        ["P1", "P2"],
        ["Q1", "Q2"],
        ["T"],
    ],
    transitions=[
        StageTransition(from_state="S", to_state="P1", cost=5.5),
        StageTransition(from_state="S", to_state="P2", cost=3.0),
        StageTransition(from_state="P1", to_state="Q1", cost=2.5),
        StageTransition(from_state="P1", to_state="Q2", cost=4.0),
        StageTransition(from_state="P2", to_state="Q1", cost=4.5),
        StageTransition(from_state="P2", to_state="Q2", cost=6.0),
        StageTransition(from_state="Q1", to_state="T", cost=3.0),
        StageTransition(from_state="Q2", to_state="T", cost=2.0),
    ],
)

result = StagecoachSolver().solve(problem)

print(result.status)          # SolutionStatus.OPTIMAL
print(result.optimal_value)   # 10.5
print(result.optimal_paths)   # [['S', 'P2', 'Q1', 'T']]
print(len(result.stage_tables))  # 3 tablas, en orden inverso
```

Para graficar la red:

```python
from src.visualization.stagecoach_plotter import plot_stagecoach_network

fig = plot_stagecoach_network(problem, result)
fig.show()
```

---

## Presets incluidos

### Casos 2D

| # | Caso | Resultado esperado |
| :--- | :--- | :--- |
| 1 | Maximización Estándar (Wyndor Glass) | `OPTIMAL`, $Z^* = 36$, $(2, 6)$ |
| 2 | Minimización con $\ge$ (Región Abierta) | `OPTIMAL`, $Z^* = 4.8$, $(12, 0)$ |
| 3 | Restricción de Igualdad (Región 1D) | `OPTIMAL`, $Z^* = 12$, $(0, 4)$ |
| 4 | Problema Mixto (`=`, `>=`, `<=`) | `OPTIMAL`, $Z^* = 3.4$, $(2/5, 9/5)$ |
| 5 | Variable Libre y No Positiva ($b < 0$) | `OPTIMAL`, $Z^* = 11$, $(4, -1)$ |
| 6 | Múltiples Soluciones Óptimas | `MULTIPLE_OPTIMA`, $Z^* = 36$, arista $(2,6)$–$(4,3)$ |
| 7 | Solución No Acotada | `UNBOUNDED` |
| 8 | Región Factible Vacía | `INFEASIBLE` |
| 9 | Vértice Degenerado | `OPTIMAL`, $Z^* = 10$, $(2, 2)$, degenerado |

### Casos de la Diligencia

| # | Caso | Resultado esperado |
| :--- | :--- | :--- |
| 1 | Diligencia Clásico (Hillier & Lieberman) | `MULTIPLE_OPTIMA`, valor 11, 3 rutas óptimas |
| 2 | Red Logística (Ruta Única) | `OPTIMAL`, valor 10.5, `S → P2 → Q1 → T` |
| 3 | Maximización de Beneficio Acumulado | `OPTIMAL`, valor 19, `O → N2 → M2 → D` |
| 4 | Red Desconectada | `INFEASIBLE` |

El detalle matemático y las verificaciones adicionales están en [`docs/casos_de_prueba.md`](docs/casos_de_prueba.md).

---

## Arquitectura

El proyecto sigue una arquitectura en capas con dependencias unidireccionales:

```text
src/ui  ──►  src/visualization  ──►  src/solvers  ──►  src/domain  ──►  src/utils
```

- **`src/domain`**: modelos Pydantic, enums y excepciones.
- **`src/solvers`**: `GraphicalSolver` y `StagecoachSolver`.
- **`src/visualization`**: Plotly, pandas y formateadores LaTeX.
- **`src/ui`**: Streamlit, formularios, estado de sesión y componentes.
- **`src/utils`**: tolerancias numéricas y fracciones exactas.
- **`examples`**: presets de ambos módulos.

Reglas clave:

- `src/domain/` y `src/solvers/` no importan Streamlit, Plotly, pandas, matplotlib ni módulos de UI.
- Los modelos y resultados son inmutables (`frozen=True`).
- Los errores de dominio incluyen un `user_hint` pedagógico.
- El cálculo nunca depende del formato de presentación.

El diagrama completo, las ADRs y las reglas de dependencia están en [`docs/arquitectura.md`](docs/arquitectura.md).

---

## Fundamento matemático

### Método Gráfico 2D

1. Convertir cada restricción en una recta frontera.
2. Agregar las fronteras de signo ($x_j = 0$).
3. Calcular las intersecciones $2 \times 2$.
4. Filtrar los puntos factibles.
5. Evaluar $Z$ en los vértices.
6. Analizar el cono de recesión para determinar acotación.
7. Detectar múltiples óptimos y degeneración.

### Programación Dinámica — Diligencia

Condición terminal:

$$
f_{N+1}^*(\text{destino}) = 0
$$

Ecuación de Bellman para $t = N, \dots, 1$:

$$
f_t(s_t) =
\begin{cases}
\displaystyle \min_{x_t}\left\{ c(s_t, x_t) + f_{t+1}^*(x_t) \right\} & \text{minimización} \\[6pt]
\displaystyle \max_{x_t}\left\{ c(s_t, x_t) + f_{t+1}^*(x_t) \right\} & \text{maximización}
\end{cases}
$$

Las decisiones óptimas empatadas se conservan y luego se reconstruyen todas las rutas mediante DFS.

El desarrollo completo está en [`docs/metodos_matematicos.md`](docs/metodos_matematicos.md).

---

## Estructura del proyecto

```text
Solver-IO/
├── src/
│   ├── domain/            # Modelos, enums y excepciones
│   ├── solvers/           # Motores de resolución
│   ├── visualization/     # Plotly, pandas y LaTeX
│   ├── ui/                # Streamlit y componentes
│   └── utils/             # Tolerancias y fracciones
├── examples/              # Presets 2D y de Diligencia
├── tests/                 # Suite pytest
├── docs/                  # Documentación técnica
├── requirements.txt
├── pytest.ini
└── README.md
```

---

## Pruebas

```bash
# Toda la suite
pytest

# Con cobertura
pytest --cov=src --cov-report=term-missing
```

La suite cubre:

- Validaciones de dominio y modelos Pydantic.
- Utilidades numéricas y fracciones.
- Los nueve presets 2D y sus casos especiales.
- Los cuatro presets de Diligencia.
- Empates, rutas alternativas y estados sin ruta.
- Formateadores LaTeX y DataFrames.
- Gráficas Plotly.
- Ejecución de la app Streamlit con `AppTest`.
- Aislamiento arquitectónico mediante análisis AST.

Archivos:

```text
tests/test_models.py
tests/test_numeric.py
tests/test_graphical.py
tests/test_stagecoach.py
tests/test_presets.py
```

---

## Documentación

| Documento | Contenido |
| :--- | :--- |
| [`docs/arquitectura.md`](docs/arquitectura.md) | Capas, módulos, flujos, reglas de dependencia y ADRs. |
| [`docs/especificacion_funcional.md`](docs/especificacion_funcional.md) | Historias de usuario, requisitos, validaciones y criterios de aceptación. |
| [`docs/metodos_matematicos.md`](docs/metodos_matematicos.md) | Desarrollo del Método Gráfico y de la ecuación de Bellman. |
| [`docs/casos_de_prueba.md`](docs/casos_de_prueba.md) | Presets, resultados esperados y mapeo con la suite. |
| [`docs/diseño_ui.md`](docs/diseño_ui.md) | Flujo de Streamlit, componentes, estado de sesión y convenciones visuales. |

---

## Convenciones de desarrollo

- **Código en inglés:** archivos, clases, funciones, variables y tipos.
- **Interfaz y documentación en español:** textos pedagógicos, mensajes y explicaciones.
- **Sin solvers externos:** prohibido `scipy.optimize`, `pulp`, `ortools` y `cvxpy`.
- **Sin acoplamiento de UI en dominio/solvers:** la prueba AST lo verifica.
- **Tolerancia numérica:** nunca comparar flotantes con `== 0`; usar `EPSILON` y `src/utils/numeric.py`.
- **Modelos inmutables:** Pydantic v2 con `ConfigDict(frozen=True)`.
- **Trazabilidad:** registrar pasos y tablas intermedias, no solo el resultado final.

Antes de cambiar el dominio o un solver, revisa la documentación de arquitectura y actualiza las pruebas correspondientes.

---

## Limitaciones

- Solo se admiten **dos variables de decisión** en el módulo 2D.
- No se implementan programación entera, no lineal, dualidad ni análisis de sensibilidad.
- El estado de la UI vive en `st.session_state`; al recargar la página se pierde.
- No hay persistencia, autenticación ni historial de ejecuciones.
- La exportación de gráficas depende de la barra de herramientas de Plotly.
- El proyecto está pensado para problemas docentes de tamaño moderado, no para producción a gran escala.
