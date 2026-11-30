def martello_toth_mochila(items: list[tuple[int, int]], capacidad: int):
    """
    Cota superior entera U2 de Martello y Toth para el problema de la mochila.
    Al encontrar el ítem crítico s, acota las ramas x_s = 0 (con s + 1) y
    x_s = 1 (liberando peso con s - 1), y devuelve el máximo de ambas.
    """
    validos = filter(lambda i: i[0] <= capacidad, items)
    ordenados = sorted(validos, key=lambda i: i[1] / i[0], reverse=True)
    m = len(ordenados)
    peso = 0
    beneficio = 0
    for s, (p_s, b_s) in enumerate(ordenados):
        if peso + p_s <= capacidad:
            peso += p_s
            beneficio += b_s
            continue
        residual = capacidad - peso
        # Rama x_s = 0: queda afuera el crítico y se llena el residual con s + 1
        if s + 1 < m:
            p_sig, b_sig = ordenados[s + 1]
            ub_0 = beneficio + (residual * b_sig) // p_sig
        else:
            ub_0 = beneficio
        # Rama x_s = 1: entra el crítico y se libera el faltante con s - 1
        p_ant, b_ant = ordenados[s - 1]
        faltante = p_s - residual
        ub_1 = beneficio + (b_s * p_ant - faltante * b_ant) // p_ant
        return max(ub_0, ub_1)
    return beneficio