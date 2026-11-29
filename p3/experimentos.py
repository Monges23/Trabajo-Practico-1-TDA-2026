"""Experimentos del P3: corre el algoritmo Randomizado (Monte Carlo),
Greedy (TP1) y Programacion Dinamica (TP1) sobre los mismos sets de `datos/`.

Genera:
- `p3/resultados/tablas/resultados_p3.csv`
- `p3/resultados/figuras/grafico_tiempos_p3.png` (curva de tiempo medida vs teoria)
- `p3/resultados/figuras/grafico_calidad_p3.png` (calidad relativa vs optimo y greedy)
"""

import argparse
import csv
import pathlib
import statistics
import sys
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from comun.exacto import dinamica
from comun.greedy import greedy
from comun.parser_mochila import parsear_mochila
from p3.mochila import resolver as resolver_rnd

FAMILIAS = {
    "uncorrelacionadas": "no correlacionada",
    "debilmente-correlacionadas": "débilmente correlacionada",
    "fuertemente-correlacionadas": "fuertemente correlacionada",
    "subset-sum": "subset-sum",
}

SALIDA_TABLAS = RAIZ / "p3" / "resultados" / "tablas"
SALIDA_FIGURAS = RAIZ / "p3" / "resultados" / "figuras"
LIMITE_UNA_CORRIDA = 2.0


def medir(funcion, reps):
    inicio = time.perf_counter()
    resultado = funcion()
    tiempos = [time.perf_counter() - inicio]
    if tiempos[0] <= LIMITE_UNA_CORRIDA:
        for _ in range(reps - 1):
            inicio = time.perf_counter()
            funcion()
            tiempos.append(time.perf_counter() - inicio)
    return resultado, statistics.median(tiempos)


def ajuste_origen(x, y):
    """Ajuste por minimos cuadrados de y = a * x (a > 0)."""
    x, y = np.array(x, float), np.array(y, float)
    return float(x @ y / (x @ x))


def correr(n_max, reps, k_iter, tam_rcl, semilla):
    filas = []
    for carpeta, nombre in FAMILIAS.items():
        archivos = sorted(
            (RAIZ / "datos" / carpeta).glob("mochila*.txt"),
            key=lambda ruta: int(ruta.stem.removeprefix("mochila")),
        )
        for ruta in archivos:
            elems, n, w = parsear_mochila(str(ruta))
            if n_max and n > n_max:
                continue

            # 1. Exacto - Programacion Dinamica
            optimo, t_pd = medir(lambda: dinamica.valor_compacto(elems, n, w), reps)

            # 2. Heuristica - Greedy del TP1
            (v_gr, sel_gr), t_gr = medir(lambda: greedy(elems, n, w), reps)

            # 3. Randomizado - Monte Carlo (P3)
            (v_rnd, sel_rnd), t_rnd = medir(
                lambda: resolver_rnd(elems, n, w, k_iter=k_iter, tam_rcl=tam_rcl, semilla=semilla),
                reps,
            )

            cociente_opt = round(v_rnd / optimo, 5) if optimo > 0 else 1.0
            cociente_gr = round(v_rnd / v_gr, 5) if v_gr > 0 else 1.0

            fila = dict(
                familia=carpeta,
                n=n,
                W=w,
                K=k_iter,
                RCL=tam_rcl,
                valor_randomizado=v_rnd,
                valor_greedy=v_gr,
                valor_optimo=optimo,
                cociente_vs_optimo=cociente_opt,
                cociente_vs_greedy=cociente_gr,
                tiempo_randomizado_s=round(t_rnd, 6),
                tiempo_greedy_s=round(t_gr, 6),
                tiempo_pd_s=round(t_pd, 6),
            )
            filas.append(fila)
            print(
                f"{carpeta:28s} n={n:4d} | RND={v_rnd:7d} GREEDY={v_gr:7d} OPT={optimo:7d} | "
                f"vs_OPT={cociente_opt*100:6.2f}% | t_RND={t_rnd:8.5f}s t_PD={t_pd:8.5f}s",
                flush=True,
            )
    return filas


