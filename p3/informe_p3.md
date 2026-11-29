# TP2 TDA — Problema 3: Algoritmos Randomizados

## Supuestos:
* Valores y pesos son enteros positivos.
* La capacidad $W$ es un entero positivo.
* Cada ítem se toma entero y a lo sumo una vez ($x_i \in \{0, 1\}$) y el peso es la única restricción.
* Se descartan inicialmente los ítems con peso individual mayor a $W$ o beneficio menor o igual a cero, ya que nunca pueden formar parte de una solución factible ni aportar valor positivo.
* El algoritmo desarrollado pertenece a la categoría de **Monte Carlo**: su tiempo de ejecución es estrictamente polinomial y determinístico (acotado por $O(n \log n + K \cdot n)$), mientras que la calidad de la solución encontrada es de naturaleza probabilística/aproximada.
* Se utiliza un esquema de **Greedy Randomizado Semi-Voraz** (basado en la fase de construcción de GRASP con Lista Restringida de Candidatos - RCL), parametrizado por la cantidad de muestras independientes $K$ y el tamaño de la lista de candidatos $R$ (RCL).
* El espacio de soluciones explorado está sesgado hacia las opciones más prometedoras (mayor densidad de valor $v_i / w_i$), evitando muestreos uniformes ingenuos que resultarían infactibles o de muy baja calidad.

---

## Diseño:
1. **Preprocesamiento:** Se filtran los ítems inviables ($w_i > W$). Los elementos restantes se ordenan de forma decreciente según su eficiencia o razón beneficio/peso ($v_i / w_i$) en $O(n \log n)$.
2. **Muestreo de Monte Carlo:** Se ejecutan $K$ repeticiones independientes de construcción de solución.
3. **Construcción semi-voraz por iteración:**
   * Se inicia con la capacidad residual $r = W$, beneficio acumulado $0$ y mochila vacía.
   * Mientras queden ítems por evaluar y haya capacidad disponible:
     a. Se identifica el conjunto de elementos disponibles que son **factibles** (aquellos con $w_i \le r$). Si no queda ninguno, finaliza la iteración.
     b. Se construye la **Lista Restringida de Candidatos (RCL)** tomando los $R$ mejores ítems factibles según su orden de ratio.
     c. Se selecciona un ítem al azar de la RCL de manera equiprobable ($1 / |\text{RCL}|$).
     d. Se incorpora el ítem seleccionado a la mochila, se descuenta su peso de $r$ y se remueve de los elementos disponibles.
4. **Actualización:** Al término de cada iteración, si el beneficio total obtenido supera al mejor registrado históricamente, se actualiza la mejor solución.
5. Al cabo de las $K$ corridas, se retorna el valor máximo alcanzado y los índices de los ítems que conforman dicha solución.

### a- Pseudocódigo:

```python
def mochila_randomizada(v[1..n], p[1..n], W, K, R):
    # Descartar ítems con peso > W o valor <= 0
    candidatos = [i para i in 1..n si p[i] <= W y v[i] > 0]
    si cantidad de candidatos == 0:
        devolver 0, conjunto_vacio

    # Ordenar por densidad beneficio/peso decreciente
    ordenar candidatos por (v[i] / p[i]) decreciente

    mejor_valor = 0
    mejor_seleccion = conjunto_vacio

    # Muestras independientes de Monte Carlo
    para rep = 1 hasta K:
        capacidad_restante = W
        valor_actual = 0
        seleccion_actual = conjunto_vacio
        disponibles = copiar(candidatos)

        mientras disponibles no este vacio y capacidad_restante > 0:
            factibles = [i para i in disponibles si p[i] <= capacidad_restante]
            si factibles esta vacio:
                romper ciclo

            # Lista restringida de candidatos (top R)
            tam = min(R, longitud(factibles))
            rcl = factibles[1..tam]

            # Elección aleatoria uniforme dentro de la RCL
            elegido = elegir_al_azar(rcl)

            seleccion_actual.agregar(elegido)
            valor_actual += v[elegido]
            capacidad_restante -= p[elegido]
            disponibles.eliminar(elegido)

        si valor_actual > mejor_valor:
            mejor_valor = valor_actual
            mejor_seleccion = seleccion_actual

    devolver mejor_valor, mejor_seleccion
```

