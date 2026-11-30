def mochila_backtracking(objetos, capacidad):

    n = len(objetos)

    sufijo_beneficios = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        sufijo_beneficios[i] = sufijo_beneficios[i + 1] + objetos[i][1]
    mejor_beneficio = 0
    def resolver(indice, peso_actual, beneficio_actual):
        nonlocal mejor_beneficio
        if beneficio_actual > mejor_beneficio:
            mejor_beneficio = beneficio_actual
        if indice == n:
            return
        if beneficio_actual + sufijo_beneficios[indice] <= mejor_beneficio:
            return
        peso_item, benef_item = objetos[indice]
        if peso_actual + peso_item <= capacidad:
            resolver(
                indice + 1, peso_actual + peso_item, beneficio_actual + benef_item
            )
        resolver(indice + 1, peso_actual, beneficio_actual)

    resolver(0, 0, 0)
    return mejor_beneficio


def resolver(elems, n: int, w: int) -> tuple[int, None]:
    # Adapta la firma original `mochila_backtracking(objetos, capacidad)` del TP1
    #    al contrato comun de `comun/parser_mochila.py` (`resolver(elems, n, w) ->
    #    (valor, seleccion)`) utilizado por `p4/benchmark.py`.
    return mochila_backtracking(elems, w), None