def graficar(filas):
    colores = dict(zip(FAMILIAS, ["tab:blue", "tab:orange", "tab:green", "tab:red"]))

    # 1. Grafico comparativo de tiempos (Medido vs Teórico O(n^2) / O(n log n))
    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(13, 5))

    for carpeta, nombre in FAMILIAS.items():
        pts = sorted((f["n"], f["tiempo_randomizado_s"]) for f in filas if f["familia"] == carpeta)
        xs, ys = zip(*pts)

        # Ajuste teórico: K * n^2 (filtrado factibles) o n log n
        teorico = [x**2 for x in xs]
        a = ajuste_origen(teorico, ys)
        xx = np.linspace(min(xs), max(xs), 100)

        ax0.plot(xs, ys, "o-", color=colores[carpeta], label=f"medido: {nombre}")
        ax0.plot(xx, a * (xx**2), "--", color=colores[carpeta], alpha=0.6, lw=1)

    ax0.plot([], [], "k--", lw=1, label="ajuste teórico c·n²")
    ax0.set_xlabel("n (cantidad de elementos)")
    ax0.set_ylabel("Tiempo [s]")
    ax0.set_title("Randomizado (Monte Carlo): Tiempo vs n")
    ax0.legend(fontsize=7)
    ax0.grid(alpha=0.3)

    # Comparación de tiempos: Randomizado vs Greedy vs Dinámica (en escala log)
    # Tomamos el promedio entre familias por tamaño de n
    ns = sorted(list(set(f["n"] for f in filas)))
    t_rnd_prom = [statistics.mean(f["tiempo_randomizado_s"] for f in filas if f["n"] == n) for n in ns]
    t_gr_prom = [statistics.mean(f["tiempo_greedy_s"] for f in filas if f["n"] == n) for n in ns]
    t_pd_prom = [statistics.mean(f["tiempo_pd_s"] for f in filas if f["n"] == n) for n in ns]

    ax1.plot(ns, t_rnd_prom, "o-", color="purple", label="Randomizado (K=50)")
    ax1.plot(ns, t_gr_prom, "s--", color="green", label="Greedy (TP1)")
    ax1.plot(ns, t_pd_prom, "^-.", color="red", label="Prog. Dinámica (Exacto)")
    ax1.set_yscale("log")
    ax1.set_xlabel("n (cantidad de elementos)")
    ax1.set_ylabel("Tiempo promedio [s] (Escala Log)")
    ax1.set_title("Comparativa de Tiempos (Escala Log)")
    ax1.legend(fontsize=8)
    ax1.grid(alpha=0.3, which="both")

    fig.tight_layout()
    fig.savefig(SALIDA_FIGURAS / "grafico_tiempos_p3.png", dpi=150)
    plt.close(fig)

    # 2. Grafico de Calidad de Solución
    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(13, 5))
    marcadores = dict(zip(FAMILIAS, ["o", "s", "^", "D"]))

    for carpeta, nombre in FAMILIAS.items():
        pts = sorted((f["n"], f["cociente_vs_optimo"]) for f in filas if f["familia"] == carpeta)
        xs, ys = zip(*pts)
        ax0.plot(xs, ys, marker=marcadores[carpeta], color=colores[carpeta], label=nombre, alpha=0.8)

    ax0.axhline(1.0, color="black", linestyle="--", alpha=0.5, label="Óptimo (1.0)")
    ax0.set_xlabel("n (cantidad de elementos)")
    ax0.set_ylabel("Valor Randomizado / Óptimo")
    ax0.set_title("Calidad vs Óptimo por Familia")
    ax0.set_ylim(0.90, 1.02)
    ax0.legend(fontsize=7)
    ax0.grid(alpha=0.3)

    # Comparación de calidad: Randomizado vs Greedy respecto al Óptimo
    cociente_rnd = [statistics.mean(f["cociente_vs_optimo"] for f in filas if f["n"] == n) for n in ns]
    cociente_greedy = [
        statistics.mean(f["valor_greedy"] / f["valor_optimo"] for f in filas if f["n"] == n)
        for n in ns
    ]

    ax1.plot(ns, cociente_rnd, "o-", color="purple", label="Randomizado / Óptimo")
    ax1.plot(ns, cociente_greedy, "s--", color="green", label="Greedy / Óptimo")
    ax1.axhline(1.0, color="black", linestyle="--", alpha=0.5, label="Óptimo")
    ax1.set_xlabel("n (cantidad de elementos)")
    ax1.set_ylabel("Calidad relativa al Óptimo")
    ax1.set_title("Calidad Promedio: Randomizado vs Greedy")
    ax1.legend(fontsize=8)
    ax1.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(SALIDA_FIGURAS / "grafico_calidad_p3.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-max", type=int, default=None, help="no correr instancias con n mayor")
    parser.add_argument("--reps", type=int, default=3, help="repeticiones por medicion (mediana)")
    parser.add_argument("--k-iter", type=int, default=50, help="iteraciones de Monte Carlo")
    parser.add_argument("--tam-rcl", type=int, default=3, help="tamano de la RCL")
    parser.add_argument("--semilla", type=int, default=2026, help="semilla aleatoria")
    args = parser.parse_args()

    SALIDA_TABLAS.mkdir(parents=True, exist_ok=True)
    SALIDA_FIGURAS.mkdir(parents=True, exist_ok=True)

    print(f"Ejecutando experimentos P3 con K={args.k_iter}, RCL={args.tam_rcl}, reps={args.reps}...")
    filas = correr(args.n_max, args.reps, args.k_iter, args.tam_rcl, args.semilla)

    archivo_csv = SALIDA_TABLAS / "resultados_p3.csv"
    with open(archivo_csv, "w", newline="", encoding="utf-8") as arch:
        escritor = csv.DictWriter(arch, fieldnames=filas[0].keys())
        escritor.writeheader()
        escritor.writerows(filas)

    graficar(filas)
    print(f"\nResultados guardados exitosamente en:\n - {archivo_csv}\n - {SALIDA_FIGURAS}")
