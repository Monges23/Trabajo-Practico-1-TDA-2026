"""Tablas y figuras de P1 a partir del CSV crudo.

El crudo (`p1/resultados/crudo/p1_corridas.csv`) lo escribe `p1/experimento.py`
y es la unica fuente de verdad: este archivo no vuelve a correr ningun
algoritmo. Asi el informe se puede regenerar sin repetir mediciones, y un
numero raro se puede rastrear hasta la fila que lo produjo.

Que genera:

    tablas/p1_comparativa.csv      los cuatro valores, fila por instancia
    tablas/p1_resumen_por_tamano.csv   promedios por tamano y brechas relativas
    figuras/p1_brechas.{png,pdf}   cota y aproximacion relativa al optimo vs n
    figuras/p1_tiempos.{png,pdf}   tiempo de los cuatro calculos vs n (log-log)

Las brechas se informan como cociente contra el optimo (`valor/optimo`), no como
diferencia absoluta: el beneficio crece con n, asi que una diferencia en pesos
no es comparable entre tamanos y un cociente si.

Uso:

    python3 p1/informe.py
    python3 p1/informe.py --crudo otro.csv --tablas /tmp/tablas
"""

from __future__ import annotations

import argparse
import csv
import pathlib
import statistics
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]

# Orden de los cuatro valores en tablas y figuras: de la aproximacion al techo.
ALGORITMOS = ("sahni", "cota_martello_toth", "cota_lp")
ETIQUETAS = {
    "sahni": "Sahni (aproximado)",
    "cota_martello_toth": "Cota Martello-Toth",
    "cota_lp": "Cota relajacion lineal",
    "optimo_pl": "Optimo exacto (PL)",
    "optimo_pd": "Optimo exacto (PD)",
}


def _numero(valor: str):
    """Convierte a float lo que sea numerico y devuelve None para `omitido`."""
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def leer_crudo(ruta: pathlib.Path) -> list[dict]:
    with ruta.open("r", encoding="utf-8", newline="") as arch:
        filas = list(csv.DictReader(arch))
    if not filas:
        raise SystemExit(f"{ruta}: no tiene filas")
    return filas


def _optimos(filas: list[dict]) -> dict[tuple[int, int], dict]:
    """Indexa por (n, semilla) los valores de la instancia y de cada algoritmo."""
    instancias: dict[tuple[int, int], dict] = {}
    for fila in filas:
        clave = (int(fila["n"]), int(fila["semilla"]))
        datos = instancias.setdefault(
            clave,
            {
                "n": clave[0],
                "semilla": clave[1],
                "instancia": fila["instancia"],
                "W": int(fila["W"]),
                "valores": {},
                "tiempos": {},
                "estados": {},
            },
        )
        datos["valores"][fila["algoritmo"]] = (
            int(float(fila["valor"])) if _numero(fila["valor"]) is not None else None
        )
        datos["tiempos"][fila["algoritmo"]] = _numero(fila["tiempo_s"])
        datos["estados"][fila["algoritmo"]] = fila["estado"]
    return instancias


def _optimo(datos: dict) -> int | None:
    for nombre in ("optimo_pl", "optimo_pd"):
        if datos["valores"].get(nombre) is not None:
            return datos["valores"][nombre]
    return None


def tabla_comparativa(instancias: dict) -> list[dict]:
    """Los cuatro valores por instancia, con la brecha relativa de cada uno."""
    filas = []
    for (n, semilla), datos in sorted(instancias.items()):
        optimo = _optimo(datos)
        fila = {
            "n": n,
            "semilla": semilla,
            "W": datos["W"],
            "sahni": datos["valores"].get("sahni", ""),
            "cota_martello_toth": datos["valores"].get("cota_martello_toth", ""),
            "cota_lp": datos["valores"].get("cota_lp", ""),
            "optimo": "" if optimo is None else optimo,
        }
        for algoritmo in ALGORITMOS:
            valor = datos["valores"].get(algoritmo)
            if valor is None or not optimo:
                fila[f"brecha_{algoritmo}"] = ""
            else:
                fila[f"brecha_{algoritmo}"] = f"{valor / optimo:.6f}"
        filas.append(fila)
    return filas


def resumen_por_tamano(instancias: dict) -> list[dict]:
    """Promedio por tamano: valores, brechas relativas y tiempos."""
    por_tamano: dict[int, list[dict]] = {}
    for datos in instancias.values():
        por_tamano.setdefault(datos["n"], []).append(datos)

    filas = []
    for n in sorted(por_tamano):
        grupo = por_tamano[n]
        fila: dict = {"n": n, "instancias": len(grupo)}
        for algoritmo in ALGORITMOS:
            valores = [d["valores"].get(algoritmo) for d in grupo]
            valores = [v for v in valores if v is not None]
            fila[f"valor_medio_{algoritmo}"] = (
                f"{statistics.fmean(valores):.1f}" if valores else ""
            )
            brechas = [
                d["valores"][algoritmo] / optimo
                for d in grupo
                if (optimo := _optimo(d)) and d["valores"].get(algoritmo) is not None
            ]
            fila[f"brecha_media_{algoritmo}"] = (
                f"{statistics.fmean(brechas):.6f}" if brechas else ""
            )
            tiempos = [d["tiempos"].get(algoritmo) for d in grupo]
            tiempos = [t for t in tiempos if t is not None]
            fila[f"tiempo_medio_{algoritmo}"] = (
                f"{statistics.fmean(tiempos):.6f}" if tiempos else ""
            )
        optimos = [o for d in grupo if (o := _optimo(d)) is not None]
        fila["optimo_medio"] = f"{statistics.fmean(optimos):.1f}" if optimos else ""
        tiempos_optimo = [
            d["tiempos"][clave]
            for d in grupo
            for clave in ("optimo_pl", "optimo_pd")
            if d["tiempos"].get(clave) is not None
        ]
        fila["tiempo_medio_optimo"] = (
            f"{statistics.fmean(tiempos_optimo):.6f}" if tiempos_optimo else ""
        )
        # Desvio de la brecha de Sahni: dice si la calidad de la aproximacion
        # depende de la instancia o es estable.
        brechas_sahni = [
            d["valores"]["sahni"] / optimo
            for d in grupo
            if (optimo := _optimo(d)) and d["valores"].get("sahni") is not None
        ]
        fila["desvio_brecha_sahni"] = (
            f"{statistics.stdev(brechas_sahni):.6f}" if len(brechas_sahni) > 1 else ""
        )
        filas.append(fila)
    return filas


