# Métodos Matemáticos — PL 2D y PD Diligencia

Este documento describe los fundamentos matemáticos y la lógica de cálculo implementada en `GraphicalSolver` y `StagecoachSolver`. No se utilizan solvers externos: toda la geometría, el álgebra lineal $2 \times 2$ y la recursión de Bellman se implementan desde cero.

---

## 1. Programación Lineal en $\mathbb{R}^2$

### 1.1 Formulación

Un problema de Programación Lineal con dos variables de decisión se escribe como:

$$
\begin{aligned}
\text{Optimizar } Z &= c_1 x_1 + c_2 x_2 \\
\text{sujeto a } a_{i1} x_1 + a_{i2} x_2 &\le,\ \ge,\ = b_i, \quad i = 1, \dots, m \\
x_1 &\in \text{signo}_1 \\
x_2 &\in \text{signo}_2
\end{aligned}
$$

donde:

- `OptimizationType` es `MAXIMIZE` o `MINIMIZE`.
- `ConstraintSense` es `LEQ` ($\le$), `GEQ` ($\ge$) o `EQ` ($=$).
- `VariableSign` es `NON_NEGATIVE` ($x_j \ge 0$), `NON_POSITIVE` ($x_j \le 0$) o `FREE` ($x_j \in \mathbb{R}$).
- Los coeficientes y el lado derecho deben ser finitos (sin `NaN` ni `Inf`).

### 1.2 Rectas frontera

Cada restricción se convierte en una recta:

$$
a_{i1}x_1 + a_{i2}x_2 = b_i
$$

Las condiciones de signo también generan fronteras implícitas:

| Signo | Frontera | Condición de factibilidad |
| :--- | :--- | :--- |
| $x_j \ge 0$ | $x_j = 0$ | $x_j \ge 0$ |
| $x_j \le 0$ | $x_j = 0$ | $x_j \le 0$ |
| $x_j \in \mathbb{R}$ | Sin frontera | Ninguna |

En el solver, las fronteras de signo se etiquetan como `Eje <variable> = 0` y se marcan con `is_sign_boundary=True`.

### 1.3 Intersecciones $2 \times 2$

Para cada par de rectas no paralelas $p$ y $q$:

$$
\begin{cases}
a_{p1}x_1 + a_{p2}x_2 = b_p \\
a_{q1}x_1 + a_{q2}x_2 = b_q
\end{cases}
$$

El determinante es:

$$
\Delta = a_{p1}a_{q2} - a_{p2}a_{q1}
$$

Si $|\Delta|$ es mayor que la tolerancia escalada, el sistema tiene solución única:

$$
x_1 = \frac{b_p a_{q2} - a_{p2} b_q}{\Delta}, \qquad
x_2 = \frac{a_{p1} b_q - b_p a_{q1}}{\Delta}
$$

La implementación usa `numpy.linalg.det` y `numpy.linalg.solve` únicamente para este sistema de $2 \times 2$. Si $|\Delta| \approx 0$, las rectas son paralelas o coincidentes y no se genera un candidato.

Los puntos obtenidos se deduplican comparando ambas coordenadas con tolerancia relativa a su magnitud.

### 1.4 Factibilidad de un candidato

Un punto $(x_1, x_2)$ es factible si satisface todas las restricciones y todos los signos:

$$
a_{i1}x_1 + a_{i2}x_2 \le b_i + \varepsilon, \quad
a_{i1}x_1 + a_{i2}x_2 \ge b_i - \varepsilon, \quad
|a_{i1}x_1 + a_{i2}x_2 - b_i| \le \varepsilon
$$

para el sentido correspondiente. La tolerancia se escala con:

$$
\varepsilon_i = \text{EPSILON} \cdot \max\left(1,\ \|(a_{i1}, a_{i2})\|,\ |b_i|\right)
$$

con `EPSILON = 1e-9`. Los candidatos que incumplen alguna condición se conservan como `VertexEvaluation` infactibles, con la lista `violated_constraints`.

### 1.5 Ordenamiento de vértices

Si hay tres o más vértices factibles, se ordenan angularmente respecto a su centroide:

$$
\theta = \operatorname{atan2}(x_2 - \bar{x}_2,\ x_1 - \bar{x}_1)
$$

Esto permite construir el polígono factible en orden y dibujarlo correctamente. Con uno o dos vértices se ordenan por coordenadas.

### 1.6 Evaluación de la función objetivo

Para cada vértice factible $V_k$ se calcula:

$$
Z(V_k) = c_1 x_{1k} + c_2 x_{2k}
$$

El valor óptimo es el máximo o mínimo de esos valores, según el sentido de optimización. El solver conserva todos los vértices cuyo $Z$ coincide con el óptimo dentro de una tolerancia escalada:

$$
\varepsilon_Z = \text{EPSILON} \cdot \max(1,\ |c_1|,\ |c_2|,\ |Z^*|)
$$

### 1.7 Cono de recesión y acotación

