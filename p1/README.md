# P1 — Sahni contra las dos cotas y el óptimo exacto

Consigna (TP2, problema 1): implementar la mochila 0/1 aproximada con el
algoritmo de Sahni (1975), ejecutarlo en instancias de distintos tamaños y, para
cada instancia, calcular la cota superior por relajación lineal, la cota
superior de Martello y Toth y la solución óptima exacta, para después comparar
los cuatro valores.

## Cómo se corre

```sh
python3 p1/experimento.py     # mide y escribe resultados/crudo/p1_corridas.csv
python3 p1/informe.py         # tablas y figuras desde ese crudo
```

`experimento.py` necesita PuLP sólo para el óptimo exacto
(`pip install -r requirements.txt`); las dos cotas y Sahni no dependen de nada.
`informe.py` necesita matplotlib. Ninguno de los dos corre código al importarse,
así que el zip de entrega se puede inspeccionar sin ejecutar nada.

## Qué genera

| Archivo | Contenido |
| --- | --- |
| `resultados/crudo/p1_corridas.csv` | una fila por cálculo: Sahni, cota LP, cota Martello-Toth, óptimo. Es la fuente de verdad |
| `resultados/tablas/p1_comparativa.csv` | los cuatro valores por instancia, con la brecha relativa de cada uno |
| `resultados/tablas/p1_resumen_por_tamano.csv` | promedios por `n`, brechas medias y tiempos medios |
| `resultados/figuras/p1_brechas.{png,pdf}` | valor/óptimo de cada cálculo contra `n` |
| `resultados/figuras/p1_tiempos.{png,pdf}` | tiempos de los cuatro cálculos contra `n`, log-log |

Las figuras son insumo del informe, que vive fuera del repo.

## Decisiones de método

- **Los cuatro valores son de la misma instancia.** Es la condición para que la
  comparación signifique algo: si cada cálculo recibiera una instancia distinta,
  la brecha medida mezclaría la calidad del algoritmo con la dificultad del caso.
- **Instancias de la distribución del TP1** (`comun.generar`), reproducibles por
  `(n, semilla)`: pesos ~ U[1,200], beneficios ~ U[1,1000], `W = 50n`. La
  consigna pide distintos tamaños, no familias correlacionadas. Las familias
  fuertemente correlacionadas debilitan la cota de relajación y merecen una
  corrida propia, no una mezcla silenciosa con estas.
- **Óptimo exacto por programación lineal entera**, que es la decisión del grupo
  para P1. `--exacto pd` cambia a programación dinámica: sirve para contrastar el
  solver, no para el informe.
- **Sin repeticiones de tiempo sobre la misma instancia:** se generan
  `--repeticiones` instancias distintas por tamaño y cada cálculo se mide
  `MEDICIONES` veces, reportando la mediana. La columna `semilla` identifica la
  instancia y `repeticion` su índice dentro del tamaño.
- **Las dos cotas se calculan sin solver.** La relajación lineal tiene forma
  cerrada O(n log n) (llenar en orden de eficiencia) y su valor coincide con el
  que devuelve PuLP; la cota de Martello y Toth es `max(UB_0, UB_1)` sobre el
  item crítico. `comun/cotas.py` documenta las dos fórmulas y sus casos borde,
  y `comun/pruebas/humo.py` verifica las invariantes
  `óptimo ≤ Martello-Toth ≤ relajación` y `Sahni ≤ Martello-Toth`.
- **El crudo puede tener celdas `omitido`, nunca vacías.** Una celda vacía se lee
  como "no se corrió", que es otra cosa que "se pasó del límite".

## Cómo se lee el resultado

- `valor/óptimo` por encima de 1 en las cotas es lo esperado: son cotas
  superiores. La pregunta que responde el informe es **cuán arriba**, y esa
  brecha se achica con `n` (en estas instancias, de ~8% a `n=5` a ~0.02% a
  `n=200`).
- `valor/óptimo` de Sahni es ≤ 1: es una aproximación. El peor caso teórico es
  1/2; en estas instancias ronda 0.93–0.99 y mejora con `n`.
- El tiempo del óptimo exacto por PL no mide al algoritmo sino al solver (armado
  del modelo + CBC), por eso queda casi plano y dos órdenes arriba de las cotas.
  Para la curva de complejidad de Sahni y de las cotas sí hay forma cerrada:
  O(n log n) por el ordenamiento.

## Qué falta

- Familias correlacionadas (débilmente, fuertemente, subset-sum) para el informe:
  requieren parámetros de generación que son una decisión aparte.
- Traza paso a paso del seguimiento (el TP pide el seguimiento de un caso chico);
  `greedy(inst, traza=[])` ya acepta la lista.
- El texto del informe, que no se genera en el repo.