### b- Estructuras de datos utilizadas:
* **Lista de tuplas $(w_i, v_i)$ o listas paralelas de valores y pesos:** Almacenan los atributos originales de los $n$ elementos.
* **Lista de índices ordenados `candidatos`:** Tamaño a lo sumo $n$, ordenada inicialmente por el ratio $v_i / w_i$.
* **Lista de elementos `factibles` y `rcl`:** De tamaño a lo sumo $n$ y $R$ respectivamente, utilizadas dinámicamente en cada paso de construcción para determinar los candidatos inmediatos.
* **Conjunto / Lista de `seleccion_actual` y `mejor_seleccion`:** Para almacenar los índices que componen la solución candidata y la mejor encontrada hasta el momento.

---

## Seguimiento:

**Datos:**  
$v = [60, 100, 120, 80]$, $p = [10, 20, 30, 15]$, $W = 50$.  
Parámetros del algoritmo: $K = 3$ iteraciones, tamaño de $\text{RCL} = 2$.

### Ratios de densidad ($v_i / p_i$):
* Ítem 1: $v_1 / p_1 = 60 / 10 = 6.00$
* Ítem 2: $v_2 / p_2 = 100 / 20 = 5.00$
* Ítem 3: $v_3 / p_3 = 120 / 30 = 4.00$
* Ítem 4: $v_4 / p_4 = 80 / 15 \approx 5.33$

**Orden por densidad decreciente:** [Ítem 1, Ítem 4, Ítem 2, Ítem 3].

### Traza de ejecución paso a paso:

#### Iteración 1:
* $W_{\text{restante}} = 50$, disponibles = $[1, 4, 2, 3]$.
* **Paso 1:** Factibles = $[1, 4, 2, 3]$. Con $\text{RCL} = 2$, los candidatos son $\{1, 4\}$.
  * El azar elige el **Ítem 4** ($p_4 = 15, v_4 = 80$).
  * $W_{\text{restante}} = 50 - 15 = 35$. Valor actual = $80$.
* **Paso 2:** Disponibles = $[1, 2, 3]$. Factibles = $[1, 2, 3]$.
  * $\text{RCL} = \{1, 2\}$. El azar elige el **Ítem 1** ($p_1 = 10, v_1 = 60$).
  * $W_{\text{restante}} = 35 - 10 = 25$. Valor actual = $140$.
* **Paso 3:** Disponibles = $[2, 3]$.
  * Factibles = $[2]$ (el Ítem 3 pesa 30 y excede los 25 restantes). $\text{RCL} = \{2\}$.
  * Se selecciona el **Ítem 2** ($p_2 = 20, v_2 = 100$).
  * $W_{\text{restante}} = 25 - 20 = 5$. Valor actual = $240$.
* **Paso 4:** Disponibles = $[3]$. Factibles = $\emptyset$ ($p_3 = 30 > 5$).
* **Fin iteración 1:** Solución = $\{1, 2, 4\}$, Valor = **240**, Peso = $45 \le 50$.  
  $\implies \text{Mejor valor histórico} = 240$.

#### Iteración 2:
* $W_{\text{restante}} = 50$, disponibles = $[1, 4, 2, 3]$.
* **Paso 1:** Factibles = $[1, 4, 2, 3]$, $\text{RCL} = \{1, 4\}$.
  * El azar elige el **Ítem 1** ($p_1 = 10, v_1 = 60$).
  * $W_{\text{restante}} = 40$. Valor actual = $60$.
* **Paso 2:** Disponibles = $[4, 2, 3]$, factibles = $[4, 2, 3]$, $\text{RCL} = \{4, 2\}$.
  * El azar elige el **Ítem 4** ($p_4 = 15, v_4 = 80$).
  * $W_{\text{restante}} = 25$. Valor actual = $140$.