Una dirección $\mathbf{d} = (d_1, d_2) \neq \mathbf{0}$ es una **dirección de recesión** si moverse en esa dirección no viola ninguna restricción:

$$
\begin{aligned}
a_{i1}d_1 + a_{i2}d_2 &\le 0 && \text{si la restricción es } \le \\
a_{i1}d_1 + a_{i2}d_2 &\ge 0 && \text{si la restricción es } \ge \\
a_{i1}d_1 + a_{i2}d_2 &= 0 && \text{si la restricción es } =
\end{aligned}
$$

El solver construye candidatos a partir de:

- Las direcciones de los ejes: $(1,0)$, $(0,1)$, $(-1,0)$, $(0,-1)$.
- La dirección de mejora del objetivo, normalizada.
- Las tangentes de cada recta frontera.
- Las normales interiores según el sentido de cada restricción.

Las direcciones válidas se normalizan, se deduplican y se ordenan por ángulo. Si el cono de recesión no contiene ninguna dirección, la región es **acotada** (`is_region_bounded=True`).

Una región puede ser geométricamente abierta y aun así tener un óptimo finito. Por eso el estado `UNBOUNDED` no se deduce solo de `is_region_bounded`, sino de la existencia de una dirección de recesión que mejore indefinidamente $Z$:

$$
\begin{cases}
c_1 d_1 + c_2 d_2 > 0 & \text{para maximización} \\
c_1 d_1 + c_2 d_2 < 0 & \text{para minimización}
\end{cases}
$$

### 1.8 Múltiples óptimos

Se detectan dos situaciones:

1. **Arista óptima:** dos o más vértices factibles comparten el mismo $Z^*$. Toda la combinación convexa entre ellos es óptima.
2. **Rayo óptimo:** existe una dirección de recesión paralela a la función objetivo, es decir:

$$
c_1 d_1 + c_2 d_2 \approx 0
$$

En ambos casos el estado es `MULTIPLE_OPTIMA` y `optimal_vertices` conserva los vértices óptimos detectados.

### 1.9 Degeneración

Un vértice es degenerado si tres o más rectas frontera **distintas** pasan por él. La implementación:

- Normaliza cada recta a un vector unitario canónico para distinguir duplicados.
- Cuenta cuántas rectas distintas están activas en cada vértice factible.
- Marca `is_degenerate=True` si alguna cuenta es mayor o igual a 3.

La deduplicación de intersecciones garantiza que el vértice degenerado aparezca una sola vez en `feasible_vertices`.

### 1.10 Regiones sin vértices

Si la región factible no tiene vértices (por ejemplo, una franja entre rectas paralelas, una recta o un semiplano abierto), el solver busca un **punto testigo** factible:

1. Prueba el origen $(0,0)$.
2. Prueba la proyección ortogonal del origen sobre cada recta frontera.
3. Si encuentra un punto factible, lo usa para evaluar $Z$ y reporta una advertencia.

Esto permite resolver casos como una igualdad única que reduce la región a una recta, o dos igualdades que la reducen a un punto.

### 1.11 Casos especiales

| Caso | Estado | Comportamiento |
| :--- | :--- | :--- |
| Óptimo único | `OPTIMAL` | Un vértice (o punto testigo) con $Z^*$ estricto. |
| Múltiples óptimos | `MULTIPLE_OPTIMA` | Arista o rayo óptimo; se conservan todos los vértices óptimos. |
| No acotado | `UNBOUNDED` | Existe dirección de recesión que mejora $Z$ indefinidamente. |
| Infactible | `INFEASIBLE` | Ningún punto satisface todas las condiciones; región vacía. |
| Degenerado | `OPTIMAL` + `is_degenerate=True` | Tres o más rectas activas en un vértice factible. |
| Región 1D | `OPTIMAL` / `MULTIPLE_OPTIMA` | Segmento factible; se grafica como segmento. |
| Región 0D | `OPTIMAL` | Punto único; se grafica como punto. |

---

## 2. Problema de la Diligencia por Programación Dinámica

### 2.1 Definición de la red

El problema se modela como una red estratificada:

- Niveles ordenados $0, 1, \dots, N$.
- Nivel $0$: un único estado origen.
- Nivel $N$: un único estado destino.
- Cada transición conecta un estado del nivel $t-1$ con uno del nivel $t$.
- Cada transición tiene un costo o beneficio inmediato $c(s_t, x_t)$.

En el código, `stages` contiene las listas de estados por nivel y `transitions` contiene aristas dirigidas `(from_state, to_state, cost)`.

### 2.2 Etapas y decisiones

Para una etapa de decisión $t \in \{1, \dots, N\}$:

- $s_t$: estado actual, perteneciente al nivel $t-1$.
- $x_t$: estado destino candidato, perteneciente al nivel $t$.
- $c(s_t, x_t)$: costo o beneficio inmediato de la transición.
- $f_t(s_t)$: valor óptimo acumulado desde $s_t$ hasta el destino.

### 2.3 Ecuación recursiva de Bellman

