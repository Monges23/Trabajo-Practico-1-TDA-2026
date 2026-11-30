# Ajuste: se elimina `import parser_mochila` presente en el archivo original del TP1
# porque no se utiliza y provoca `ModuleNotFoundError` al importar este modulo
# dentro del paquete `comun.exacto` desde los scripts de P2, P3 y P4.

# Queremos meter en una mochila de capacidad W el mayor valor posible.
# Contamos con N elementos N_i = [Peso_i, Valor_i]
#
# Como siempre en un problema combinatorio vamos a tener 2 opciones:
#   - Si uso el elemento
#   - No uso el elemento
#
# Pero que nos garantiza que este elemento N_i no va mejor con otra combinacion de elementos
# que podriamos no haber considerado?
#       Lo resolvemos pensando el problema en 2 dimensiones.
#       Para este N_i elemento elijo el maximo entre mis 2 opciones, pero con una magia mas:
#           - si lo uso --> considero: Valor_i + opt(N - 1, W - Peso_i)
#           - no lo uso --> considero: opt(N - 1, W)
#
#       Esto nos garantiza que los optimos anteriores chequedos son realmente
#       la mejor opcion que podriamos considerar.

def mochila(valores: list[int], pesos:list[int], cant_elems: int, capacidad_mochila: int):
    memo: list[list[int]] = []
    for i in range(cant_elems + 1):
        memo.append([0] * (capacidad_mochila + 1))

    for elem in range(1, cant_elems + 1):
        valor_actual: int = valores[elem - 1]
        peso_actual: int = pesos[elem - 1]

        for w in range(1, capacidad_mochila + 1):
            if (peso_actual <= w):
                memo[elem][w] = max((valor_actual + memo[elem-1][w-peso_actual]), memo[elem-1][w])
            else:
                memo[elem][w] = memo[elem-1][w]

    return memo[cant_elems][capacidad_mochila]


def resolver(elems, n: int, w: int) -> tuple[int, None]:
    """Adaptador al contrato comun `comun.exacto` para la PD del TP1."""
    # Ajuste:
    # 1. Adapta la firma original `mochila(valores, pesos, cant_elems, capacidad)`
    #    del TP1 al contrato comun de `comun/parser_mochila.py` (`elems` como lista
    #    de pares `(peso, beneficio)`) usado por `p4/benchmark.py`.
    # 2. Devuelve `None` en lugar de reconstruir la seleccion para no alterar la
    #    implementacion ni los tiempos reales del algoritmo del TP1 (en P4 la
    #    optimalidad se verifica igualmente contra Programacion Lineal).
    pesos = [p for p, _ in elems]
    valores = [b for _, b in elems]
    return mochila(valores, pesos, n, w), None


def valor_compacto(elems, n: int, w: int) -> int:
    """Alias de compatibilidad para los scripts de P2 y P3."""
    # Ajuste: `p2/experimentos.py`, `p2/mochila.py`, `p3/experimentos.py` y
    # `p3/mochila.py` invocan `dinamica.valor_compacto(elems, n, w)` para obtener
    # el optimo de referencia; este adaptador delega directamente en `mochila(...)`
    # para conservar la compatibilidad del repositorio sin tocar esos puntos.
    pesos = [p for p, _ in elems]
    valores = [b for _, b in elems]
    return mochila(valores, pesos, n, w)