* **Paso 3:** Disponibles = $[2, 3]$, factibles = $[2]$, $\text{RCL} = \{2\}$.
  * Se selecciona el **Ítem 2** ($p_2 = 20, v_2 = 100$).
  * $W_{\text{restante}} = 5$. Valor actual = $240$.
* **Fin iteración 2:** Solución = $\{1, 4, 2\}$, Valor = **240**, Peso = $45$.  
  $\implies \text{Mejor valor histórico se mantiene en } 240$.

#### Iteración 3 (caso donde el azar explora otra alternativa):
* Supongamos que en el Paso 2 el azar hubiera elegido el Ítem 2:
  * Mochila con $\{1, 2\}$, peso 30, $W_{\text{restante}} = 20$.
  * Luego factible queda el Ítem 4 (pesa 15). Se incluye el Ítem 4.
  * Solución final: $\{1, 2, 4\}$, valor = 240.

**Resultado final devuelto:** Solución $S = \{1, 2, 4\}$ con valor total de $240$ y peso $45 \le 50$. Coincide con el óptimo exacto alcanzado por Programación Dinámica.

---

## Complejidad y Justificación del Azar:

### Complejidad temporal:
1. **Preprocesamiento:**
   * Filtrar elementos inviables toma $O(n)$.
   * Ordenar los elementos según la relación beneficio/peso toma $O(n \log n)$.
2. **Fase de construcción ($K$ iteraciones):**
   * En cada una de las $K$ iteraciones se agregan a lo sumo $n$ elementos a la mochila.
   * En cada paso de incorporación, filtrar los factibles toma a lo sumo $O(n)$ operaciones sobre la lista de disponibles.
   * Construir la RCL de tamaño fijo $R$ y seleccionar un elemento al azar toma tiempo constante $O(R) = O(1)$.
   * Por ende, cada iteración de construcción tiene una cota temporal de $O(n^2)$ en el peor caso.
   * Con las $K$ iteraciones de Monte Carlo, esta fase consume $O(K \cdot n^2)$.
3. **Complejidad temporal total:**

$$O(n \log n + K \cdot n^2)$$

Dado que $K$ es un parámetro constante independiente de $n$ (en nuestras experiencias fijado en $K=50$), la complejidad temporal es estrictamente polinomial en $n$. Esto contrasta fuertemente con la Programación Dinámica del TP1 ($O(n \cdot W)$), la cual es pseudopolinomial y depende de la capacidad $W$.

### Complejidad espacial:
* El almacenamiento del conjunto original, la lista ordenada de candidatos, los arreglos auxiliares de factibles y la mejor selección requieren $O(n)$ memoria en todo momento. Por lo tanto, la complejidad espacial es $O(n)$, siendo sustancialmente más eficiente que la tabla completa de Programación Dinámica ($O(n \cdot W)$).

### Explicación y fundamentación del uso del azar:
* El algoritmo Greedy determinístico tradicional es completamente rígido: siempre escoge el elemento con mayor $v_i / w_i$. Si dicho elemento consume una porción crítica de capacidad y bloquea combinaciones de ítems que en conjunto sumarían un mayor beneficio (trampa del óptimo local), Greedy no tiene forma de corregirlo.
* **El azar como mecanismo de exploración:** Al introducir la Lista Restringida de Candidatos (RCL), el algoritmo no queda atado a la decisión localmente voraz. El azar otorga la probabilidad de diversificar las combinaciones iniciales eligiendo entre los ítems más eficientes, permitiendo explorar distintas ramas del árbol de búsqueda.
* **Enfoque de Monte Carlo:** Al ejecutar $K$ corridas independientes, la probabilidad de que todas las iteraciones tomen decisiones desfavorables disminuye exponencialmente con $K$, garantizando que la mejor de las $K$ muestras converja o se mantenga sumamente cercana al óptimo global en tiempo determinísticamente acotado.

---

## Sets de datos:

Para garantizar una evaluación justa y equitativa que permita comparar los resultados empíricos de forma directa con los obtenidos en los Problemas 1 y 2, se emplearon exactamente los mismos sets de datos generados mediante `scripts/generar_familias.py` con semilla fija (`2026`).