La condición terminal es:

$$
f_{N+1}^*(\text{destino}) = 0
$$

Para $t = N, N-1, \dots, 1$:

$$
f_t(s_t) =
\begin{cases}
\displaystyle \min_{x_t}\left\{ c(s_t, x_t) + f_{t+1}^*(x_t) \right\} & \text{minimización} \\[6pt]
\displaystyle \max_{x_t}\left\{ c(s_t, x_t) + f_{t+1}^*(x_t) \right\} & \text{maximización}
\end{cases}
$$

Solo se consideran transiciones existentes desde $s_t$. Si un estado $x_t$ no tiene ruta hasta el destino, su valor $f_{t+1}^*(x_t)$ es `None` y la transición se marca como inalcanzable.

### 2.4 Algoritmo hacia atrás

1. Construir el mapa de adyacencia `{from_state: {to_state: cost}}`.
2. Inicializar `f_next = {destino: 0.0}`.
3. Para $t = N$ hasta $1$:
   - Tomar los estados de entrada del nivel $t-1$.
   - Tomar los estados de decisión del nivel $t$.
   - Para cada estado $s_t$, evaluar cada transición saliente:
     $$
     \text{total} = c(s_t, x_t) + f_{t+1}^*(x_t)
     $$
   - Seleccionar el mínimo o máximo según el objetivo.
   - Registrar todos los candidatos, el valor óptimo y las decisiones óptimas.
   - Detectar empates si más de una decisión alcanza el valor óptimo.
4. Guardar la tabla de la etapa y actualizar `f_next = f_curr`.
5. Reconstruir las rutas óptimas desde el origen.

Las tablas se almacenan en orden inverso: `[Etapa N, Etapa N-1, ..., Etapa 1]`.

### 2.5 Empates y tolerancia

Dos decisiones son equivalentes si sus valores totales difieren dentro de:

$$
\varepsilon = \text{EPSILON} \cdot \max\left(1,\ |f_t^*|,\ \max_k |\text{total}_k|\right)
$$

Si hay más de una decisión óptima, `StateDPDecision.has_tie=True`, `optimal_decisions` contiene todas y se agrega una advertencia. Esto permite reportar rutas alternativas sin depender de una igualdad exacta de flotantes.

### 2.6 Estados inalcanzables

Un estado es inalcanzable si no tiene ninguna transición saliente hacia un estado con valor finito. En ese caso:

- `f_t(s_t) = None`.
- `is_reachable_to_target = False`.
- Se registra una advertencia con el estado.
- Si el origen queda inalcanzable, el resultado global es `INFEASIBLE`.

Una red puede ser globalmente factible aunque tenga ramas muertas: basta con que el origen tenga al menos una ruta válida hasta el destino.

### 2.7 Reconstrucción de rutas óptimas

El solver guarda:

```text
optimal_decisions_map[s_t] = [x_t^*(s_t), ...]
```

Luego ejecuta un DFS desde el estado inicial:

1. Si el estado actual es el destino, se registra la ruta construida.
2. Si no, se recorre cada decisión óptima registrada.
3. Se evitan ciclos comprobando que el siguiente estado no esté ya en la ruta.

El resultado es la lista completa de rutas óptimas origen $\to$ destino. Si hay más de una, el estado global es `MULTIPLE_OPTIMA` y `has_alternative_routes=True`.

### 2.8 Ejemplo clásico (Hillier & Lieberman)

Niveles:

```text
[A] → [B, C, D] → [E, F, G] → [H, I] → [J]
```

Valores óptimos calculados hacia atrás:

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

Rutas óptimas:

```text
A → C → E → H → J   (4 + 3 + 1 + 3 = 11)
A → D → E → H → J   (3 + 4 + 1 + 3 = 11)
A → D → F → I → J   (3 + 1 + 3 + 4 = 11)
```

Empates detectados:

- Etapa 2, estado B: decisiones E y F.
- Etapa 2, estado D: decisiones E y F.
- Etapa 1, estado A: decisiones C y D.

### 2.9 Complejidad

Para $N$ etapas, $|S|$ estados por etapa y $|X|$ transiciones salientes por estado:

- Tiempo de Bellman: $O(N \cdot |S| \cdot |X|)$, equivalente a $O(V + E)$ sobre la red.
- Espacio: $O(V + E)$ para las tablas, los valores por estado y el mapa de decisiones.
- La reconstrucción de rutas agrega el costo de enumerar cada ruta óptima.

---

## 3. Precisión y representación

- Cálculo interno: `float` de doble precisión.
- Comparaciones: `EPSILON = 1e-9` con escalado por magnitud.
- Visualización: decimales configurables (1 a 6) o fracciones exactas mediante `fractions.Fraction.limit_denominator`.
- Normalización: valores dentro de `EPSILON` se muestran como `0`, evitando `-0.0`.

La separación entre cálculo y formato permite que los mismos resultados se muestren como `0.4` o `2/5` sin alterar el algoritmo.
