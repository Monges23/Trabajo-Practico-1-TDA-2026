"""
Benchmark de complejidad y calidad para el Problema 1 del TP2.

Compara empíricamente los cuatro valores solicitados sobre exactamente las
mismas instancias en `tp2/data/mochila*.txt`:

  1. `sahni_mochila` (`p1/sahni.py`) — esquema A_k, O(n^(k+1)) para k >= 1
     (O(n log n) para k = 0).
  2. `relajacion_lineal_mochila` (`p1/relajacion_lineal.py`) — cota superior de
     Dantzig (continua y entera), O(n log n).
  3. `martello_toth_mochila` (`p1/martelo_toth.py`) — cota superior entera U2
     de Martello y Toth, O(n log n).
  4. `resolver_mochila` (`comun/exacto/programacion_lineal.py`) — óptimo exacto
     mediante programación lineal entera (PuLP / CBC).

Para el ajuste por cuadrados mínimos se utiliza `np.polyfit` (regresión lineal
sobre el trabajo teórico f(n)), sin requerir `scipy` ni `seaborn`.

Uso:
    python3 comun/benchmark.py
    python3 comun/benchmark.py --k 2 --tamanos 100,200,500
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
import time
from pathlib import Path
from typing import Any, Callable

import matplotlib

matplotlib.use("Agg")
import numpy as np
from matplotlib import pyplot as plt

try:
    import seaborn as sns

    sns.set_theme()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
TP2_DIR = BASE_DIR.parent

if str(TP2_DIR) not in sys.path:
    sys.path.insert(0, str(TP2_DIR))

from comun.parser_mochila import parsear_mochila  # noqa: E402
from p1.martelo_toth import martello_toth_mochila  # noqa: E402
from p1.relajacion_lineal import relajacion_lineal_mochila  # noqa: E402
from p1.sahni import sahni_mochila  # noqa: E402


def _cargar_resolver_mochila() -> Callable[..., tuple[int, list[int], float, float]]:
    """Carga `programacion_lineal.py` sin ejecutar `comun/exacto/__init__.py`."""
    ruta = BASE_DIR / "exacto" / "programacion_lineal.py"
    spec = importlib.util.spec_from_file_location("tp2_programacion_lineal", ruta)
    if spec is None or spec.loader is None:
        raise ImportError(f"No se pudo cargar {ruta}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.resolver_mochila


resolver_mochila = _cargar_resolver_mochila()

DATA_DIR = TP2_DIR / "data"
OUT_DIR = TP2_DIR / "p1" / "resultados" / "benchmark"


def parsear_tamanos(valor: str | None) -> set[int] | None:
    """Convierte una lista separada por comas (ej. '100,200') en conjunto de enteros."""
    if not valor:
        return None
    tamanos: set[int] = set()
    for parte in valor.split(","):
        texto = parte.strip()
        if not texto:
            continue
        if not texto.isdigit():
            raise ValueError(f"Tamaño inválido en --tamanos: {texto!r}")
        tamanos.add(int(texto))
    return tamanos or None


def descubrir_instancias(
    data_dir: Path,
    filtro_tamanos: set[int] | None = None,
) -> dict[int, tuple[int, list[tuple[int, int]], list[int], list[int]]]:
    """Carga archivos `mochilaN.txt` como n -> (cap, elems, pesos, benef)."""
    if not data_dir.is_dir():
        raise FileNotFoundError(f"No existe el directorio de datos: {data_dir}")

    instancias: dict[int, tuple[int, list[tuple[int, int]], list[int], list[int]]] = {}
    for archivo in sorted(data_dir.glob("mochila*.txt")):
        sufijo = archivo.stem[len("mochila") :]
        if not sufijo.isdigit():
            continue
        n = int(sufijo)
        if filtro_tamanos is not None and n not in filtro_tamanos:
            continue

        elems, n_archivo, cap = parsear_mochila(str(archivo))
        if n_archivo != n:
            raise RuntimeError(
                f"{archivo.name}: declara {n_archivo} elementos pero el nombre indica {n}."
            )
        pesos = [p for p, _ in elems]
        benef = [b for _, b in elems]
        instancias[n] = (cap, elems, pesos, benef)

    if not instancias:
        raise FileNotFoundError(
            f"No se encontraron instancias válidas en {data_dir} "
            "(se esperan archivos mochilaN.txt)."
        )
    return instancias


def medir_funcion(
    fn: Callable[..., Any],
    args: tuple[Any, ...],
    runs: int,
) -> tuple[Any, float]:
    """Ejecuta `fn(*args)` `runs` veces secuencialmente y devuelve (resultado, promedio_s)."""
    if runs < 1:
        raise ValueError("La cantidad de corridas debe ser al menos 1.")
    total = 0.0
    resultado = None
    for _ in range(runs):
        inicio = time.perf_counter()
        resultado = fn(*args)
        total += time.perf_counter() - inicio
    return resultado, total / runs


def medir_pl(
    cap: int,
    pesos: list[int],
    benef: list[int],
    runs: int,
) -> tuple[int, float, float, float]:
    """Ejecuta PuLP `resolver_mochila` `runs` veces y promedia tiempos total, modelo y solver."""
    if runs < 1:
        raise ValueError("La cantidad de corridas debe ser al menos 1.")
    t_total_acum = 0.0
    t_modelo_acum = 0.0
    t_solver_acum = 0.0
    val_opt = 0
    for _ in range(runs):
        inicio = time.perf_counter()
        val_opt, _, t_modelo, t_solver = resolver_mochila(cap, pesos, benef)
        t_total_acum += time.perf_counter() - inicio
        t_modelo_acum += t_modelo
        t_solver_acum += t_solver
    return (
        val_opt,
        t_total_acum / runs,
        t_modelo_acum / runs,
        t_solver_acum / runs,
    )


def guardar_tiempos_csv(
    path: Path,
    sizes: np.ndarray,
    instancias: dict[int, tuple[int, list[tuple[int, int]], list[int], list[int]]],
    tiempos: dict[int, float],
) -> None:
    """Guarda tiempos promedio simples por tamaño."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["N", "capacidad_W", "tiempo_promedio_seg"])
        for n in sizes:
            cap = instancias[int(n)][0]
            writer.writerow([int(n), cap, tiempos[int(n)]])


