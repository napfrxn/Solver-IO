# Diseño de Interfaz — IO Educational Solver

## 1. Objetivo

La interfaz Streamlit permite construir, validar, resolver y explicar los dos módulos del sistema sin escribir código. Está organizada en tres zonas:

1. **Barra lateral:** selección de módulo, catálogo de presets y formato de salida.
2. **Zona principal:** formulario del modelo y botón de resolución.
3. **Pestañas de resultados:** visualización, explicación paso a paso y resumen/reconstrucción.

La app se ejecuta con:

```bash
streamlit run src/ui/app.py
```

Configuración de página:

```python
st.set_page_config(
    page_title="IO Educational Solver (PL 2D & PD)",
    page_icon="📐",
    layout="wide",
)
```

---

## 2. Estructura general

```text
┌──────────────────────────────┬─────────────────────────────────────────────┐
│ BARRA LATERAL                │ ZONA PRINCIPAL                              │
│                              │                                             │
│ • Módulo de Optimización     │ Título del módulo seleccionado              │
│   ○ Método Gráfico (PL 2D)   │ Descripción breve                           │
│   ○ Diligencia (PD)          │                                             │
│                              │ ┌─────────────────────────────────────────┐ │
│ • Configuración y Ejemplos   │ │ Formulario editable                     │ │
│   Selector de preset         │ │ - Modelo 2D o red por etapas            │ │
│   Botón de carga             │ │ - Vista previa LaTeX en vivo            │ │
│                              │ │ - Botón de resolución                   │ │
│ • Formato de Salida          │ └─────────────────────────────────────────┘ │
│   Fracciones exactas         │                                             │
│   Decimales (1-6)            │ ┌─────────────────────────────────────────┐ │
│   Mostrar infactibles (2D)   │ │ Pestañas de resultados                  │ │
│                              │ │ - Gráfica / Red                         │ │
│                              │ │ - Pasos / Tablas DP                     │ │
│                              │ │ - Resumen / Reconstrucción              │ │
│                              │ └─────────────────────────────────────────┘ │
└──────────────────────────────┴─────────────────────────────────────────────┘
```

---

## 3. Barra lateral

### 3.1 Selector de módulo

`st.radio` con dos opciones:

- `Método Gráfico (PL 2D)`
- `Problema de la Diligencia (PD Hacia Atrás)`

El valor se guarda en `st.session_state["active_module"]`. Al cambiar de módulo, Streamlit vuelve a ejecutar la app y renderiza el flujo correspondiente.

### 3.2 Configuración y ejemplos

| Módulo | Selector | Botón |
| :--- | :--- | :--- |
| 2D | `Problemas de Ejemplo (2D)` | `📥 Cargar Preset Seleccionado` |
| Diligencia | `Ejemplos de la Diligencia (PD)` | `📥 Cargar Ejemplo de Diligencia` |

Debajo del selector se muestra un `st.caption` con el resumen del preset. Al cargar un preset:

- Se reinician las claves de widgets con prefijo `wf_` o `sc_wf_`.
- Se incrementa `form_version` o `sc_form_version` para evitar que Streamlit reutilice valores antiguos.
- Se limpian `solver_result` / `sc_result` y `last_solved_problem` / `sc_last_problem`.
- Se fuerza `st.rerun()`.

### 3.3 Formato de salida

| Control | Clave | Comportamiento |
| :--- | :--- | :--- |
| `Mostrar fracciones exactas` | `use_fractions` | Alterna entre fracciones (`Fraction.limit_denominator`) y decimales. |
| `Decimales en modo flotante` | `decimals` | Rango 1-6. Se deshabilita cuando `use_fractions=True`. |
| `Mostrar intersecciones infactibles en la gráfica` | `show_infeasible` | Solo visible en el módulo 2D. Controla los candidatos grises de la gráfica. |

Valores iniciales: `use_fractions=False`, `decimals=4`, `show_infeasible=True`.

---

## 4. Flujo del módulo 2D

### 4.1 Formulario

El componente `render_problem_form()` muestra:

