"""
Benchmark comparativo global para el Problema 4 del TP2.

Compara en los rangos posibles los tiempos de ejecución de los ocho algoritmos
desarrollados en los TPs 1 y 2 sobre exactamente las mismas instancias, junto
con las cotas superiores (relajación lineal y Martello-Toth) para evaluar la
calidad de las aproximaciones:

  1. Fuerza bruta             (`comun/exacto/fuerza_bruta.py`)
  2. Backtracking             (`comun/exacto/backtracking.py`)
  3. Greedy (aprox. 1/2)      (`comun/greedy.py`)
  4. Programación dinámica    (`comun/exacto/dinamica.py`)
  5. Programación lineal      (`comun/exacto/programacion_lineal.py`)
  6. Aproximado 1 (Sahni)     (`p1/sahni.py`, con parámetro k fijo)
  7. Aproximado 2 (FPTAS)     (`p2/mochila.py`, con épsilon fijo)
  8. Randomizado propio (P3)  (`p3/randomizado.py` o `p3/mochila.py`, si existe)

Uso (desde la raíz de `tp2/`):
    .venv/bin/python p4/benchmark.py
    .venv/bin/python p4/benchmark.py --k 1 --epsilon 0.1 --max-n-fb 22 --max-n-bt 40
"""

from __future__ import annotations

import argparse
import csv
import importlib
import math
import signal
import sys
import time
from pathlib import Path
from typing import Any, Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    import seaborn as sns

    sns.set_theme()
except ImportError:
    pass

TP2_DIR = Path(__file__).resolve().parents[1]
if str(TP2_DIR) not in sys.path:
    sys.path.insert(0, str(TP2_DIR))

from comun.exacto import backtracking, dinamica, fuerza_bruta  # noqa: E402
from comun.exacto.programacion_lineal import resolver_mochila  # noqa: E402
from comun.greedy import greedy  # noqa: E402
from comun.parser_mochila import parsear_mochila  # noqa: E402
from p1.martelo_toth import martello_toth_mochila  # noqa: E402
from p1.relajacion_lineal import relajacion_lineal_mochila  # noqa: E402
from p1.sahni import sahni_mochila  # noqa: E402
from p2.mochila import resolver as resolver_fptas  # noqa: E402

DATA_DIR = TP2_DIR / "datos"
OUT_DIR = TP2_DIR / "p4" / "resultados"

ALGORITMOS_TIEMPOS = (
    "fuerza_bruta",
    "backtracking",
    "greedy",
    "pd_tradicional",
    "programacion_lineal",
    "sahni",
    "fptas",
    "randomizado",
)

ALGORITMOS_APROXIMADOS = (
    "greedy",
    "sahni",
    "fptas",
    "randomizado",
)

ETIQUETAS = {
    "fuerza_bruta": "Fuerza bruta",
    "backtracking": "Backtracking",
    "greedy": "Greedy (1/2)",
    "pd_tradicional": "PD tradicional",
    "programacion_lineal": "PL exacta (PuLP/CBC)",
    "sahni": "Sahni (P1)",
    "fptas": "FPTAS (P2)",
    "randomizado": "Randomizado (P3)",
}

ESTILOS_TIEMPOS = {
    "fuerza_bruta": {"marker": "x", "linestyle": "-"},
    "backtracking": {"marker": "+", "linestyle": "-"},
    "greedy": {"marker": "v", "linestyle": "--"},
    "pd_tradicional": {"marker": "s", "linestyle": "-"},
    "programacion_lineal": {"marker": "d", "linestyle": "-"},
    "sahni": {"marker": "o", "linestyle": "-."},
    "fptas": {"marker": "^", "linestyle": "-."},
    "randomizado": {"marker": "*", "linestyle": ":"},
}


class TimeoutAlgoritmo(Exception):
    """Excepción interna para interrumpir ejecuciones que superan el límite."""