def guardar_tiempos_pl_csv(
    path: Path,
    sizes: np.ndarray,
    instancias: dict[int, tuple[int, list[tuple[int, int]], list[int], list[int]]],
    tiempos_pl: dict[int, tuple[float, float, float]],
) -> None:
    """Guarda el desglose de tiempos de programación lineal (total, modelo, solver)."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["N", "capacidad_W", "tiempo_total_seg", "tiempo_modelo_seg", "tiempo_solver_seg"]
        )
        for n in sizes:
            cap = instancias[int(n)][0]
            t_tot, t_mod, t_sol = tiempos_pl[int(n)]
            writer.writerow([int(n), cap, t_tot, t_mod, t_sol])


def ajustar_y_graficar(
    *,
    out_dir: Path,
    nombre_archivo: str,
    titulo: str,
    sizes: np.ndarray,
    trabajo: np.ndarray,
    tiempos: dict[int, float],
    etiqueta_ajuste: str,
    color_ajuste: str = "r",
) -> tuple[float, float, float]:
    """Ajusta y = c1 * trabajo + c2 por cuadrados mínimos y guarda el gráfico."""
    y = np.array([tiempos[int(n)] for n in sizes], dtype=float)

    fig, ax = plt.subplots()
    ax.plot(sizes, y, marker="o", label="Medición")

    if len(sizes) >= 2:
        c1, c2 = np.polyfit(trabajo, y, 1)
        y_ajustada = c1 * trabajo + c2
        error_cuadratico = float(np.sum((y_ajustada - y) ** 2))
        ax.plot(sizes, y_ajustada, "--", color=color_ajuste, label=etiqueta_ajuste)
    else:
        c1 = float("nan")
        c2 = float("nan")
        error_cuadratico = float("nan")

    ax.set_title(titulo)
    ax.set_xlabel("Tamaño de entrada (n)")
    ax.set_ylabel("Tiempo de ejecución (s)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.savefig(out_dir / nombre_archivo, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return float(c1), float(c2), error_cuadratico


def graficar_pl(
    *,
    out_dir: Path,
    sizes: np.ndarray,
    tiempos_pl: dict[int, tuple[float, float, float]],
) -> None:
    """Grafica tiempos total, armado de modelo y solver CBC para programación lineal."""
    fig, ax = plt.subplots()
    ax.plot(
        sizes,
        [tiempos_pl[int(n)][0] for n in sizes],
        marker="o",
        label="Total PL",
    )
    ax.plot(
        sizes,
        [tiempos_pl[int(n)][1] for n in sizes],
        marker="s",
        linestyle="--",
        label="Armado de modelo",
    )
    ax.plot(
        sizes,
        [tiempos_pl[int(n)][2] for n in sizes],
        marker="^",
        linestyle=":",
        label="Solver CBC",
    )
    ax.set_title("Programación lineal exacta (PuLP / CBC)")
    ax.set_xlabel("Tamaño de entrada (n)")
    ax.set_ylabel("Tiempo de ejecución (s)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.savefig(out_dir / "grafico_programacion_lineal.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def graficar_comparacion_tiempos(
    *,
    out_dir: Path,
    sizes: np.ndarray,
    series: list[tuple[str, dict[int, float]]],
) -> None:
    """Grafica los cuatro métodos juntos en escala log-log."""
    fig, ax = plt.subplots()
    for etiqueta, tiempos in series:
        ax.plot(sizes, [tiempos[int(n)] for n in sizes], marker="o", label=etiqueta)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("P1: comparación de tiempos (mismas instancias)")
    ax.set_xlabel("Tamaño de entrada (n)")
    ax.set_ylabel("Tiempo de ejecución (s)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.savefig(out_dir / "grafico_comparacion_tiempos.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def graficar_comparacion_valores(
    *,
    out_dir: Path,
    sizes: np.ndarray,
    ratios: dict[str, dict[int, float]],
    k: int,
) -> None:
    """Grafica la relación valor / óptimo exacto de Sahni, Martello-Toth y LP."""
    fig, ax = plt.subplots()
    etiquetas = [
        ("sahni", f"Sahni (k={k})"),
        ("martello_toth", "Cota Martello-Toth (U2)"),
        ("lp_entera", "Cota relajación lineal entera"),
    ]
    for clave, etiqueta in etiquetas:
        ax.plot(sizes, [ratios[clave][int(n)] for n in sizes], marker="o", label=etiqueta)
    ax.axhline(1.0, color="black", linewidth=0.9, linestyle="--", label="Óptimo exacto (1.0)")
    ax.set_title("P1: calidad relativa respecto del óptimo exacto (valor / óptimo)")
    ax.set_xlabel("Tamaño de entrada (n)")
    ax.set_ylabel("valor / óptimo")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.savefig(out_dir / "grafico_comparacion_valores.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Benchmark de P1 (Sahni, cotas superiores y PL exacta)."
    )
    parser.add_argument(
        "--k",
        type=int,
        default=1,
        help="Parámetro k >= 0 para sahni_mochila (por defecto: 1).",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=3,
        help="Corridas por tamaño para Sahni y PL (por defecto: 3).",
    )
    parser.add_argument(
        "--runs-cotas",
        type=int,
        default=20,
        help="Corridas por tamaño para las cotas rápidas O(n log n) (por defecto: 20).",
    )
    parser.add_argument(
        "--tamanos",
        type=str,
        default=None,
        help="Subconjunto opcional de tamaños separados por coma, ej. 100,200,500.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help=f"Directorio de instancias mochila*.txt (por defecto: {DATA_DIR}).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=OUT_DIR,
        help=f"Directorio de salida para CSV y gráficos (por defecto: {OUT_DIR}).",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = construir_parser().parse_args(argv)
    if args.k < 0:
        raise ValueError("--k debe ser mayor o igual a 0.")

    filtro_tamanos = parsear_tamanos(args.tamanos)
    instancias = descubrir_instancias(args.data_dir, filtro_tamanos)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    sizes = np.array(sorted(instancias), dtype=int)
    print(f"Instancias: {args.data_dir} (mochila*.txt)")
    print(f"Tamaños medidos: {[int(n) for n in sizes]}")
    print(f"Sahni k={args.k} | corridas={args.runs} | corridas cotas={args.runs_cotas}")
    print(f"Salida: {args.out_dir}\n")

    tiempos_sahni: dict[int, float] = {}
    tiempos_lp: dict[int, float] = {}
    tiempos_mt: dict[int, float] = {}
    tiempos_pl: dict[int, tuple[float, float, float]] = {}
    ratios: dict[str, dict[int, float]] = {
        "sahni": {},
        "martello_toth": {},
        "lp_entera": {},
    }
    filas_comparativa: list[dict[str, Any]] = []

    for n_np in sizes:
        n = int(n_np)
        cap, elems, pesos, benef = instancias[n]

        (val_sahni, sel_sahni), t_sahni = medir_funcion(
            sahni_mochila, (elems, cap, args.k), args.runs
        )
        (lp_cont, lp_ent), t_lp = medir_funcion(
            relajacion_lineal_mochila, (elems, cap), args.runs_cotas
        )
        val_mt, t_mt = medir_funcion(
            martello_toth_mochila, (elems, cap), args.runs_cotas
        )
        val_opt, t_pl_total, t_pl_modelo, t_pl_solver = medir_pl(
            cap, pesos, benef, args.runs
        )

        # Invariantes de factibilidad, ordenamiento de cotas y garantía de Sahni.
        assert sum(p for p, _ in sel_sahni) <= cap, f"Sahni infactible en n={n}"
        assert sum(b for _, b in sel_sahni) == val_sahni, f"Beneficio inconsistente en n={n}"
        assert val_sahni <= val_opt <= val_mt <= lp_ent, (
            f"Orden inválido en n={n}: sahni={val_sahni}, opt={val_opt}, "
            f"mt={val_mt}, lp_ent={lp_ent}"
        )
        assert lp_ent <= lp_cont + 1e-9, (
            f"LP entera ({lp_ent}) > LP continua ({lp_cont}) en n={n}"
        )
        if args.k >= 1 and val_opt > 0:
            cota_teorica = (args.k / (args.k + 1)) * val_opt
            assert val_sahni > cota_teorica, (
                f"Garantía de Sahni violada en n={n}: {val_sahni} <= {cota_teorica}"
            )

        tiempos_sahni[n] = t_sahni
        tiempos_lp[n] = t_lp
        tiempos_mt[n] = t_mt
        tiempos_pl[n] = (t_pl_total, t_pl_modelo, t_pl_solver)

        if val_opt > 0:
            r_sahni = val_sahni / val_opt
            r_mt = val_mt / val_opt
            r_lp = lp_ent / val_opt
        else:
            r_sahni = r_mt = r_lp = float("nan")

        ratios["sahni"][n] = r_sahni
        ratios["martello_toth"][n] = r_mt
        ratios["lp_entera"][n] = r_lp

        filas_comparativa.append(
            {
                "N": n,
                "capacidad_W": cap,
                "k": args.k,
                "sahni": val_sahni,
                "optimo_pl": val_opt,
                "martello_toth": val_mt,
                "lp_entera": lp_ent,
                "lp_continua": round(lp_cont, 4),
                "ratio_sahni": round(r_sahni, 6),
                "ratio_martello_toth": round(r_mt, 6),
                "ratio_lp_entera": round(r_lp, 6),
                "t_sahni_s": t_sahni,
                "t_martello_toth_s": t_mt,
                "t_lp_s": t_lp,
                "t_pl_total_s": t_pl_total,
                "t_pl_modelo_s": t_pl_modelo,
                "t_pl_solver_s": t_pl_solver,
            }
        )

        print(
            f"  n={n:4d} W={cap:6d} | "
            f"Sahni={val_sahni:7d} ({r_sahni:.5f}) <= Opt={val_opt:7d} <= "
            f"MT={val_mt:7d} ({r_mt:.5f}) <= LP={lp_ent:7d} ({r_lp:.5f}) | "
            f"t_sahni={t_sahni:.4f}s t_mt={t_mt*1e3:.3f}ms t_lp={t_lp*1e3:.3f}ms t_pl={t_pl_total:.4f}s"
        )

    # Escritura de CSVs.
    comparativa_path = args.out_dir / "comparativa_valores.csv"
    with comparativa_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(filas_comparativa[0].keys()))
        writer.writeheader()
        writer.writerows(filas_comparativa)

    guardar_tiempos_csv(args.out_dir / "tiempos_sahni.csv", sizes, instancias, tiempos_sahni)
    guardar_tiempos_csv(
        args.out_dir / "tiempos_relajacion_lineal.csv", sizes, instancias, tiempos_lp
    )
    guardar_tiempos_csv(
        args.out_dir / "tiempos_martello_toth.csv", sizes, instancias, tiempos_mt
    )
    guardar_tiempos_pl_csv(
        args.out_dir / "tiempos_programacion_lineal.csv", sizes, instancias, tiempos_pl
    )

    # Ajustes teóricos y gráficos individuales.
    sizes_f = sizes.astype(float)
    trabajo_nlogn = sizes_f * np.log2(sizes_f)
    if args.k == 0:
        trabajo_sahni = trabajo_nlogn
        modelo_sahni = "c1*n*log2(n) + c2"
        etiqueta_sahni = "Ajuste $O(n \\log n)$"
        titulo_sahni = "Sahni ($k=0$) — ajuste $O(n \\log n)$"
    else:
        trabajo_sahni = sizes_f ** (args.k + 1)
        modelo_sahni = f"c1*n^{args.k + 1} + c2"
        etiqueta_sahni = f"Ajuste $O(n^{{{args.k + 1}}})$"
        titulo_sahni = f"Sahni ($k={args.k}$) — ajuste $O(n^{{{args.k + 1}}})$"

    c1_s, c2_s, err_s = ajustar_y_graficar(
        out_dir=args.out_dir,
        nombre_archivo="grafico_sahni.png",
        titulo=titulo_sahni,
        sizes=sizes,
        trabajo=trabajo_sahni,
        tiempos=tiempos_sahni,
        etiqueta_ajuste=etiqueta_sahni,
        color_ajuste="r",
    )
    c1_lp, c2_lp, err_lp = ajustar_y_graficar(
        out_dir=args.out_dir,
        nombre_archivo="grafico_relajacion_lineal.png",
        titulo="Relajación lineal (Dantzig) — ajuste $O(n \\log n)$",
        sizes=sizes,
        trabajo=trabajo_nlogn,
        tiempos=tiempos_lp,
        etiqueta_ajuste="Ajuste $O(n \\log n)$",
        color_ajuste="g",
    )
    c1_mt, c2_mt, err_mt = ajustar_y_graficar(
        out_dir=args.out_dir,
        nombre_archivo="grafico_martello_toth.png",
        titulo="Martello y Toth ($U_2$) — ajuste $O(n \\log n)$",
        sizes=sizes,
        trabajo=trabajo_nlogn,
        tiempos=tiempos_mt,
        etiqueta_ajuste="Ajuste $O(n \\log n)$",
        color_ajuste="m",
    )

    resumen_ajustes = [
        {
            "algoritmo": f"sahni_k{args.k}",
            "modelo": modelo_sahni,
            "c1": c1_s,
            "c2": c2_s,
            "error_cuadratico": err_s,
        },
        {
            "algoritmo": "relajacion_lineal",
            "modelo": "c1*n*log2(n) + c2",
            "c1": c1_lp,
            "c2": c2_lp,
            "error_cuadratico": err_lp,
        },
        {
            "algoritmo": "martello_toth",
            "modelo": "c1*n*log2(n) + c2",
            "c1": c1_mt,
            "c2": c2_mt,
            "error_cuadratico": err_mt,
        },
    ]

    resumen_path = args.out_dir / "resumen_ajustes.csv"
    with resumen_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["algoritmo", "modelo", "c1", "c2", "error_cuadratico"]
        )
        writer.writeheader()
        writer.writerows(resumen_ajustes)

    # Gráficos comparativos y de PL.
    graficar_pl(out_dir=args.out_dir, sizes=sizes, tiempos_pl=tiempos_pl)
    graficar_comparacion_tiempos(
        out_dir=args.out_dir,
        sizes=sizes,
        series=[
            (f"Sahni (k={args.k})", tiempos_sahni),
            ("Relajación lineal", tiempos_lp),
            ("Martello y Toth (U2)", tiempos_mt),
            ("PL exacta (PuLP/CBC)", {n: t[0] for n, t in tiempos_pl.items()}),
        ],
    )
    graficar_comparacion_valores(
        out_dir=args.out_dir,
        sizes=sizes,
        ratios=ratios,
        k=args.k,
    )

    print("\nResumen de ajustes:")
    for fila in resumen_ajustes:
        print(
            f"  {fila['algoritmo']:20s} {fila['modelo']:20s} "
            f"c1={fila['c1']:.3e}  c2={fila['c2']:.3e}  error={fila['error_cuadratico']:.3e}"
        )


if __name__ == "__main__":
    main()
