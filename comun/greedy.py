def mochila_greedy(objetos, capacidad):
    result = []
    peso_contador = 0
    beneficio_total = 0

    objetos.sort(key=lambda x: x[1] / x[0], reverse=True)

    elemento_critico = None

    for objeto in objetos:
        peso, beneficio = objeto

        if peso_contador + peso <= capacidad:
            peso_contador += peso
            beneficio_total += beneficio
            result.append(objeto)
        else:
            elemento_critico = objeto
            break

    if elemento_critico is not None:
        beneficio_critico = elemento_critico[1]
        # Ajuste: se verifica que el elemento critico entre por si solo en la mochila
        # para evitar devolver una solucion infactible cuando su peso supera `capacidad`.
        if elemento_critico[0] <= capacidad and beneficio_critico > beneficio_total:
            result = [elemento_critico]
            beneficio_total = beneficio_critico

    return result, beneficio_total


def greedy(elems, n: int, w: int) -> tuple[int, list[tuple[int, int]]]:
    """Adaptador al contrato comun de TP2 para `mochila_greedy` del TP1."""
    # Ajuste:
    # 1. Adapta la firma y el orden de retorno de `(result, beneficio_total)` a
    #    `(beneficio_total, seleccion)`, esperado por los benchmarks de P3 y P4.
    # 2. Pasa una copia (`list(elems)`) porque `mochila_greedy` ordena `objetos`
    #    in-place (`objetos.sort(...)`): sin copiarla, en benchmarks con multiples
    #    repeticiones la segunda corrida recibiria la lista ya ordenada (falseando
    #    el tiempo de ordenamiento) y alteraria el orden de `elems` para los
    #    algoritmos posteriores.
    result, beneficio_total = mochila_greedy(list(elems), w)
    return beneficio_total, result