def _cargar_randomizado() -> tuple[Callable[..., Any] | None, str | None]:
    """Busca `resolver(elems, n, w)` en `p3/randomizado.py` o `p3/mochila.py`."""
    for nombre_modulo in ("p3.randomizado", "p3.mochila"):
        try:
            modulo = importlib.import_module(nombre_modulo)
        except ModuleNotFoundError as exc:
            if exc.name in (nombre_modulo, "p3"):
                continue
            raise
        resolver_fn = getattr(modulo, "resolver", None)
        if callable(resolver_fn):
            return resolver_fn, nombre_modulo
    return None, None


def parsear_tamanos(valor: str | None) -> set[int] | None:
    """Convierte una lista separada por comas (ej. '10,15,20') en conjunto de enteros."""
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


def tiene_instancias_mochila(directorio: Path) -> bool:
    """Indica si `directorio` contiene archivos directos `mochila<N>.txt`."""
    if not directorio.is_dir():
        return False
    return any(
        archivo.stem[len("mochila") :].isdigit()
        for archivo in directorio.glob("mochila*.txt")
    )


def descubrir_instancias(
    data_dir: Path,
    filtro_tamanos: set[int] | None = None,
) -> dict[int, tuple[int, list[tuple[int, int]], list[int], list[int]]]:
    """Carga archivos `mochilaN.txt` como n -> (w, elems, pesos, benef)."""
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

        elems, n_archivo, w = parsear_mochila(str(archivo))
        if n_archivo != n:
            raise RuntimeError(
                f"{archivo.name}: declara {n_archivo} elementos pero el nombre indica {n}."
            )
        pesos = [p for p, _ in elems]
        benef = [b for _, b in elems]
        instancias[n] = (w, elems, pesos, benef)

    if not instancias:
        raise FileNotFoundError(
            f"No se encontraron instancias válidas en {data_dir} "
            "(se esperan archivos mochilaN.txt)."
        )
    return instancias


def _llamar_con_timeout(fn: Callable[[], Any], timeout_s: int) -> tuple[Any, float]:
    """Ejecuta `fn()` midiendo tiempo con `perf_counter` y corte opcional por SIGALRM."""
    if timeout_s <= 0 or not hasattr(signal, "SIGALRM"):
        inicio = time.perf_counter()
        resultado = fn()
        return resultado, time.perf_counter() - inicio

    def _manejador(signum: int, frame: Any) -> None:
        raise TimeoutAlgoritmo()

    previo = signal.signal(signal.SIGALRM, _manejador)
    signal.alarm(timeout_s)
    try:
        inicio = time.perf_counter()
        resultado = fn()
        duracion = time.perf_counter() - inicio
        return resultado, duracion
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previo)


def medir_algoritmo(
    fn: Callable[[], Any],
    *,
    runs: int,
    timeout_s: int = 0,
    umbral_corte_s: float = 5.0,
) -> tuple[str, Any, float | None]:
    """Mide `fn()` hasta `runs` veces y devuelve `(estado, resultado, tiempo_promedio_s)`."""
    if runs < 1:
        raise ValueError("La cantidad de corridas debe ser al menos 1.")

    acumulado = 0.0
    completadas = 0
    ultimo_res = None

    try:
        for _ in range(runs):
            ultimo_res, duracion = _llamar_con_timeout(fn, timeout_s)
            acumulado += duracion
            completadas += 1
            if duracion > umbral_corte_s:
                break
    except TimeoutAlgoritmo:
        return "timeout", None, None

    return "ok", ultimo_res, acumulado / completadas


def _verificar_factibilidad(
    elems: list[tuple[int, int]],
    capacidad: int,
    valor: int,
    seleccion: Any,
    nombre: str,
) -> None:
    """Valida que la selección sea factible y sume el beneficio reportado."""
    # Ajuste: los algoritmos exactos del TP1 (fuerza bruta, backtracking y PD)
    # devuelven solo el beneficio optimo sin reconstruir la seleccion (`None`),
    # para medir sus tiempos reales sin overhead extra; su correccion queda
    # verificada contra el optimo de Programacion Lineal en el bucle principal.
    if seleccion is None:
        return
    if not seleccion:
        assert valor == 0, f"{nombre} devolvió valor {valor} con selección vacía"
        return

    primero = seleccion[0]
    if isinstance(primero, tuple):
        peso_total = sum(p for p, _ in seleccion)
        benef_total = sum(b for _, b in seleccion)
    else:
        peso_total = sum(elems[i][0] for i in seleccion)
        benef_total = sum(elems[i][1] for i in seleccion)

    assert peso_total <= capacidad, (
        f"{nombre} excedió la capacidad: {peso_total} > {capacidad}"
    )
    assert benef_total == valor, (
        f"{nombre} inconsistente: suma de selección {benef_total} != valor {valor}"
    )


