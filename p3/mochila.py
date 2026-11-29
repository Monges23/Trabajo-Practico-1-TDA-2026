"""TP2 - Problema 3: Algoritmo Randomizado para el problema de la mochila 0/1.

Algoritmo de Monte Carlo basado en Greedy Randomizado (Construcción Semi-Voraz
tipo GRASP con Lista Restringida de Candidatos - RCL).

Fundamento teórico:
- El Greedy determinístico siempre elige el elemento de mayor relación valor/peso
  (v_i / w_i). En instancias patológicas (como correlacionadas o donde el ítem
  más denso bloquea una mejor combinación), el greedy queda atrapado en una
  solución subóptima.
- En este algoritmo de Monte Carlo realizamos K iteraciones independientes de
  construcción. En cada paso de construcción:
    1. Identificamos todos los ítems factibles (peso <= capacidad restante).
    2. Tomamos los R mejores candidatos según su ratio beneficio/peso (RCL).
    3. Seleccionamos uno de ellos al azar (uniforme sobre los R mejores o
       con ruleta proporcional).
    4. Al agotar la capacidad o los candidatos, completamos con cualquier ítem
       factible remanente.
- Al cabo de K repeticiones, se devuelve la mejor solución encontrada.

Propiedades:
- Tipo: Monte Carlo (tiempo de corrida polinomial determinístico y acotado,
  con calidad de respuesta probabilística / aproximada).
- Complejidad Temporal: O(n log n + K * n).
  * O(n log n) para ordenar inicialmente los elementos por ratio.
  * O(n) por cada iteración de construcción factible.
- Complejidad Espacial: O(n) para almacenar los elementos, índices y selección.
"""

from __future__ import annotations

import random
from typing import Sequence, Tuple, List


def resolver(
    elems: Sequence[Tuple[int, int]],
    n: int,
    w: int,
    k_iter: int = 50,
    tam_rcl: int = 3,
    semilla: int | None = 2026,
) -> Tuple[int, List[int]]:
    """Resuelve la mochila 0/1 mediante un algoritmo de Monte Carlo (Greedy Randomizado).

    Args:
        elems: Lista de pares (peso, beneficio).
        n: Cantidad de elementos.
        w: Capacidad de la mochila.
        k_iter: Cantidad de muestras/iteraciones independientes de Monte Carlo.
        tam_rcl: Tamaño de la Restricted Candidate List (RCL). Cuántos de los mejores
                 candidatos considerar para la elección aleatoria en cada paso.
        semilla: Semilla aleatoria para reproducibilidad.

    Returns:
        (mejor_beneficio, lista_indices_seleccionados)
    """
    if n == 0 or w <= 0:
        return 0, []

    rng = random.Random(semilla)

    # Filtrar de entrada elementos cuyo peso supere w o beneficio <= 0
    candidatos_validos = [i for i in range(n) if 0 < elems[i][0] <= w and elems[i][1] > 0]
    if not candidatos_validos:
        return 0, []

    # Ordenar previamente por ratio beneficio/peso decreciente: O(n log n)
    candidatos_ordenados = sorted(
        candidatos_validos,
        key=lambda i: elems[i][1] / elems[i][0],
        reverse=True,
    )

    mejor_valor = 0
    mejor_seleccion: List[int] = []

    # Iteraciones de Monte Carlo
    for _ in range(k_iter):
        capacidad_restante = w
        valor_actual = 0
        seleccion_actual: List[int] = []

        disponibles = list(candidatos_ordenados)

        while disponibles and capacidad_restante > 0:
            # Filtrar factibles manteniendo el orden por ratio
            factibles = [i for i in disponibles if elems[i][0] <= capacidad_restante]
            if not factibles:
                break

            # Tomar los top 'tam_rcl' mejores candidatos factibles
            rcl = factibles[:tam_rcl]

            # Selección estocástica entre los mejores
            elegido = rng.choice(rcl)

            # Incluir el elemento elegido
            seleccion_actual.append(elegido)
            valor_actual += elems[elegido][1]
            capacidad_restante -= elems[elegido][0]

            # Remover el elegido de disponibles
            disponibles.remove(elegido)

        if valor_actual > mejor_valor:
            mejor_valor = valor_actual
            mejor_seleccion = seleccion_actual

    mejor_seleccion.sort()
    return mejor_valor, mejor_seleccion


if __name__ == "__main__":
    import pathlib
    import sys

    RAIZ = pathlib.Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(RAIZ))

    from comun.exacto import dinamica
    from comun.greedy import greedy
    from comun.parser_mochila import parsear_mochila

    if len(sys.argv) < 2:
        print("Uso: python p3/mochila.py <instancia.txt> [k_iteraciones] [tam_rcl] [semilla]")
        sys.exit(1)

    archivo = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    rcl = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 2026

    elems, n, w = parsear_mochila(archivo)
    valor_rnd, sel_rnd = resolver(elems, n, w, k_iter=k, tam_rcl=rcl, semilla=seed)
    valor_gr, sel_gr = greedy(elems, n, w)
    optimo = dinamica.valor_compacto(elems, n, w)

    peso_rnd = sum(elems[i][0] for i in sel_rnd)

    print(f"Instancia: {archivo} (n={n}, W={w})")
    print(f"Parámetros: K={k}, RCL={rcl}, Seed={seed}")
    print(f"Resultado Randomizado: {valor_rnd:6d}  (Elementos: {len(sel_rnd)}, Peso: {peso_rnd}/{w})")
    print(f"Resultado Greedy (TP1): {valor_gr:6d}")
    print(f"Resultado Óptimo (PD):  {optimo:6d}")
    print(f"Calidad vs Óptimo:     {valor_rnd / optimo * 100:.2f}%")
    print(f"Calidad vs Greedy:     {valor_rnd / valor_gr * 100:.2f}%")
