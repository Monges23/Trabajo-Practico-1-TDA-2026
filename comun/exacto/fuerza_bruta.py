def mochila_fuerza_bruta(objetos, capacidad):
    n = len(objetos)

    def resolver(indice, peso_actual, beneficio_actual):
        if indice == n:
            if peso_actual <= capacidad:
                return beneficio_actual
            return 0
        beneficio_sin = resolver(indice + 1, peso_actual, beneficio_actual)
        beneficio_con = resolver(
            indice + 1,
            peso_actual + objetos[indice][0],
            beneficio_actual + objetos[indice][1],
        )

        return max(beneficio_sin, beneficio_con)

    return resolver(0, 0, 0)


def resolver(elems, n: int, w: int) -> tuple[int, None]:
    """Adaptador al contrato comun `comun.exacto` para la implementacion del TP1."""
    # Ajuste:
    # 1. Adapta la firma original `mochila_fuerza_bruta(objetos, capacidad)` del TP1
    #    al contrato comun de `comun/parser_mochila.py` (`resolver(elems, n, w) ->
    #    (valor, seleccion)`) utilizado por `p4/benchmark.py`.
    # 2. Devuelve `None` como seleccion para no agregar seguimiento de subconjuntos
    #    dentro de la recursion exponencial ni distorsionar los tiempos reales del TP1.
    return mochila_fuerza_bruta(elems, w), None