def _ratio_seguro(numerador: int, denominador: int) -> float | str:
    if denominador <= 0:
        return "omitido"
    return round(numerador / denominador, 6)


def escribir_csv_dict(path: Path, fieldnames: list[str], filas: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(filas)


def _graficar_tiempos_en_eje(
    ax: Any,
    filas_por_alg: dict[str, list[tuple[int, float]]],
    titulo: str,
) -> None:
    for alg in ALGORITMOS_TIEMPOS:
        puntos = filas_por_alg.get(alg, [])
        if not puntos:
            continue
        ns = [p[0] for p in puntos]
        ts = [max(p[1], 1e-9) for p in puntos]
        estilo = ESTILOS_TIEMPOS[alg]
        ax.plot(
            ns,
            ts,
            marker=estilo["marker"],
            linestyle=estilo["linestyle"],
            label=ETIQUETAS[alg],
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title(titulo)
    ax.set_xlabel("Tamaño de entrada (n)")
    ax.set_ylabel("Tiempo de ejecución (s)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=7)


def _graficar_calidad_en_eje(
    ax: Any,
    filas_calidad: list[dict[str, Any]],
    k: int,
    epsilon: float,
    titulo: str,
) -> None:
    series = [
        ("greedy", "Greedy (1/2)", "v", "--"),
        ("sahni", f"Sahni (k={k})", "o", "-."),
        ("fptas", f"FPTAS (eps={epsilon:g})", "^", "-."),
        ("randomizado", "Randomizado (P3)", "*", ":"),
        ("martello_toth", "Martello-Toth (U2)", "s", "-"),
        ("lp_entera", "Relajación lineal entera", "d", "--"),
    ]
    for clave, etiqueta, marcador, linea in series:
        xs: list[int] = []
        ys: list[float] = []
        col = f"ratio_{clave}"
        for fila in filas_calidad:
            val = fila[col]
            if isinstance(val, (int, float)):
                xs.append(fila["N"])
                ys.append(float(val))
        if xs:
            ax.plot(xs, ys, marker=marcador, linestyle=linea, label=etiqueta)

    ax.axhline(1.0, color="black", linewidth=0.9, linestyle=":", label="Óptimo (1.0)")
    ax.set_title(titulo)
    ax.set_xlabel("Tamaño de entrada (n)")
    ax.set_ylabel("valor / óptimo")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)


def generar_graficos(
    *,
    figuras_dir: Path,
    familias: list[str],
    tiempos_por_familia: dict[str, dict[str, list[tuple[int, float]]]],
    calidad_por_familia: dict[str, list[dict[str, Any]]],
    k: int,
    epsilon: float,
) -> None:
    figuras_dir.mkdir(parents=True, exist_ok=True)

    # Gráficos individuales por familia
    for familia in familias:
        fig, ax = plt.subplots(figsize=(7.2, 4.8))
        _graficar_tiempos_en_eje(
            ax,
            tiempos_por_familia[familia],
            f"P4: tiempos de ejecución — {familia}",
        )
        fig.savefig(figuras_dir / f"p4_tiempos_{familia}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(7.2, 4.8))
        _graficar_calidad_en_eje(
            ax,
            calidad_por_familia[familia],
            k,
            epsilon,
            f"P4: aproximados y cotas vs. óptimo — {familia}",
        )
        fig.savefig(figuras_dir / f"p4_calidad_{familia}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)

    # Gráficos consolidados multi-familia (solo si hay más de una o siempre útil para P4)
    n_fam = len(familias)
    ncols = 1 if n_fam == 1 else 2
    nrows = math.ceil(n_fam / ncols)

    fig, axes = plt.subplots(nrows, ncols, figsize=(6.5 * ncols, 4.6 * nrows), squeeze=False)
    for idx, familia in enumerate(familias):
        _graficar_tiempos_en_eje(axes[idx // ncols][idx % ncols], tiempos_por_familia[familia], familia)
    for idx in range(n_fam, nrows * ncols):
        axes[idx // ncols][idx % ncols].set_visible(False)
    fig.suptitle(
        f"P4: comparación global de tiempos por familia (k={k}, eps={epsilon:g})",
        fontsize=13,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(figuras_dir / "p4_tiempos_familias.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(nrows, ncols, figsize=(6.5 * ncols, 4.6 * nrows), squeeze=False)
    for idx, familia in enumerate(familias):
        _graficar_calidad_en_eje(
            axes[idx // ncols][idx % ncols],
            calidad_por_familia[familia],
            k,
            epsilon,
            familia,
        )
    for idx in range(n_fam, nrows * ncols):
        axes[idx // ncols][idx % ncols].set_visible(False)
    fig.suptitle(
        f"P4: algoritmos aproximados y cotas por familia (k={k}, eps={epsilon:g})",
        fontsize=13,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(figuras_dir / "p4_aproximados_cotas_familias.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Benchmark comparativo global del Problema 4 (TP1 + TP2)."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help=f"Directorio con instancias o carpetas de familias (por defecto: {DATA_DIR}).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=OUT_DIR,
        help=f"Directorio de salida para crudo, tablas y figuras (por defecto: {OUT_DIR}).",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=1,
        help="Parámetro k >= 0 fijo para Sahni P1 (por defecto: 1).",
    )
    parser.add_argument(
        "--epsilon",
        type=float,
        default=0.1,
        help="Parámetro épsilon fijo para FPTAS P2 con 1/épsilon entero (por defecto: 0.1).",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=3,
        help="Repeticiones por tamaño para algoritmos generales (por defecto: 3).",
    )
    parser.add_argument(
        "--runs-rapidos",
        type=int,
        default=20,
        help="Repeticiones para Greedy y cotas O(n log n) (por defecto: 20).",
    )
    parser.add_argument(
        "--max-n-fb",
        type=int,
        default=22,
        help="Tamaño máximo para intentar fuerza bruta (por defecto: 22).",
    )
    parser.add_argument(
        "--max-n-bt",
        type=int,
        default=40,
        help="Tamaño máximo para intentar backtracking (por defecto: 40).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="Timeout en segundos por corrida para algoritmos exponenciales (por defecto: 20).",
    )
    parser.add_argument(
        "--tamanos",
        type=str,
        default=None,
        help="Subconjunto opcional de tamaños separados por coma, ej. 10,15,20,22.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = construir_parser().parse_args(argv)
    if args.k < 0:
        raise ValueError("--k debe ser mayor o igual a 0.")

    filtro_tamanos = parsear_tamanos(args.tamanos)
    randomizado_fn, modulo_p3 = _cargar_randomizado()
    if randomizado_fn is None:
        print(
            "Aviso: no se encontró P3 (`p3/randomizado.py` o `p3/mochila.py` con "
            "`resolver(elems, n, w)`); el algoritmo `randomizado` quedará como `pendiente`.\n"
        )
    else:
        print(f"P3 detectado en `{modulo_p3}`.")

    if tiene_instancias_mochila(args.data_dir):
        directorios_familias = [(args.data_dir.name, args.data_dir)]
    else:
        if not args.data_dir.is_dir():
            raise FileNotFoundError(f"No existe el directorio de datos: {args.data_dir}")
        directorios_familias = [
            (sub.name, sub)
            for sub in sorted(args.data_dir.iterdir())
            if sub.is_dir() and tiene_instancias_mochila(sub)
        ]
        if not directorios_familias:
            raise FileNotFoundError(
                f"No se encontraron instancias mochilaN.txt en {args.data_dir}"
            )

    filas_crudo: list[dict[str, Any]] = []
    filas_tiempos_tabla: list[dict[str, Any]] = []
    filas_calidad_tabla: list[dict[str, Any]] = []
    tiempos_por_familia: dict[str, dict[str, list[tuple[int, float]]]] = {}
    calidad_por_familia: dict[str, list[dict[str, Any]]] = {}

    for familia, ruta_familia in directorios_familias:
        instancias = descubrir_instancias(ruta_familia, filtro_tamanos)
        sizes = sorted(instancias)
        print(f"=== Familia: {familia} | tamaños={sizes} ===")

        tiempos_por_familia[familia] = {alg: [] for alg in ALGORITMOS_TIEMPOS}
        calidad_por_familia[familia] = []

        for n in sizes:
            w, elems, pesos, benef = instancias[n]

            # Cotas superiores cerradas O(n log n)
            lp_cont, lp_ent = relajacion_lineal_mochila(elems, w)
            mt_ent = martello_toth_mochila(elems, w)

            especificaciones: list[
                tuple[
                    str,
                    str,
                    str,
                    int,
                    int,
                    int | None,
                    Callable[[], tuple[int, Any]] | None,
                ]
            ] = [
                (
                    "fuerza_bruta",
                    "exacto",
                    "",
                    1 if n >= 20 else args.runs,
                    args.timeout,
                    args.max_n_fb,
                    lambda: fuerza_bruta.resolver(elems, n, w),
                ),
                (
                    "backtracking",
                    "exacto",
                    "",
                    1 if n >= 22 else args.runs,
                    args.timeout,
                    args.max_n_bt,
                    lambda: backtracking.resolver(elems, n, w),
                ),
                (
                    "greedy",
                    "aproximado",
                    "1/2",
                    args.runs_rapidos,
                    0,
                    None,
                    lambda: greedy(elems, n, w),
                ),
                (
                    "pd_tradicional",
                    "exacto",
                    "",
                    args.runs,
                    0,
                    None,
                    lambda: dinamica.resolver(elems, n, w),
                ),
                (
                    "programacion_lineal",
                    "exacto",
                    "",
                    args.runs,
                    0,
                    None,
                    lambda: resolver_mochila(w, pesos, benef)[:2],
                ),
                (
                    "sahni",
                    "aproximado",
                    f"k={args.k}",
                    args.runs,
                    0,
                    None,
                    lambda: sahni_mochila(elems, w, args.k),
                ),
                (
                    "fptas",
                    "aproximado",
                    f"eps={args.epsilon:g}",
                    args.runs,
                    0,
                    None,
                    lambda: resolver_fptas(elems, n, w, args.epsilon),
                ),
                (
                    "randomizado",
                    "aproximado",
                    "",
                    args.runs,
                    0,
                    None,
                    (lambda: randomizado_fn(elems, n, w)) if randomizado_fn is not None else None,
                ),
            ]

            resultados_instancia: dict[str, tuple[str, int | None, float | None, str, str]] = {}
            for alg, tipo, param, corridas, limite_s, max_n, fn in especificaciones:
                if fn is None:
                    resultados_instancia[alg] = ("pendiente", None, None, tipo, param)
                    continue
                if max_n is not None and n > max_n:
                    resultados_instancia[alg] = ("omitido", None, None, tipo, f"n>{max_n}")
                    continue
                est, res, t_prom = medir_algoritmo(fn, runs=corridas, timeout_s=limite_s)
                if est == "ok":
                    val, sel = res
                    _verificar_factibilidad(elems, w, val, sel, f"{alg}(n={n})")
                    resultados_instancia[alg] = (est, val, t_prom, tipo, param)
                else:
                    resultados_instancia[alg] = (est, None, None, tipo, param)

            # Óptimo de referencia e invariantes globales
            optimo = (
                resultados_instancia["programacion_lineal"][1]
                if resultados_instancia["programacion_lineal"][0] == "ok"
                else resultados_instancia["pd_tradicional"][1]
            )
            assert optimo is not None, f"Falta óptimo de referencia en {familia} n={n}"
            assert optimo <= mt_ent <= lp_ent <= lp_cont + 1e-9, (
                f"Cotas inválidas en {familia} n={n}: opt={optimo}, mt={mt_ent}, "
                f"lp_ent={lp_ent}, lp_cont={lp_cont}"
            )

            for alg, (est, val, t_prom, tipo, param) in resultados_instancia.items():
                if est == "ok":
                    assert val is not None and t_prom is not None
                    if tipo == "exacto":
                        assert val == optimo, (
                            f"Exacto {alg} difiere en {familia} n={n}: {val} != {optimo}"
                        )
                    else:
                        assert val <= optimo, (
                            f"Aproximado {alg} supera al óptimo en {familia} n={n}: {val} > {optimo}"
                        )
                    tiempos_por_familia[familia][alg].append((n, t_prom))

                filas_crudo.append(
                    {
                        "familia": familia,
                        "N": n,
                        "W": w,
                        "algoritmo": alg,
                        "tipo": tipo,
                        "parametro": param,
                        "estado": est,
                        "tiempo_s": t_prom if t_prom is not None else "omitido",
                        "valor": val if val is not None else "omitido",
                        "optimo": optimo,
                        "martello_toth": mt_ent,
                        "lp_entera": lp_ent,
                        "lp_continua": round(lp_cont, 4),
                        "ratio_optimo": _ratio_seguro(val, optimo) if val is not None else "omitido",
                        "ratio_mt": _ratio_seguro(val, mt_ent) if val is not None else "omitido",
                        "ratio_lp": _ratio_seguro(val, lp_ent) if val is not None else "omitido",
                    }
                )

            fila_t = {"familia": familia, "N": n, "W": w}
            for alg in ALGORITMOS_TIEMPOS:
                est, _, t_prom, _, _ = resultados_instancia[alg]
                fila_t[f"t_{alg}_s"] = t_prom if t_prom is not None else est
            filas_tiempos_tabla.append(fila_t)

            fila_q: dict[str, Any] = {
                "familia": familia,
                "N": n,
                "W": w,
                "optimo": optimo,
                "martello_toth": mt_ent,
                "lp_entera": lp_ent,
                "lp_continua": round(lp_cont, 4),
                "ratio_martello_toth": _ratio_seguro(mt_ent, optimo),
                "ratio_lp_entera": _ratio_seguro(lp_ent, optimo),
            }
            for alg in ALGORITMOS_APROXIMADOS:
                est, val, _, _, _ = resultados_instancia[alg]
                fila_q[f"valor_{alg}"] = val if val is not None else est
                fila_q[f"ratio_{alg}"] = (
                    _ratio_seguro(val, optimo) if val is not None else est
                )
            filas_calidad_tabla.append(fila_q)
            calidad_por_familia[familia].append(fila_q)

            resumen_t = " | ".join(
                f"{alg}={resultados_instancia[alg][2]:.4f}s"
                if resultados_instancia[alg][2] is not None
                else f"{alg}={resultados_instancia[alg][0]}"
                for alg in ALGORITMOS_TIEMPOS
            )
            print(f"  n={n:4d} W={w:6d} opt={optimo:6d} | {resumen_t}")

    escribir_csv_dict(
        args.out_dir / "crudo" / "p4_corridas.csv",
        list(filas_crudo[0].keys()),
        filas_crudo,
    )
    escribir_csv_dict(
        args.out_dir / "tablas" / "p4_tiempos_por_familia.csv",
        list(filas_tiempos_tabla[0].keys()),
        filas_tiempos_tabla,
    )
    escribir_csv_dict(
        args.out_dir / "tablas" / "p4_aproximados_y_cotas.csv",
        list(filas_calidad_tabla[0].keys()),
        filas_calidad_tabla,
    )

    generar_graficos(
        figuras_dir=args.out_dir / "figuras",
        familias=[fam for fam, _ in directorios_familias],
        tiempos_por_familia=tiempos_por_familia,
        calidad_por_familia=calidad_por_familia,
        k=args.k,
        epsilon=args.epsilon,
    )
    print(f"\nResultados de P4 guardados en: {args.out_dir}")


if __name__ == "__main__":
    main()
