# Guía integral de estudio y defensa oral — TP2 (Problema de la Mochila 0/1)

Documento de referencia para preparar la defensa oral completa del **Trabajo Práctico 2** de Teoría de Algoritmos (TB024, Curso Echevarría, 2do Cuatrimestre 2026) según [TP02-2026-2c.pdf](file:///home/fballerio/uba/tda/tp2/TP02-2026-2c.pdf). Integra la teoría, las demostraciones clave, la complejidad real del código, los resultados experimentales verificados y las preguntas frecuentes de los **cuatro problemas (P1–P4)**.

> **Nota de entrega:** este archivo es material interno de estudio junto con [p1/defensa.md](file:///home/fballerio/uba/tda/tp2/p1/defensa.md); no debe incluirse en el `.zip` final de entrega.

---

## 1. Mapa general del TP2 (resumen en 1 minuto)

Todo el TP2 estudia cómo aproximar la **mochila 0/1** —un problema **NP-hard** en su versión de optimización— cuando los métodos exactos dejan de escalar, y cómo certificar la calidad de esas aproximaciones mediante cotas superiores rápidas:

$$z_{\text{Greedy}},\, z_{\text{Sahni}},\, z_{\text{FPTAS}},\, z_{\text{Rnd}} \le z^* \le U_{\text{MT}} \le \lfloor U_{\text{LP}} \rfloor \le U_{\text{LP}}$$

- **P1** encierra al óptimo exacto $z^*$ entre un **PTAS** determinístico (Sahni $A_k$) por abajo y dos cotas superiores en $O(n \log n)$ (Dantzig $U_{\text{LP}}$ y Martello-Toth $U_{\text{MT}}$) por arriba.
- **P2** resuelve la principal limitación del PTAS de P1 (costo exponencial en $1/\varepsilon$) mediante un **FPTAS** por escalado de beneficios y programación dinámica dual en tiempo polinomial en $n$ y $1/\varepsilon$.
- **P3** renuncia a las garantías determinísticas de peor caso para explorar con azar un esquema **Monte Carlo semi-voraz con RCL** (tipo GRASP) en tiempo polinomial bajo.
- **P4** unifica los 8 algoritmos (TP1 + TP2) y las 2 cotas sobre las mismas 32 instancias (4 familias $\times$ 8 tamaños) para comparar escalabilidad real, sensibilidad estructural y compromisos calidad/tiempo.

### Tabla maestra: los 8 algoritmos y las 2 cotas superiores

| Algoritmo / Cota | Origen | Tipo | Garantía teórica | Complejidad temporal | Espacial | Código en `tp2/` |
| --- | --- | --- | --- | --- | --- | --- |
| **Fuerza bruta** | TP1 | Exacto | $z^*$ ($100\,\%$) | $O(2^n)$ | $O(n)$ (pila) | [fuerza_bruta.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/fuerza_bruta.py) |
| **Backtracking** | TP1 | Exacto con poda por sufijo | $z^*$ ($100\,\%$) | $O(2^n)$ peor caso | $O(n)$ | [backtracking.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/backtracking.py) |
| **PD tradicional** | TP1 | Exacto pseudopolinomial | $z^*$ ($100\,\%$) | $O(nW)$ | $O(nW)$ | [dinamica.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/dinamica.py) |
| **Prog. Lineal (CBC)** | TP1 | Exacto (Branch & Cut) | $z^*$ ($100\,\%$) | Exponencial peor caso | Polinomial práctico | [programacion_lineal.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/programacion_lineal.py) |
| **Greedy ($1/2$)** | TP1 | Aproximado (prefijo vs crítico) | $\ge \frac{1}{2} z^*$ | $O(n \log n)$ | $O(n)$ | [greedy.py](file:///home/fballerio/uba/tda/tp2/comun/greedy.py) |
| **Sahni $A_k$** | TP2 P1 | PTAS ($k$ fijo, $k=1$ en P1/P4) | $> \frac{k}{k+1} z^*$ ($k \ge 1$) | $O(n^{k+1})$ ($O(n^2)$ si $k=1$) | $O(n)$ | [sahni.py](file:///home/fballerio/uba/tda/tp2/p1/sahni.py) |
| **FPTAS** | TP2 P2 | Esquema arbitrariamente bueno | $\ge (1 - \frac{\varepsilon}{2}) z^* > (1-\varepsilon)z^*$ | $O(n^3 / \varepsilon)$ | $O(n^3 / \varepsilon)$ *(con tabla)* | [p2/mochila.py](file:///home/fballerio/uba/tda/tp2/p2/mochila.py) |
| **Randomizado (RCL)** | TP2 P3 | Monte Carlo semi-voraz | Probabilística (sin cota fija) | $O(n \log n + K n^2)$ *(código real)* | $O(n)$ | [p3/mochila.py](file:///home/fballerio/uba/tda/tp2/p3/mochila.py) |
| **Relajación lineal ($U_{\text{LP}}$)** | TP2 P1 | Cota superior (Dantzig) | $z^* \le \lfloor U_{\text{LP}} \rfloor \le U_{\text{LP}}$ | $O(n \log n)$ | $O(n)$ | [relajacion_lineal.py](file:///home/fballerio/uba/tda/tp2/p1/relajacion_lineal.py) |
| **Martello-Toth ($U_{\text{MT}}$)** | TP2 P1 | Cota superior entera ($U_2$) | $z^* \le U_{\text{MT}} \le \lfloor U_{\text{LP}} \rfloor$ | $O(n \log n)$ | $O(n)$ | [martelo_toth.py](file:///home/fballerio/uba/tda/tp2/p1/martelo_toth.py) |

---

## 2. Las 4 familias de datos y criterios experimentales

Con solo instancias aleatorias uniformes (como en el TP1), casi todos los métodos aproximados y las cotas terminan muy cerca de $z^*$. Por eso, [generar_familias.py](file:///home/fballerio/uba/tda/tp2/scripts/generar_familias.py) genera **cuatro familias estándar de la literatura (Pisinger / Martello-Toth)** con semilla `2026`, pesos $w_i \in [1, 200]$ y capacidad $W = 50n$:

- **Tamaños base (P1, P2, P3):** `TAMANOS_BASE = [10, 20, 40, 80, 120, 160]` ($24$ instancias).
- **Tamaños chicos agregados para P4:** `TAMANOS_CHICOS_P4 = [15, 22]` ($32$ instancias en total). Se anexan **al final** de `TAMANOS` en el generador para no desplazar la secuencia del RNG de los $6$ tamaños base ya evaluados en P1–P3, y permiten observar la curva exponencial de Fuerza Bruta y Backtracking antes del umbral donde explotan.

| Familia | Generación de $p_i$ | Dificultad estructural que expone | Efecto observado en el TP2 |
| --- | --- | --- | --- |
| **No correlacionadas** (`uncorrelacionadas`) | $p_i \sim U(1, 1000)$ independiente de $w_i$ | Alta dispersión de densidades $p_i/w_i$. | Favorece la poda de BT ($1.4\,\text{ms}$ en $n=22$) y las separaciones entre $U_{\text{MT}}$ y $\lfloor U_{\text{LP}} \rfloor$. |
| **Débilmente correlacionadas** (`debilmente-correlacionadas`) | $p_i = \max(1, w_i + U(-20, 20))$ | Eficiencias cercanas a $1$ con pequeñas perturbaciones. | Poda de BT cae más de $20\times$ respecto de no correlacionadas ($32.1\,\text{ms}$ en $n=22$). |
| **Fuertemente correlacionadas** (`fuertemente-correlacionadas`) | $p_i = w_i + 20$ | Ítems chicos tienen mayor densidad $1 + \frac{20}{w_i}$, pero dejar huecos sin usar pierde mucho beneficio. | Peor caso para aproximaciones de P1/P3 (mínimo de Sahni $93.05\,\%$ y de RND $97.89\,\%$ en $n=15$); más ramas en PuLP/CBC; $U_{\text{MT}} \approx \lfloor U_{\text{LP}} \rfloor$. |
| **Subset-Sum** (`subset-sum`) | $p_i = w_i$ | Todos los ítems tienen eficiencia idéntica ($p_i/w_i = 1$). El orden voraz es arbitrario frente a la capacidad. | Greedy sufre su peor caída ($74.80\,\%$ en $n=10$); BT tiene su peor tiempo en $n=22$ ($171.3\,\text{ms}$); $U_{\text{MT}} = \lfloor U_{\text{LP}} \rfloor = U_{\text{LP}} = W$ porque la meta es llenar la capacidad exacta. |

---

## 3. Problema 1 — Sahni (1975), Dantzig ($U_{\text{LP}}$) y Martello-Toth ($U_2$)

> Para mayor desarrollo de fórmulas y ejemplo completo paso a paso ($n=4, W=10$), ver [p1/defensa.md](file:///home/fballerio/uba/tda/tp2/p1/defensa.md).

### 3.1. Notación e ítem crítico ($s$)

Ordenados los ítems factibles ($w_i \le W$) por eficiencia $\frac{p_1}{w_1} \ge \frac{p_2}{w_2} \ge \dots \ge \frac{p_n}{w_n}$:

- $W_{s-1} = \sum_{j=1}^{s-1} w_j$ y $P_{s-1} = \sum_{j=1}^{s-1} p_j$.
- **Ítem crítico ($s$):** primer índice tal que $W_{s-1} \le W < W_{s-1} + w_s$.
- **Capacidad residual ($r_c$):** $r_c = W - W_{s-1}$, con $0 \le r_c < w_s$.

### 3.2. Relajación lineal de Dantzig ($U_{\text{LP}}$)

Relaja $x_i \in \{0, 1\}$ a $0 \le x_i \le 1$. Por argumento de intercambio voraz, su óptimo no necesita Simplex y se obtiene en $O(n \log n)$:

$$U_{\text{LP}} = P_{s-1} + r_c \frac{p_s}{w_s}, \qquad \lfloor U_{\text{LP}} \rfloor = P_{s-1} + \left\lfloor r_c \frac{p_s}{w_s} \right\rfloor$$

Como los beneficios $p_i$ son enteros, $z^* \le \lfloor U_{\text{LP}} \rfloor \le U_{\text{LP}}$. En [relajacion_lineal.py](file:///home/fballerio/uba/tda/tp2/p1/relajacion_lineal.py) se calcula la versión entera mediante `(residual * b) // p` para evitar errores de redondeo de punto flotante.

### 3.3. Cota entera de Martello y Toth ($U_{\text{MT}} = U_2$)

- **Qué es (y qué no es):** no es Branch & Bound (MT1/MT2). Es una **fórmula cerrada determinística** de orden $O(n \log n)$ ([martelo_toth.py](file:///home/fballerio/uba/tda/tp2/p1/martelo_toth.py)) que elimina el fraccionamiento del crítico $s$ imponiendo la dicotomía exacta $x^*_s \in \{0, 1\}$:
  - **Rama $x_s = 0$:** excluye $s$ y llena el hueco $r_c$ a lo sumo a la tasa del ítem siguiente $s+1$:
    $$U^0 = P_{s-1} + \left\lfloor r_c \frac{p_{s+1}}{w_{s+1}} \right\rfloor \qquad (\text{o } P_{s-1} \text{ si } s = n)$$
  - **Rama $x_s = 1$:** fija $x_s = 1$, por lo que debe liberarse al menos $w_s - r_c > 0$ de peso del prefijo $\{1, \dots, s-1\}$, descontando a la tasa más barata del prefijo ($\frac{p_{s-1}}{w_{s-1}}$):
    $$U^1 = P_{s-1} + \left\lfloor p_s - (w_s - r_c) \frac{p_{s-1}}{w_{s-1}} \right\rfloor$$
  - **Resultado:** $U_{\text{MT}} = \max(U^0, U^1)$.
- **Precondición crítica:** requiere filtrar previamente $w_i \le W$ para garantizar $s > 1$ (si $s = 1$, no existiría $s - 1$ para evaluar $U^1$).
- **Dominancia:** como $\frac{p_{s+1}}{w_{s+1}} \le \frac{p_s}{w_s} \le \frac{p_{s-1}}{w_{s-1}}$, tanto $U^0$ como $U^1$ son $\le \lfloor U_{\text{LP}} \rfloor$, asegurando $z^* \le U_{\text{MT}} \le \lfloor U_{\text{LP}} \rfloor$.

### 3.4. Algoritmo de Sahni (1975) — Esquema $A_k$

- **Funcionamiento** ([sahni.py](file:///home/fballerio/uba/tda/tp2/p1/sahni.py)): filtra $w_i \le W$, ordena por $p_i/w_i$, enumera todo subconjunto factible $M$ con $|M| \le k$ y completa cada $M$ vorazmente recorriendo los ítems restantes hasta el final (sin detenerse en el primer ítem que no entra).
- **Garantía ($k \ge 1$):** sea $O$ un óptimo de valor $z^*$. Si $|O| \le k$, $A_k$ evalúa $M = O$ y es exacto. Si $|O| > k$, sea $M^* \subset O$ el conjunto de los **$k$ ítems de mayor beneficio** de $O$. Si el completado voraz $G$ rechaza algún ítem de $O \setminus M^*$, sea $j^*$ el primero rechazado y $G_1$ el prefijo aceptado antes de $j^*$. Por la relajación lineal sobre $U = G_1 \cup (O \setminus M^*)$ con capacidad residual $R = W - w(M^*)$:
  $$p(O \setminus M^*) < p(G_1) + p_{j^*} \le p(G) + p_{j^*} \implies z^* - z_{A_k} < p_{j^*}$$
  Como todo ítem de $M^*$ tiene beneficio $\ge p_{j^*}$, $(k+1) p_{j^*} \le p(M^*) + p_{j^*} \le z^* \implies p_{j^*} \le \frac{z^*}{k+1}$, de donde:
  $$z_{A_k} > z^* - \frac{z^*}{k+1} = \frac{k}{k+1} z^*$$
- **Complejidad:** para $k \ge 1$ fijo, hay $O(n^k)$ subconjuntos $M$ y cada barrido cuesta $O(n)$, dando **$O(n^{k+1})$** en tiempo y **$O(n)$** en espacio. Con error máximo $\varepsilon$ requiere $k = \lceil 1/\varepsilon \rceil - 1$, es decir **$O(n^{\lceil 1/\varepsilon \rceil})$** (**PTAS**: polinomial en $n$, exponencial en $1/\varepsilon$).
- **Caso límite $k = n$ (y $k = n-1$):** devuelve siempre el óptimo exacto ($100\,\%$), pero deja de regir la hipótesis de $k$ fijo: $\sum_{j=0}^{n} \binom{n}{j} = 2^n$, por lo que el orden real es **$O(n \cdot 2^n)$** y no $O(n^{n+1})$.

### 3.5. Resultados principales de P1 (24 instancias base)

Según [comparativa_familias.csv](file:///home/fballerio/uba/tda/tp2/p1/resultados/benchmark_datos/comparativa_familias.csv) (con $k=1$):

- **Calidad de Sahni:** entre **`95.71 %`** (`uncorrelacionadas`, $n=10$) y **`100 %`** (`10/24` instancias óptimas; en `subset-sum` acierta `5/6` veces). En $n=160$ demora apenas **`1.01–1.23 ms`** (ajuste empírico cuadrático $O(n^2)$).
- **Cotas superiores:** $U_{\text{MT}}$ mejora estrictamente a $\lfloor U_{\text{LP}} \rfloor$ en **`5/6` tamaños** de `uncorrelacionadas` y en `debilmente` ($n=20$); empata en `subset-sum` (pendiente constante $1$) y en `fuertemente-correlacionadas` (pendientes consecutivas muy cercanas alrededor de $s$).

---

## 4. Problema 2 — Esquema Arbitrariamente Bueno (FPTAS)

### 4.1. Idea central y decisiones de implementación

El FPTAS (esquema de Ibarra y Kim, 1975) resuelve el problema mediante **programación dinámica dual parametrizada por beneficio** combinada con **escalado de beneficios** para mantener la tabla polinomial en $n$ y en $1/\varepsilon$:

1. **Filtrado previo indispensable** ([p2/mochila.py](file:///home/fballerio/uba/tda/tp2/p2/mochila.py#L31)): descarta ítems con $w_i > W$ o $v_i \le 0$. Así se garantiza que ningún ítem individual supere al óptimo ($v_{\max} \le z^*$).
2. **Factor de escala $b$:** para $n_e$ ítems válidos y $m = 1/\varepsilon \in \mathbb{Z}_{>0}$ (`_inversa_entera`):
   $$b = \frac{\varepsilon v_{\max}}{2 n_e} = \frac{v_{\max}}{2 n_e m}, \qquad k_i = \left\lceil \frac{v_i}{b} \right\rceil = \left\lceil \frac{2 n_e m\, v_i}{v_{\max}} \right\rceil$$
   En código se computa entero exacto como `-((-v * 2 * ne * m) // vmax)`, evitando imprecisiones de punto flotante.
3. **DP por beneficio mínimo peso:** `OPT[i][V]` guarda el **mínimo peso** necesario para alcanzar exactamente el beneficio escalado $V$ usando los primeros $i$ ítems (almacenada fila por fila con `array("q")` y acotada al `alcance` acumulado $\sum_{j=1}^i k_j$).
   $$OPT[i][V] = \min\!\left(OPT[i-1][V],\; OPT[i-1][V - k_i] + w_i\right)$$
4. **Salida y reconstrucción:** busca el mayor $V \le \sum k_i$ tal que $OPT[n_e][V] \le W$ y reconstruye comparando `OPT[i][V] != OPT[i - 1][V]`.

### 4.2. Demostración de la cota de calidad $(1 - \varepsilon) z^*$

Sea $\tilde{v}_i = b \cdot k_i$. Por definición de techo, $v_i \le \tilde{v}_i < v_i + b$ para todo ítem $i$. Sea $O$ la solución óptima exacta (valor $z^* = v(O)$) y $S$ la solución devuelta por el FPTAS (óptima respecto a $\tilde{v}$). Entonces:

$$v(S) = \sum_{i \in S} v_i > \sum_{i \in S} (\tilde{v}_i - b) = \tilde{v}(S) - |S|\,b \ge \tilde{v}(O) - n_e b \ge v(O) - n_e b$$

Sustituyendo $b = \frac{\varepsilon v_{\max}}{2 n_e}$ y usando $v_{\max} \le z^*$ (válido gracias al filtrado $w_i \le W$):

$$v(S) > z^* - \frac{\varepsilon}{2} v_{\max} \ge \left(1 - \frac{\varepsilon}{2}\right) z^* > (1 - \varepsilon) z^*$$

*(Incluso cumple una cota más estricta de $1 - \frac{\varepsilon}{2}$ porque el redondeo hacia arriba evita el factor extra de pérdida de la versión con piso.)*

### 4.3. Complejidad y comparación frente a PD tradicional

- Cada $k_i \le \lceil 2 n_e m \rceil$, por lo que $T = \sum_{i=1}^{n_e} k_i = O(n^2 / \varepsilon)$.
- **Tiempo:** $n_e$ filas de longitud hasta $T \implies$ **$O(n^3 / \varepsilon)$**.
- **Espacio:** guardar las $n_e + 1$ filas para reconstruir la selección cuesta **$O(n^3 / \varepsilon)$** (si solo se requiriera el valor óptimo, bastaría un vector unidimensional de $O(n^2 / \varepsilon)$).
- **Por qué en el TP2 tarda más que la PD tradicional:** la PD tradicional cuesta $O(nW)$ y el FPTAS cuesta $O(n \cdot T)$ con $T \approx \frac{2n^2}{\varepsilon}$. En $n=160$ con $\varepsilon = 0.1$, se tiene $W = 50n = 8{,}000$, mientras que $T \approx 512{,}000$ ($64\times$ más estados por ítem). El FPTAS recién vence a la PD cuando $W \gg \frac{n^2}{\varepsilon}$ (capacidades enormes).

### 4.4. Resultados principales de P2 (120 ejecuciones)

Según [resultados_p2.csv](file:///home/fballerio/uba/tda/tp2/p2/resultados/resultados_p2.csv) ($4$ familias $\times$ $6$ tamaños $\times$ $5$ valores de $\varepsilon \in \{1, 0.5, 0.2, 0.1, 0.05\}$):

- **Cumplimiento de cota:** **`120 / 120`** ejecuciones cumplen $v(S) \ge (1 - \varepsilon) z^*$.
- **Calidad empírica:** el peor cociente fue **`0.9800`** (`subset-sum`, $n=10, \varepsilon=1$, muy por encima del límite teórico $1-\varepsilon = 0$). Con $\varepsilon = 0.05$ alcanza el **`100 %` del óptimo en las 24 instancias**.
- **Tiempos en $n=160$:** `0.215–0.269 s` ($\varepsilon=1$), `2.388–2.585 s` ($\varepsilon=0.1$) y `4.761–5.180 s` ($\varepsilon=0.05$), ajustando con alta precisión a $a \cdot n^3$ en $n$ y a una recta en $1/\varepsilon$.

---

## 5. Problema 3 — Algoritmo Randomizado (Monte Carlo Semi-Voraz con RCL)

### 5.1. Tipo de algoritmo y fundamento del azar

[p3/mochila.py](file:///home/fballerio/uba/tda/tp2/p3/mochila.py) implementa un algoritmo de **Monte Carlo** inspirado en la fase constructiva de **GRASP** (*Greedy Randomized Adaptive Search Procedure*):

- **Monte Carlo vs Las Vegas:** el tiempo de ejecución es polinomial y acotado de forma determinística ($K$ iteraciones fijas), mientras que la calidad de la solución es probabilística (sin garantía determinística de peor caso, a diferencia de P1 y P2).
- **Por qué usar azar:** en instancias correlacionadas o *subset-sum*, el greedy determinístico se bloquea eligiendo siempre el primer ítem por densidad, dejando un hueco residual subóptimo. Al introducir una **Lista Restringida de Candidatos (RCL)** de tamaño $R = \text{tam\_rcl} = 3$ y elegir aleatoriamente de manera uniforme entre los $R$ mejores ítems factibles restantes en cada paso, el algoritmo combina **explotación** (priorizar alta densidad) con **exploración** (probar distintas combinaciones alrededor del orden voraz).
- **Amplificación de éxito:** con $K = 50$ construcciones independientes (`semilla = 2026`) y devolviendo la mejor, si una construcción logra un entorno cercano al óptimo con probabilidad $p$, la probabilidad de fallar en las $K$ iteraciones decae exponencialmente como $(1 - p)^K$.

### 5.2. Alerta crítica de defensa: complejidad real vs docstring

> **Punto clave para no equivocarse en la defensa oral:** aunque el comentario de cabecera de [p3/mochila.py](file:///home/fballerio/uba/tda/tp2/p3/mochila.py#L24) menciona $O(n \log n + K \cdot n)$, la complejidad temporal **real** de la implementación es **$O(n \log n + K \cdot n^2)$**.

1. El ordenamiento inicial por densidad cuesta $O(n \log n)$.
2. Dentro de cada una de las $K$ iteraciones ([líneas 86–105](file:///home/fballerio/uba/tda/tp2/p3/mochila.py#L86-L105)), el bucle `while` ejecuta hasta $n$ pasos, y en **cada paso** reconstruye la lista completa `factibles = [i for i in disponibles if ...]` en $O(n)$ y elimina el elegido mediante `disponibles.remove(elegido)` en $O(n)$.
3. Eso da $O(n^2)$ por iteración y **$O(n \log n + K \cdot n^2)$** en total (y el informe/gráfico de P3 valida justamente el ajuste cuadrático $c \cdot n^2$).
4. **Complejidad espacial:** **$O(n)$** (listas de candidatos y selección en curso).
5. **Cómo bajarlo a $O(n \log n + K \cdot n)$ si lo preguntan:** manteniendo un arreglo booleano `usado[i]` y una ventana/puntero deslizante sobre `candidatos_ordenados` para conservar hasta $R$ candidatos factibles sin filtrar toda la lista ni invocar `list.remove`.

### 5.3. Resultados principales de P3 (24 instancias base)

Según [resultados_p3.csv](file:///home/fballerio/uba/tda/tp2/p3/resultados/tablas/resultados_p3.csv) ($K=50, R=3$):

- **Óptimos exactos alcanzados:** **`12 / 24`** instancias (`4/6` en `uncorrelacionadas`, `3/6` en `debilmente`, `0/6` en `fuertemente`, `5/6` en `subset-sum`).
- **Calidad mínima:** **`99.20 %`** (`subset-sum`, $n=10$), con calidad creciente hacia **`99.94–100 %`** en $n=160$.
- **Comparación con Greedy (TP1):** iguala o supera a Greedy en **`24 / 24`** instancias, logrando hasta **`+32.62 %`** de mejora (`subset-sum`, $n=10$: $496$ vs $374$).
- **Comparación con PD (TP1):** en $n=160$ el Randomizado corre en **`30.6–38.1 ms`** frente a **`108.6–122.4 ms`** de PD (`~3×` más rápido que PD con calidad $\ge 99.94\,\%$), mientras Greedy tarda **`0.027–0.043 ms`**. *(Nota: en la corrida posterior unificada de P4, con menor carga/sin el resto del script P3, los tiempos absolutos fueron `9.4–11.3 ms` para Randomizado y `85.8–89.2 ms` para PD; las proporciones y conclusiones no cambian).*

---

## 6. Problema 4 — Comparativa global (8 algoritmos + 2 cotas)

### 6.1. Integración de los algoritmos del TP1 y adaptadores documentados

En la comparativa unificada ([p4/benchmark.py](file:///home/fballerio/uba/tda/tp2/p4/benchmark.py)) se integraron las implementaciones originales del TP1 dentro de `comun/` agregando únicamente **adaptadores finos** para preservar sin distorsiones su lógica ni sus tiempos:

- [dinamica.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/dinamica.py), [fuerza_bruta.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/fuerza_bruta.py) y [backtracking.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/backtracking.py): se mantuvieron intactas las funciones del TP1 y sus adaptadores `resolver(elems, n, w)` devuelven `(valor, None)` para no agregar overhead de seguimiento/copia de selecciones dentro de la medición (la optimalidad exacta se verifica igual contra PuLP/CBC en cada instancia). En `dinamica.py` se eliminó `import parser_mochila` sin uso (que fallaba al importar como paquete) y se mantuvo `valor_compacto` como alias de compatibilidad para P2 y P3.
- [greedy.py](file:///home/fballerio/uba/tda/tp2/comun/greedy.py): el adaptador `greedy(elems, n, w)` pasa `list(elems)` porque `mochila_greedy` ordena `objetos` *in-place* (sin copiarla, las repeticiones posteriores del benchmark recibirían la lista ya ordenada), invierte el par de retorno a `(beneficio_total, result)` y agrega la guarda `elemento_critico[0] <= capacidad` para evitar soluciones infactibles.

### 6.2. Resultados verificados sobre las 32 instancias (4 familias $\times$ 8 tamaños)

Datos exactos de [p4_tiempos_por_familia.csv](file:///home/fballerio/uba/tda/tp2/p4/resultados/tablas/p4_tiempos_por_familia.csv) y [p4_aproximados_y_cotas.csv](file:///home/fballerio/uba/tda/tp2/p4/resultados/tablas/p4_aproximados_y_cotas.csv) (con Sahni $k=1$, FPTAS $\varepsilon=0.1$ y Randomizado $K=50, R=3$):

| Algoritmo | Rango evaluado | Tiempo en $n=22$ | Tiempo en $n=160$ | Óptimos ($/32$) | Peor ratio vs $z^*$ | Ratio en $n=160$ |
| --- | --- | --- | --- | --- | --- | --- |
| **Fuerza bruta** | $n \in [10, 22]$ *(omitido $\ge 40$)* | `0.4257–0.4609 s` | — | Exacto | $100\,\%$ | — |
| **Backtracking** | $n \in [10, 22]$ *(`timeout` 20s en $40$)* | `0.0014–0.1713 s` | — | Exacto | $100\,\%$ | — |
| **PD tradicional** | $n \in [10, 160]$ | `1.15–1.34 ms` | **`85.8–89.2 ms`** | Exacto | $100\,\%$ | $100\,\%$ |
| **Prog. Lineal (CBC)** | $n \in [10, 160]$ | `4.4–19.3 ms` | **`7.1–16.1 ms`** | Exacto | $100\,\%$ | $100\,\%$ |
| **Greedy ($1/2$)** | $n \in [10, 160]$ | `2.2–2.8 µs` | **`10.3–16.2 µs`** | $2/32$ | **`74.80 %`** | `98.35–99.81 %` |
| **Sahni ($k=1$)** | $n \in [10, 160]$ | `32.6–93.3 µs` | **`1.07–1.77 ms`** | $13/32$ | **`93.05 %`** | `99.94–100 %` |
| **Randomizado (P3)** | $n \in [10, 160]$ | `0.31–0.37 ms` | **`9.44–11.32 ms`** | $17/32$ | **`97.89 %`** | `99.94–100 %` |
| **FPTAS ($\varepsilon=0.1$)** | $n \in [10, 160]$ | `2.23–2.86 ms` | **`1.15–1.39 s`** | $30/32$ | **`99.84 %`** | **`100.00 %`** |

### 6.3. Cuatro conclusiones centrales de P4

1. **Los exactos combinatorios son inviables ya desde $n=40$:** Fuerza Bruta es insensible a los datos ($\approx 0.43\text{–}0.46\,\text{s}$ en $n=22$). Backtracking depende fuertemente de la familia: en `uncorrelacionadas` poda en `1.4 ms`, mientras en `subset-sum` tarda **`171.3 ms`** ($\mathbf{120\times}$ más) porque su cota por suma de sufijo ignora los pesos; en $n=40$ supera los $20\,\text{s}$ en todas las familias.
2. **PD tradicional vs PuLP/CBC:** como $W = 50n$, la PD tradicional tiene costo real $O(50 n^2)$ y mantiene un tiempo estable entre familias (`85.8–89.2 ms` en $n=160$). PuLP/CBC paga un overhead fijo de armado del modelo y llamada al solver C++ (~`4–6 ms`), pero una vez superado ese umbral resuelve $n=160$ en `7.1–16.1 ms` (aunque puede sufrir explosión exponencial en instancias grandes fuertemente correlacionadas o *subset-sum* difíciles para Branch & Cut).
3. **Espectro completo de compromiso calidad/tiempo en los aproximados ($n=160$):**
   - **Máxima velocidad (`~10–16 µs`):** Greedy, pagando caídas de hasta $25\,\%$ en instancias chicas correlacionadas/`subset-sum`.
   - **Mejor equilibrio determinístico con garantía (`~1–1.8 ms`, `>50 %` garantizado y `>99.94 %` práctico en $n=160$):** Sahni $k=1$.
   - **Mejor solución práctica sin garantía formal (`~9–11 ms`, `17/32` óptimos):** Randomizado semi-voraz.
   - **Garantía arbitrariamente alta (`~1.15–1.39 s`, `30/32` óptimos):** FPTAS ($\varepsilon=0.1$), cuyo costo $O(n^3/\varepsilon)$ solo conviene frente a PD cuando $W \gg n^2/\varepsilon$.
4. **Regla de decisión práctica:** usar **PD** si $W$ es pequeño/moderado y se exige exactitud; usar **PL (CBC)** en instancias medianas sin estructura adversa de Branch & Cut; usar **FPTAS** cuando $W$ es astronómico y se exige cota formal $(1-\varepsilon)$; usar **Sahni ($k=1$ o $k=2$)** para respuesta rápida con garantía determinística; usar **Randomizado** si se tolera no tener cota de peor caso buscando alta calidad práctica en pocos milisegundos.

---

## 7. Banco de preguntas de defensa oral (Q&A integrador)

### Transversales y P1

**1. Si la Mochila 0/1 es NP-hard, ¿cómo es posible que Programación Dinámica la resuelva en $O(nW)$ y que en nuestros gráficos parezca cuadrática ($O(n^2)$)?**
Porque $O(nW)$ es **pseudopolinomial**: es polinomial en la magnitud numérica de $W$, no en la longitud en bits de la entrada ($\log_2 W$). Como en nuestro generador fijamos $W = 50n$, artificialmente transformamos $O(nW)$ en $O(50n^2)$. Si $W$ creciera como $2^n$, PD volvería a ser exponencial.

**2. ¿Cuál es la diferencia fundamental entre un PTAS (P1) y un FPTAS (P2)?**
Un **PTAS** es polinomial en $n$ para cada $\varepsilon > 0$ fijo, pero puede ser exponencial en $1/\varepsilon$ (Sahni requiere $k = \lceil 1/\varepsilon \rceil - 1$, tiempo $O(n^{\lceil 1/\varepsilon \rceil})$). Un **FPTAS** es polinomial **simultáneamente** en $n$ y en $1/\varepsilon$ (el algoritmo de Ibarra-Kim cuesta $O(n^3/\varepsilon)$).

**3. En P1, ¿para qué sirven $U_{\text{LP}}$ y $U_{\text{MT}}$ si ya calculamos $z^*$? ¿Martello-Toth es Branch & Bound?**
No: en P1 implementamos la cota superior cerrada **$U_2$** de Martello y Toth ($O(n \log n)$ tras filtrar $w_i \le W$), no sus algoritmos exactos Branch & Bound (MT1/MT2). Las cotas sirven en la práctica para certificar cuán cerca del óptimo está una aproximación cuando calcular $z^*$ es inviable ($z_{\text{aprox}} \le z^* \le U$) y para podar subárboles en Branch & Bound.

**4. En $U^1$ de Martello y Toth, ¿por qué sigue siendo válida la cota si quitar el ítem $s-1$ entero no alcanza ($w_{s-1} < w_s - r_c$)?**
Porque todos los ítems anteriores ($s-2, s-3, \dots$) tienen eficiencia $\ge \frac{p_{s-1}}{w_{s-1}}$. Cualquier solución real que incluya a $s$ debe sacrificar al menos $w_s - r_c$ de peso del prefijo pagando una tasa **mayor o igual** que $\frac{p_{s-1}}{w_{s-1}}$; descontar todo el faltante a la tarifa más barata subestima la pérdida real y mantiene $U^1 \ge z^*_{x_s=1}$.

**5. En la demostración de Sahni $A_k$, ¿por qué $M^*$ debe tomar los $k$ ítems de mayor beneficio de $O$ y no los de mayor eficiencia o peso?**
Porque en el paso final se acota $(k+1)\,p_{j^*} \le p(M^*) + p_{j^*} \le z^*$, lo que exige que todo ítem de $M^*$ tenga $p_i \ge p_{j^*}$. Si se eligieran por densidad o peso, el ítem rechazado $j^*$ podría valer más que ítems de $M^*$ y la desigualdad fallaría.

**6. Si la garantía de Sahni es $> \frac{k}{k+1} z^*$, ¿qué ocurre si fijamos $k = n$ (o $k = n - 1$)?**
Siempre devuelve el óptimo exacto ($100\,\%$), porque con $|O| \le n-1$ el conjunto $O$ es evaluado directamente en el Caso 1 (y si $|O|=n$, caben todos y ya $M = \emptyset$ toma los $n$). Sin embargo, la complejidad **no es $O(n^{n+1})$**: como $k$ deja de ser constante, $\sum_{j=0}^{n}\binom{n}{j} = 2^n$, por lo que el orden exacto es **$O(n \cdot 2^n)$**.

### P2 (FPTAS)

**7. ¿Por qué en `p2/mochila.py` es obligatorio filtrar $w_i \le W$ antes de definir $v_{\max}$?**
Porque la prueba de la garantía usa $v_{\max} \le z^*$ para acotar $n \cdot b = \frac{\varepsilon v_{\max}}{2} \le \frac{\varepsilon z^*}{2}$. Si existiera un ítem inviable con $w_i > W$ y beneficio enorme, inflaría $v_{\max}$ arbitrariamente por encima de $z^*$ y destruiría la cota de error y el tamaño $T$ de la tabla.

**8. ¿Por qué el FPTAS ($\varepsilon = 0.1$) tardó $\approx 1.2\text{–}1.4\,\text{s}$ en $n=160$ mientras la PD tradicional tardó $\approx 86\text{–}89\,\text{ms}$?**
Porque PD itera sobre columnas $0 \dots W = 8{,}000$, mientras que la tabla dual del FPTAS escala los beneficios hasta $T \approx \frac{2 n^2}{\varepsilon} = 512{,}000$ columnas. Recién cuando $W$ supera ampliamente a $n^2/\varepsilon$ (por ejemplo $W = 10^9$ con pocos cientos de ítems), el FPTAS pasa a ser órdenes de magnitud más rápido que la PD tradicional.

### P3 (Randomizado)

**9. ¿Por qué el algoritmo de P3 es Monte Carlo y no Las Vegas? ¿Puede garantizar un $\varepsilon$ como P1 o P2?**
Es **Monte Carlo** porque su tiempo de ejecución está acotado de forma determinística (siempre ejecuta $K=50$ pasadas), mientras que su calidad es aleatoria y no garantiza estar dentro de un factor constante en toda entrada posible. Un algoritmo **Las Vegas** garantizaría siempre el óptimo exacto $z^*$ (o una cota verificada), dejando como variable aleatoria al tiempo de corrida.

**10. ¿Qué sucede en los extremos $R = 1$ y $R = n$, y por qué nuestra implementación de P3 es $O(K n^2)$ en lugar de $O(K n)$?**
Con $R = 1$ la RCL tiene un único elemento: desaparece el azar y el algoritmo colapsa al greedy determinístico (repetido $K$ veces idénticas). Con $R = n$ elige uniformemente al azar entre todos los factibles, perdiendo la guía por eficiencia. Respecto de la complejidad, en [p3/mochila.py](file:///home/fballerio/uba/tda/tp2/p3/mochila.py#L86-L105) cada paso del bucle interno filtra toda la lista `disponibles` ($O(n)$) y llama a `disponibles.remove(...)` ($O(n)$), acumulando $O(n^2)$ por iteración; podría optimizarse a $O(n \log n + K n)$ usando un arreglo de marcados y una ventana incremental de candidatos factibles.

### P4 e implementación

**11. ¿Por qué Backtracking tarda $1.4\,\text{ms}$ en `uncorrelacionadas` ($n=22$) y $171.3\,\text{ms}$ en `subset-sum` ($n=22$)?**
Porque la poda del TP1 compara `beneficio_actual + sufijo_beneficios[indice] <= mejor_beneficio` **ignorando los pesos** e **ignorando el orden de eficiencia**. En `uncorrelacionadas` encuentra rápidamente una combinación muy buena y muchos ítems quedan descartados temprano; en `subset-sum` hay muchísimos subconjuntos equivalentes de valor cercano a $W$ y cualquier subárbol con suma residual de beneficios $\ge W - \text{peso}$ evita la poda hasta tocar las hojas.

**12. ¿Por qué PuLP/CBC gana en $n=160$ frente a PD pero pierde en $n=10$?**
En $n=10$, construir el modelo en Python e invocar el proceso del solver CBC tiene un piso casi constante de **`4–6 ms`**, mientras PD tarda **`0.2–0.6 ms`**. En $n=160$, CBC sigue en `7–16 ms` gracias a sus técnicas de *Branch & Cut* (cortes y relajación LP en C++), mientras la matriz 2D en Python puro de PD ya escala cuadráticamente hasta `86–89 ms`. Aun así, CBC sigue siendo exponencial en el peor caso en instancias más grandes fuertemente correlacionadas o *subset-sum* difíciles.

**13. ¿Por qué los exactos en `comun/exacto/` devuelven `(valor, None)` y por qué `greedy` hace `list(elems)`?**
Los adaptadores en [dinamica.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/dinamica.py), [fuerza_bruta.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/fuerza_bruta.py) y [backtracking.py](file:///home/fballerio/uba/tda/tp2/comun/exacto/backtracking.py) conservan intacta la lógica original del TP1: devolver `None` como selección evita introducir copias de listas o recorridos de reconstrucción que alterarían sus tiempos reales en P4 (la exactitud igual se valida contra PuLP/CBC). En [greedy.py](file:///home/fballerio/uba/tda/tp2/comun/greedy.py), `list(elems)` evita que `objetos.sort(...)` mute la lista de entrada *in-place* entre repeticiones del benchmark y entre algoritmos sucesivos.

---

## 8. Checklist rápido pre-defensa y mapa de archivos

- [ ] Explicar con claridad la desigualdad $z_{\text{aprox}} \le z^* \le U_{\text{MT}} \le \lfloor U_{\text{LP}} \rfloor \le U_{\text{LP}}$ y el sentido de las cotas.
- [ ] Recordar la diferencia entre **PTAS** ($O(n^{\lceil 1/\varepsilon \rceil})$), **FPTAS** ($O(n^3/\varepsilon)$) y **Monte Carlo** ($O(n\log n + K n^2)$ sin cota de peor caso).
- [ ] Tener presente por qué $U_{\text{MT}}$ es fórmula cerrada $O(n \log n)$ y no Branch & Bound.
- [ ] Justificar por qué en nuestras instancias ($W=50n$) PD gana en tiempo al FPTAS pero pierde ante PL en $n=160$, y cuándo se invierte cada relación.
- [ ] Recordar por qué `p3/mochila.py` corre en $O(n\log n + K n^2)$ en lugar de $O(n\log n + K n)$ y cómo se optimizaría.

### Rutas rápidas para mostrar durante la defensa

| Recurso | Ruta |
| --- | --- |
| Enunciado oficial | [TP02-2026-2c.pdf](file:///home/fballerio/uba/tda/tp2/TP02-2026-2c.pdf) |
| Generador de las 4 familias | [generar_familias.py](file:///home/fballerio/uba/tda/tp2/scripts/generar_familias.py) |
| P1: códigos + tabla/gráficos | [sahni.py](file:///home/fballerio/uba/tda/tp2/p1/sahni.py), [relajacion_lineal.py](file:///home/fballerio/uba/tda/tp2/p1/relajacion_lineal.py), [martelo_toth.py](file:///home/fballerio/uba/tda/tp2/p1/martelo_toth.py), [comparativa_familias.csv](file:///home/fballerio/uba/tda/tp2/p1/resultados/benchmark_datos/comparativa_familias.csv), [grafico_familias_tiempos.png](file:///home/fballerio/uba/tda/tp2/p1/resultados/benchmark_datos/grafico_familias_tiempos.png) |
| P2: código + tabla/gráficos | [p2/mochila.py](file:///home/fballerio/uba/tda/tp2/p2/mochila.py), [p2/experimentos.py](file:///home/fballerio/uba/tda/tp2/p2/experimentos.py), [resultados_p2.csv](file:///home/fballerio/uba/tda/tp2/p2/resultados/resultados_p2.csv), [grafico_tiempos_p2.png](file:///home/fballerio/uba/tda/tp2/p2/resultados/grafico_tiempos_p2.png) |
| P3: código + tabla/gráficos | [p3/mochila.py](file:///home/fballerio/uba/tda/tp2/p3/mochila.py), [p3/experimentos.py](file:///home/fballerio/uba/tda/tp2/p3/experimentos.py), [resultados_p3.csv](file:///home/fballerio/uba/tda/tp2/p3/resultados/tablas/resultados_p3.csv), [grafico_tiempos_p3.png](file:///home/fballerio/uba/tda/tp2/p3/resultados/figuras/grafico_tiempos_p3.png) |
| P4: benchmark + tablas/gráficos | [p4/benchmark.py](file:///home/fballerio/uba/tda/tp2/p4/benchmark.py), [p4_tiempos_por_familia.csv](file:///home/fballerio/uba/tda/tp2/p4/resultados/tablas/p4_tiempos_por_familia.csv), [p4_aproximados_y_cotas.csv](file:///home/fballerio/uba/tda/tp2/p4/resultados/tablas/p4_aproximados_y_cotas.csv), [p4_tiempos_familias.png](file:///home/fballerio/uba/tda/tp2/p4/resultados/figuras/p4_tiempos_familias.png) |