Los archivos se ubican en la carpeta `datos/` y responden a las cuatro familias estándar de la literatura del problema de la mochila 0/1:
1. **Uncorrelacionadas:** Los pesos y beneficios se generan de forma uniforme e independiente ($w_i \in [1, 200]$, $v_i \in [1, 200]$).
2. **Débilmente correlacionadas:** El beneficio presenta correlación directa con el peso más un ruido aleatorio ($v_i = \max(1, w_i + r)$, con $r \in [-20, 20]$).
3. **Fuertemente correlacionadas:** Beneficio linealmente ligado al peso ($v_i = w_i + 20$). En este escenario, la relación $v_i / w_i = 1 + 20/w_i$ favorece fuertemente a los ítems livianos, representando el caso patológico clásico para los algoritmos voraces.
4. **Subset-sum:** Caso particular donde el beneficio es idéntico al peso ($v_i = w_i$). Todos los ítems presentan exactamente la misma densidad ($v_i / w_i = 1$).

* **Tamaños de instancias evaluados:** $n \in \{10, 20, 40, 80, 120, 160\}$.
* **Capacidad de la mochila:** $W = 50 \cdot n$.

---

## Resultados y tiempos de ejecución:

La tabla completa con las 24 mediciones (4 familias $\times$ 6 tamaños de $n$) se encuentra archivada en `p3/resultados/tablas/resultados_p3.csv`. Cada corrida fue medida registrando la mediana de 3 repeticiones independientes.

A continuación se presenta un extracto representativo comparando los valores obtenidos y tiempos para $n=40$ y $n=160$:

| Familia | $n$ | Valor Óptimo (PD) | Valor Greedy (TP1) | Valor Randomizado | Calidad vs Óptimo | Tiempo Randomizado [s] | Tiempo Prog. Dinámica [s] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Uncorrelacionadas** | 40 | 15192 | 14926 | 15150 | 99.72% | 0.00244 s | 0.00654 s |
| **Uncorrelacionadas** | 160 | 66717 | 66150 | 66717 | **100.00%** | 0.03380 s | 0.11467 s |
| **Débilmente corr.** | 40 | 2235 | 2199 | 2235 | **100.00%** | 0.00251 s | 0.00624 s |
| **Débilmente corr.** | 160 | 8864 | 8718 | 8863 | **99.99%** | 0.03345 s | 0.11050 s |
| **Fuertemente corr.** | 40 | 2500 | 2431 | 2486 | 99.44% | 0.00262 s | 0.00626 s |
| **Fuertemente corr.** | 160 | 10260 | 10240 | 10254 | **99.94%** | 0.03807 s | 0.10859 s |
| **Subset-sum** | 40 | 2000 | 1861 | 2000 | **100.00%** | 0.00218 s | 0.00619 s |
| **Subset-sum** | 160 | 8000 | 7919 | 8000 | **100.00%** | 0.03060 s | 0.12241 s |

> **Aclaración de columnas y métricas:**
> * **$n$:** Cantidad de elementos de la instancia evaluada.
> * **Valor Óptimo (PD):** Beneficio total de la solución óptima exacta calculada mediante el algoritmo de Programación Dinámica del TP1.
> * **Valor Greedy (TP1):** Beneficio obtenido por la heurística voraz del TP1.
> * **Valor Randomizado:** Beneficio obtenido por nuestro algoritmo de Monte Carlo (la mejor solución entre las $K$ corridas independientes).
> * **Calidad vs Óptimo (%):** Porcentaje del beneficio alcanzado por el algoritmo randomizado respecto al óptimo exacto global:
>   $$\text{Calidad vs Óptimo} = \frac{\text{Valor Randomizado}}{\text{Valor Óptimo (PD)}} \times 100\%$$
>   Un valor de $100\%$ significa que el algoritmo probabilístico logró hallar la solución óptima exacta.
> * **Tiempo Randomizado [s]:** Tiempo de ejecución medido en segundos del algoritmo randomizado (Monte Carlo con $K=50$ iteraciones).
> * **Tiempo Prog. Dinámica [s]:** Tiempo de ejecución medido en segundos de la Programación Dinámica del TP1.

