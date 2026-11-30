def sahni_mochila(items: list[tuple[int, int]], capacidad: int, k: int):
    """
    Algoritmo para aproximar por cota inferior el problema de la mochila.
    Consiste en buscar todos los subconjuntos de elementos de tamano k y 
    terminar de completarlos de manera greedy segun eficiencia.
    Garantizando un k/k+1 del valor optimo
    """

    validos = filter(lambda i: i[0] <= capacidad, items)
    ordenados = sorted(validos, key=lambda i: i[1] / i[0], reverse=True)
    m = len(ordenados)

    beneficio_max = 0
    optimo = []
    en_m = [False] * m

    def completar_greedy(peso_m: int, benef_m: int):
        nonlocal beneficio_max, optimo
        peso = peso_m
        beneficio = benef_m
        seleccion = []
        
        for idx, (p, b) in enumerate(ordenados):
            if en_m[idx]:
                seleccion.append((p, b))
            elif peso + p <= capacidad:
                peso += p
                beneficio += b
                seleccion.append((p, b))
    
        if beneficio > beneficio_max:
            beneficio_max = beneficio
            optimo = seleccion
                
    def explorar(inicio: int, tam_m: int, peso_m: int, benef_m: int):
        # para cada subconjunto desde 0 a k elems
        completar_greedy(peso_m, benef_m) 
        
        if tam_m == k:
            return
            
        for idx in range(inicio, m):
            p, b = ordenados[idx]
            if peso_m + p <= capacidad:
                en_m[idx] = True
                explorar(idx + 1, tam_m + 1, peso_m + p, benef_m + b)
                en_m[idx] = False
                    
    explorar(0, 0, 0, 0)
    return beneficio_max, optimo