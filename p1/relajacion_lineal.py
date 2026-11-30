def relajacion_lineal_mochila(items: list[tuple[int, int]], capacidad: int):
    """
    Cota superior por relajación lineal (Dantzig) para el problema de la mochila.
    Permite fraccionar el primer elemento que no entra completo (ítem crítico).
    Devuelve (cota_continua, cota_entera).
    """
    validos = filter(lambda i: i[0] <= capacidad, items)
    ordenados = sorted(validos, key=lambda i: i[1] / i[0], reverse=True)
    peso = 0
    beneficio = 0
    for p, b in ordenados:
        if peso + p <= capacidad:
            peso += p
            beneficio += b
        else:
            residual = capacidad - peso
            continua = beneficio + residual * (b / p)
            entera = beneficio + (residual * b) // p
            return continua, entera
    return float(beneficio), beneficio