1. **Nombre del problema.**
2. **Objetivo:** `Maximizar (Max Z)` o `Minimizar (Min Z)`.
3. **Coeficientes** $c_1$ y $c_2$.
4. **Signos de $x_1$ y $x_2$:**
   - `≥ 0 (No negativa)`
   - `≤ 0 (No positiva)`
   - `∈ ℝ (Libre)`
5. **Tabla de restricciones** con columnas:
   - Etiqueta (`R1`, `R2`, …)
   - Coeficiente $a_1$
   - Coeficiente $a_2$
   - Operador (`<=`, `>=`, `=`)
   - Lado derecho $b$
   - Botón de eliminación
6. **Botón `➕ Añadir restricción`.** No se permite eliminar la última restricción.
7. **Vista previa matemática en vivo (LaTeX)** cuando el modelo es válido.
8. **Botón `🚀 Resolver Gráficamente`.** Se deshabilita si el modelo no valida.

Cada cambio en los campos reconstruye el `LPProblem` y actualiza la vista previa. Si el modelo es inválido, se muestra `st.error` con el mensaje y el `user_hint`.

### 4.2 Resultados

Al resolver, se guardan `last_solved_problem` y `solver_result`. Se muestran tres pestañas:

| Pestaña | Contenido |
| :--- | :--- |
| `📊 Gráfica 2D y Vértices` | Figura Plotly + tabla comparativa de candidatos con estilos por estado. |
| `📝 Solución Paso a Paso` | Cinco expanders, uno por `GraphicalStep`, con descripción, LaTeX y detalles. |
| `✅ Resumen y Conclusión` | Métricas de $x_1^*$, $x_2^*$, $Z^*$, mensajes de estado, advertencias y evaluación LaTeX de los vértices factibles. |

Si el modelo se edita después de resolver, aparece una advertencia: el resultado mostrado corresponde a la última ejecución y debe volver a resolverse.

### 4.3 Gráfica 2D

- **Bounding box dinámico** calculado con `compute_bounding_box`.
- **Región factible:**
  - Polígono sombreado si es 2D.
  - Segmento si es 1D.
  - Punto si es 0D.
- **Rectas frontera:** restricciones con colores de la paleta; fronteras de signo en gris punteado.
- **Candidatos infactibles:** marcadores `x` grises, opcionales.
- **Vértices factibles:** marcadores azules con etiqueta `V1`, `V2`, …
- **Isovalor $Z^*$:** recta roja discontinua.
- **Óptimo:** estrella amarilla.
- **Múltiples óptimos:** segmento naranja o rayo naranja.
- **No acotado:** flecha roja en la dirección de mejora.

### 4.4 Tabla de vértices

Columnas:

```text
Vértice | Rectas | Coordenada (x1, x2) | ¿Es Factible? | Evaluación Z | Estado
```

Estilos:

- `Óptimo`: fondo verde y negrita.
- `Factible`: fondo azul claro.
- `Infactible`: texto gris y lista de restricciones incumplidas.

---

## 5. Flujo del módulo de la Diligencia

### 5.1 Formulario

El componente `render_stagecoach_form()` muestra:

1. **Nombre del problema.**
2. **Criterio de optimización:**
   - `Minimizar costo total (Min)`
   - `Maximizar beneficio acumulado (Max)`
3. **Definición de niveles/etapas:** un campo de texto por nivel, con estados separados por comas.
   - `Origen (Nivel 1)`: no eliminable.
   - `Nivel intermedio k`: eliminable si hay más de dos niveles.
   - `Destino final (Nivel n)`: no eliminable.
4. **Botón `➕ Añadir etapa intermedia`.**
5. **Matriz de costos por etapa:** una pestaña por transición entre niveles consecutivos. Las celdas vacías (`—`) indican que no existe conexión directa.
6. **Vista previa de Bellman en vivo (LaTeX).**
7. **Botón `🚀 Resolver por Programación Dinámica (Hacia Atrás)`.** Se deshabilita si la red no valida.

### 5.2 Resultados

Se muestran tres pestañas:

| Pestaña | Contenido |
| :--- | :--- |
| `🗺️ Red de Etapas y Ruta(s) Óptima(s)` | Métricas de valor óptimo y número de rutas, figura Plotly de la red y desglose LaTeX de cada ruta. |
| `📊 Tablas PD Hacia Atrás (Etapa N → 1)` | Un expander por etapa con explicación, ecuación de Bellman, DataFrame tabular y evaluación LaTeX candidato por candidato. |
| `🧭 Reconstrucción de Ruta(s)` | Advertencias de empates/estados sin ruta y recorrido paso a paso con costo acumulado. |

Si la red se edita después de resolver, aparece una advertencia de resultado obsoleto.

### 5.3 Red Plotly

- **Nodos:** posición determinista por nivel; color:
  - Verde: nodo en alguna ruta óptima.
  - Azul: nodo alcanzable fuera de la ruta óptima.
  - Rojo: nodo sin ruta al destino.
- **Etiquetas:** nombre del estado y valor `f*=<valor>` debajo.
- **Aristas:** grises las alternativas; verdes y más gruesas las óptimas.
- **Costos:** etiquetas distribuidas a lo largo de cada arista.
- **Hover:** estado, rol (origen/destino/nivel), $f^*$ y decisión óptima.
- **Guías verticales:** líneas punteadas por nivel.
- **Título:** nombre del problema y estado global.

### 5.4 Tablas DP

Columnas generadas dinámicamente:

```text
Estado (s_t) | x_t candidato 1 | x_t candidato 2 | ... | f_t*(s_t) | x_t*(s_t)
```

- Cada celda de candidato muestra `c + f* = total`, `∞` si es inalcanzable o solo el costo en la última etapa.
- Las decisiones óptimas se resaltan en verde.
- `f_t*(s_t)` y `x_t*(s_t)` se resaltan en azul.
- Los estados sin ruta muestran `∞ (Sin ruta)` y `—`.

---

## 6. Estado de sesión

### 6.1 Módulo 2D (`src/ui/state.py`)

| Clave | Tipo | Uso |
| :--- | :--- | :--- |
| `initialized` | `bool` | Evita reinicializar el estado. |
| `form_version` | `int` | Fuerza la recreación de widgets al cargar presets o borrar filas. |
| `selected_preset` | `str` | Título del preset activo. |
| `problem_name` | `str` | Nombre del modelo. |
| `objective_type` | `OptimizationType` | Maximizar o minimizar. |
| `c1`, `c2` | `float` | Coeficientes objetivo. |
| `x1_sign`, `x2_sign` | `VariableSign` | Signos de las variables. |
| `constraints` | `list[dict]` | Filas editables de restricciones. |
| `use_fractions` | `bool` | Formato fraccionario. |
| `decimals` | `int` | Decimales en modo flotante. |
| `show_infeasible` | `bool` | Mostrar candidatos infactibles. |
| `solver_result` | `SolverResult \| None` | Último resultado. |
| `last_solved_problem` | `LPProblem \| None` | Modelo asociado al resultado. |

Las claves de widgets usan el prefijo `wf_` y se eliminan al recargar un preset o modificar filas.

### 6.2 Módulo Diligencia (`src/ui/stagecoach_state.py`)

| Clave | Tipo | Uso |
| :--- | :--- | :--- |
| `sc_initialized` | `bool` | Evita reinicializar el estado. |
| `sc_form_version` | `int` | Fuerza la recreación de widgets. |
| `sc_selected_preset` | `str` | Preset activo. |
| `sc_problem_name` | `str` | Nombre de la red. |
| `sc_objective_type` | `OptimizationType` | Minimizar o maximizar. |
| `sc_stages_text` | `list[str]` | Estados por nivel separados por comas. |
| `sc_transition_costs` | `dict[tuple[str, str], float]` | Costos de transición. |
| `sc_result` | `StagecoachResult \| None` | Último resultado. |
| `sc_last_problem` | `StagecoachProblem \| None` | Red asociada al resultado. |

Las claves de widgets usan el prefijo `sc_wf_`. Al cargar un preset se limpian y se incrementa la versión del formulario.

### 6.3 Reglas de consistencia