### Gráficos comparativos obtenidos:

**Figura 1:** Tiempos de ejecución del algoritmo Randomizado vs $n$ junto con la curva teórica de ajuste cuadrático ($c \cdot n^2$) por familia (izquierda), y comparativa de tiempos en escala logarítmica frente a Greedy y Programación Dinámica (derecha).

![Figura 1 - Tiempos de ejecución](resultados/figuras/grafico_tiempos_p3.png)

**Figura 2:** Calidad de la solución respecto al óptimo exacto ($V_{\text{Randomizado}} / V_{\text{Óptimo}}$) para las cuatro familias (izquierda), y comparación de calidad promedio entre Randomizado y Greedy frente al óptimo (derecha).

![Figura 2 - Calidad de la solución](resultados/figuras/grafico_calidad_p3.png)

---

## Informe de resultados:

### 1. Calidad de la solución:
* El algoritmo randomizado demostró una eficacia sobresaliente en todas las familias analizadas, obteniendo un valor que se ubicó entre el **$99.20\%$ y el $100\%$ del óptimo exacto**, alcanzando el óptimo absoluto en 14 de las 24 instancias testeadas.
* **Superación sistemática sobre el algoritmo Greedy:** En las familias correlacionadas y en subset-sum, el beneficio del azar es evidente. Mientras que el Greedy clásico del TP1 se ve perjudicado por decisiones voraces miopes (por ejemplo, en Subset-Sum para $n=40$, Greedy obtiene 1861 frente a un óptimo de 2000), el Randomizado explora variantes de combinación y alcanza los 2000 puntos (100% de calidad).
* Al promediar sobre todos los tamaños de $n$, la calidad del Randomizado se mantuvo consistentemente por encima del $99.6\%$, mientras que Greedy promedió caídas de hasta el $93\%$ en instancias fuertemente correlacionadas y subset-sum.

### 2. Tiempos de ejecución y correspondencia con la complejidad teórica:
* **Ajuste teórico:** La curva empírica de tiempo del algoritmo randomizado acompaña de forma precisa a la curva teórica de ajuste proporcional a $n^2$ para $K$ fijo ($a \cdot n^2$). Para valores pequeños de $n \le 20$, las mediciones arrojan fracciones de milisegundo ($< 0.001\text{ s}$), donde el tiempo está dominado por sobrecarga de llamadas; sin embargo, al escalar $n$ hacia 80, 120 y 160, el crecimiento reproduce exactamente la tendencia cuadrática esperada.
* **Comparación con Programación Dinámica:** La Programación Dinámica tradicional ($O(n \cdot W)$) se ve severamente castigada a medida que la capacidad $W = 50 \cdot n$ crece. Para $n=160$ ($W=8000$), la Programación Dinámica requiere entre $0.108\text{ s}$ y $0.122\text{ s}$, mientras que el algoritmo Randomizado resuelve la misma instancia en apenas $\sim 0.033\text{ s}$ (siendo entre **$3$ y $4$ veces más veloz**).
* **Comparación con Greedy:** El Greedy determinístico es el más rápido de todos ($O(n \log n)$, tomando $< 0.0005\text{ s}$), pero como se analizó anteriormente, sufre pérdidas significativas en la calidad de la respuesta en familias correlacionadas. El algoritmo de Monte Carlo ofrece el balance ideal: velocidad polinomial predecible y soluciones de calidad prácticamente indistinguibles del óptimo exacto.

---

## Uso de IA:
Para el desarrollo del punto 3 se hizo uso de herramientas de Inteligencia Artificial exclusivamente para la comprensión de textos teóricos, la corrección de estilo y redacción del informe (únicamente a modo de corrección y emprolijamiento) y el armado de los scripts auxiliares para correr los algoritmos y procesar las mediciones. La IA es muy útil para los md 