def _escribir_tabla(filas: list[dict], ruta: pathlib.Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as arch:
        escritor = csv.DictWriter(arch, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    print(f"tabla  -> {ruta} ({len(filas)} filas)")


def _medias_por_tamano(instancias: dict, clave: str) -> dict[int, list[float]]:
    """Serie (n -> valores) de una brecha o un tiempo, descartando lo omitido."""
    serie: dict[int, list[float]] = {}
    for datos in instancias.values():
        optimo = _optimo(datos)
        if clave.startswith("brecha_"):
            algoritmo = clave[len("brecha_") :]
            valor = datos["valores"].get(algoritmo)
            if valor is None or not optimo:
                continue
            medicion = valor / optimo
        else:
            algoritmo = clave[len("tiempo_") :]
            medicion = datos["tiempos"].get(algoritmo)
            if medicion is None:
                continue
        serie.setdefault(datos["n"], []).append(medicion)
    return serie


def figura_brechas(instancias: dict, destino: pathlib.Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figura, eje = plt.subplots(figsize=(7, 4.5))
    for algoritmo in ALGORITMOS:
        serie = _medias_por_tamano(instancias, f"brecha_{algoritmo}")
        tamanos = sorted(serie)
        medias = [statistics.fmean(serie[n]) for n in tamanos]
        eje.plot(tamanos, medias, marker="o", markersize=3, label=ETIQUETAS[algoritmo])
    eje.axhline(1.0, color="black", linewidth=0.8, linestyle="--", label="Optimo exacto")
    eje.set_xscale("log")
    eje.set_xlabel("n (log)")
    eje.set_ylabel("valor / optimo")
    eje.set_title("P1: que tan arriba queda cada valor respecto del optimo")
    eje.grid(True, which="both", alpha=0.3)
    eje.legend(fontsize=8)
    figura.tight_layout()
    _guardar(figura, destino)


def figura_tiempos(instancias: dict, destino: pathlib.Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figura, eje = plt.subplots(figsize=(7, 4.5))
    series = [
        ("tiempo_sahni", ETIQUETAS["sahni"]),
        ("tiempo_cota_martello_toth", ETIQUETAS["cota_martello_toth"]),
        ("tiempo_cota_lp", ETIQUETAS["cota_lp"]),
        ("tiempo_optimo_pl", ETIQUETAS["optimo_pl"]),
    ]
    for clave, etiqueta in series:
        serie = _medias_por_tamano(instancias, clave)
        tamanos = sorted(serie)
        if not tamanos:
            continue
        eje.plot(
            tamanos,
            [statistics.fmean(serie[n]) for n in tamanos],
            marker="o",
            markersize=3,
            label=etiqueta,
        )
    eje.set_xscale("log")
    eje.set_yscale("log")
    eje.set_xlabel("n (log)")
    eje.set_ylabel("tiempo medio (s, log)")
    eje.set_title("P1: tiempo de Sahni, de las dos cotas y del optimo exacto")
    eje.grid(True, which="both", alpha=0.3)
    eje.legend(fontsize=8)
    figura.tight_layout()
    _guardar(figura, destino)


def _guardar(figura, destino: pathlib.Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    for sufijo in (".png", ".pdf"):
        ruta = destino.with_suffix(sufijo)
        figura.savefig(ruta, dpi=300)
        print(f"figura -> {ruta}")
    import matplotlib.pyplot as plt

    plt.close(figura)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--crudo",
        default=str(RAIZ / "p1" / "resultados" / "crudo" / "p1_corridas.csv"),
        help="CSV crudo de p1/experimento.py",
    )
    parser.add_argument(
        "--tablas", default=str(RAIZ / "p1" / "resultados" / "tablas")
    )
    parser.add_argument(
        "--figuras", default=str(RAIZ / "p1" / "resultados" / "figuras")
    )
    args = parser.parse_args()

    crudo = pathlib.Path(args.crudo)
    if not crudo.exists():
        print(f"no existe {crudo}: primero correr p1/experimento.py", file=sys.stderr)
        return 2
    instancias = _optimos(leer_crudo(crudo))
    tablas = pathlib.Path(args.tablas)
    figuras = pathlib.Path(args.figuras)

    _escribir_tabla(tabla_comparativa(instancias), tablas / "p1_comparativa.csv")
    _escribir_tabla(resumen_por_tamano(instancias), tablas / "p1_resumen_por_tamano.csv")
    figura_brechas(instancias, figuras / "p1_brechas")
    figura_tiempos(instancias, figuras / "p1_tiempos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