- Los dos módulos mantienen estados separados: cambiar de módulo no borra el resultado del otro.
- Cargar un preset limpia el resultado anterior para evitar mostrar datos de otro modelo.
- `build_problem_from_state()` y `build_stagecoach_problem_from_state()` son las únicas fuentes de modelos para resolver.
- Los resultados se guardan junto con el problema que los produjo, lo que permite detectar ediciones posteriores.

---

## 7. Componentes

| Componente | Función | Responsabilidad |
| :--- | :--- | :--- |
| `problem_form.py` | `render_problem_form` | Formulario 2D, validación, vista previa y resolución. |
| `graph_viewer.py` | `render_graph_and_vertices` | Gráfica 2D y tabla de vértices. |
| `step_viewer.py` | `render_step_by_step`, `render_solution_summary` | Pasos pedagógicos y resumen final. |
| `stagecoach_form.py` | `render_stagecoach_form` | Red por etapas, matriz de costos, vista previa y resolución. |
| `stagecoach_viewer.py` | `render_stagecoach_graph_and_routes`, `render_stagecoach_dp_tables`, `render_stagecoach_route_reconstruction` | Red, tablas DP y rutas. |
| `app.py` | `main` | Layout, barra lateral y despacho de módulos. |

---

## 8. Manejo de errores y estados de interfaz

| Situación | Respuesta visual |
| :--- | :--- |
| Modelo 2D inválido | `st.error` con mensaje + `user_hint`; botón de resolver deshabilitado. |
| Red de Diligencia inválida | `st.error` con mensaje + `user_hint`; botón de resolver deshabilitado. |
| Error durante la resolución | `st.error` con el mensaje del `SolverDomainError`. |
| Resultado obsoleto | `st.warning` indicando que el modelo cambió y debe resolverse de nuevo. |
| Sin resultados aún | `st.info` con instrucciones para cargar un ejemplo o resolver. |
| Óptimo único | `st.success` + métricas. |
| Múltiples óptimos | `st.info` + valor compartido y vértices/rutas. |
| No acotado | `st.warning` + direcciones de recesión. |
| Infactible | `st.error` + explicación. |
| Degeneración | `st.warning` adicional. |
| Empates/estados sin ruta en PD | `st.warning` por cada advertencia del resultado. |

La UI no silencia excepciones: los errores de dominio se capturan para mostrarse, pero no se usa `except Exception: pass`.

---

## 9. Convenciones visuales

- **Plantilla Plotly:** `plotly_white`.
- **2D:**
  - Región factible: verde translúcido.
  - Rectas: paleta de ocho colores.
  - Fronteras de signo: gris punteado.
  - Infactibles: gris con símbolo `x`.
  - Isovalor: rojo discontinuo.
  - Óptimo: estrella amarilla.
  - Múltiples óptimos: naranja.
- **Diligencia:**
  - Ruta óptima: verde.
  - Nodo alcanzable: azul.
  - Nodo sin ruta: rojo.
  - Aristas alternativas: gris translúcido.
- **Tablas:** fondo verde para óptimo, azul claro para factible/decisión, gris para infactible.
- **Tipografía:** etiquetas matemáticas en LaTeX mediante `st.latex`; textos pedagógicos en español.

---

## 10. Limitaciones de la interfaz

- El estado vive en `st.session_state`; al recargar la página se pierde.
- No hay autenticación, base de datos ni historial de ejecuciones.
- No hay exportación explícita a PDF/PNG; Plotly ofrece su barra de herramientas estándar.
- La app no impone un límite duro de restricciones o etapas, pero está pensada para problemas docentes.
- El layout es responsivo según Streamlit, sin diseño móvil específico.

---

## 11. Criterios de aceptación de UI

1. La app inicia sin excepciones con `streamlit run src/ui/app.py`.
2. El selector de módulo cambia entre 2D y Diligencia sin perder el estado del otro módulo.
3. Cargar un preset actualiza formulario, limpia resultados y muestra el resumen.
4. Un modelo inválido muestra error y deshabilita la resolución.
5. Resolver un modelo válido muestra las tres pestañas con contenido.
6. Las fracciones y los decimales se reflejan en tablas, gráficas y LaTeX.
7. Las pruebas `AppTest` de `tests/test_presets.py` y `tests/test_stagecoach.py` pasan sin excepciones.
