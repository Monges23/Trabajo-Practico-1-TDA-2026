"""Experimento de P1: Sahni contra las dos cotas superiores y el optimo exacto.

Que pide la consigna (TP2, problema 1): ejecutar el algoritmo de Sahni en
instancias de distintos tamanos y, para cada una, calcular la cota por
relajacion lineal, la cota de Martello y Toth y la solucion optima exacta, para
despues comparar los cuatro valores.

Que hace este archivo: genera una instancia por (tamano, semilla), corre los
cuatro calculos sobre la MISMA instancia, y deja una fila por calculo en
`p1/resultados/crudo/p1_corridas.csv`. Que los cuatro valores sean de la misma
instancia es la parte que hace que la comparacion signifique algo: si cada
algoritmo recibiera una instancia distinta, la brecha medida mezclaria la
calidad del algoritmo con la dificultad del caso.

Decisiones de metodo (y por que):

- Instancias: la distribucion del TP1 (`comun.generar`), reproducible por
  semilla. P1 pide "instancias de diferentes tamanos", no familias
  correlacionadas; las familias fuertemente correlacionadas debilitan la cota de
  relajacion y merecen su propia corrida, no una mezcla silenciosa con estas.
- Optimo exacto: programacion lineal entera (`programacion_lineal`), que es la
  decision del grupo para P1. `--exacto pd` cambia a programacion dinamica; se
  usa para contrastar, no para el informe.
- Tiempos: `comun.medicion.tiempo.medir` (secuencial, `perf_counter`, mediana de
  varias corridas). No se compara contra los CSV del TP1, que se midieron en
  paralelo.
- Semillas: `REPETICIONES` instancias distintas por tamano. La columna `semilla`
  identifica la instancia; `repeticion` es su indice dentro del tamano. Toda la
  corrida se puede regenerar: mismo n y misma semilla dan la misma instancia.

Uso:

    python3 p1/experimento.py                       # corrida completa
    python3 p1/experimento.py --tamanos 5,10,20      # subconjunto
    python3 p1/experimento.py --exacto pd --repeticiones 2

El CSV se puede pisar con `--salida`. El script no dibuja nada: las tablas y
figuras del informe salen de `p1/informe.py`, que lee el crudo.
"""

from __future__ import annotations

import argparse
import csv
import pathlib
import signal
import sys
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from comun import cotas
from comun.exacto import dinamica, programacion_lineal
from comun.generar import generar
from comun.greedy import greedy
from comun.medicion import tiempo as medicion

# Tamanos del informe. El salto se hace mas grande a medida que n crece porque
# el costo del optimo exacto por PL deja de ser despreciable alrededor de 100.
TAMANOS = (5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200)

# Instancias distintas por tamano (semillas 0..REPETICIONES-1).
REPETICIONES = 5

# Veces que se mide cada calculo sobre la misma instancia, para tener mediana.
MEDICIONES = 3

# Limite por corrida del optimo exacto. Con PL y estos tamanos no se alcanza;
# es la red que evita que un tamaño mal elegido deje el script colgado en vez de
# escribir una celda `timeout` (P4 hereda este arnes para FB y BT, donde el
# limite si se usa).
LIMITE_EXACTO = 120.0

COLUMNAS = (
    "algoritmo",
    "instancia",
    "familia",
    "n",
    "W",
    "epsilon",
    "semilla",
    "repeticion",
    "estado",
    "tiempo_s",
    "memoria_bytes",
    "valor",
    "cota_lp",
    "cota_mt",
    "optimo",
)

# Familias de `datos/`. P1 corre solo la del TP1; el nombre queda explicito para
# que al agregar correlacionadas no haya que reinterpretar el CSV.
FAMILIA = "uncorrelacionadas"

OMITIDO = "omitido"


class TiempoAgotado(Exception):
    """Se supero `LIMITE_EXACTO` en una corrida."""


def _con_limite(funcion, argumento, segundos: float):
    """Ejecuta `funcion(argumento)` con un limite de reloj (Unix, SIGALRM).

    El limite es por corrida del algoritmo exacto y no del script: un tamano que
    se pasa se marca `timeout` y la corrida sigue con el siguiente. Sin
    `setitimer` disponible (no Unix) se ejecuta sin limite.
    """
    if not hasattr(signal, "setitimer"):
        return funcion(argumento)

    def vencer(_signum, _frame):
        raise TiempoAgotado(f"mas de {segundos:g}s")

    anterior = signal.signal(signal.SIGALRM, vencer)
    signal.setitimer(signal.ITIMER_REAL, segundos)
    try:
        return funcion(argumento)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, anterior)


def _exacto(inst, metodo: str, limite: float):
    """Optimo exacto de la instancia, con el limite de tiempo aplicado."""
    if metodo == "pd":
        return dinamica.resolver(inst)
    return _con_limite(programacion_lineal.resolver, inst, limite)


def _medir(funcion, argumento, repeticiones: int) -> tuple[str, float | str, object]:
    """Mide `funcion(argumento)`. Devuelve (estado, tiempo_s, ultimo resultado).

    `estado` es `ok`, `timeout` o `error`; en los dos ultimos el tiempo es
    `omitido` en vez de una celda vacia (una celda vacia se lee como "no se
    corrio", que es otra cosa).
    """
    resumen = medicion.medir(funcion, argumento, repeticiones=repeticiones)
    if resumen.estado == "ok":
        return "ok", resumen.mediana, None
    if "TiempoAgotado" in (resumen.error or ""):
        return "timeout", OMITIDO, None
    return "error", OMITIDO, resumen.error


def _fila(
    algoritmo: str,
    inst,
    familia: str,
    semilla: int,
    repeticion: int,
    estado: str,
    tiempo: float | str,
    memoria: int | str,
    valor,
    cota_lp,
    cota_mt,
    optimo,
) -> dict:
    return {
        "algoritmo": algoritmo,
        "instancia": f"{inst.nombre or inst.descripcion()}",
        "familia": familia,
        "n": inst.n,
        "W": inst.capacidad,
        "epsilon": OMITIDO,  # P1 no tiene epsilon: no es un esquema FPTAS
        "semilla": semilla,
        "repeticion": repeticion,
        "estado": estado,
        "tiempo_s": f"{tiempo:.6f}" if isinstance(tiempo, float) else tiempo,
        "memoria_bytes": memoria,
        "valor": "" if valor is None else valor,
        "cota_lp": cota_lp,
        "cota_mt": cota_mt,
        "optimo": "" if optimo is None else optimo,
    }


def correr(tamanos, repeticiones: int, metodo: str, limite: float) -> list[dict]:
    """Corre el experimento y devuelve las filas del CSV."""
    filas: list[dict] = []
    for n in tamanos:
        for repeticion in range(repeticiones):
            semilla = repeticion
            inst = generar(n, semilla=semilla)
            print(f"\nn={n} semilla={semilla} {inst.descripcion()}")

            estado_cota_lp, t_lp, _ = _medir(cotas.cota_lp_entera, inst, MEDICIONES)
            estado_cota_mt, t_mt, _ = _medir(cotas.cota_martello_toth, inst, MEDICIONES)
            estado_sahni, t_sahni, _ = _medir(greedy, inst, MEDICIONES)

            inicio = time.perf_counter()
            try:
                solucion_exacta = _exacto(inst, metodo, limite)
                tiempo_exacto: float | str = time.perf_counter() - inicio
                estado_exacto = "ok"
                optimo = solucion_exacta.valor
            except TiempoAgotado:
                estado_exacto, tiempo_exacto, optimo = "timeout", OMITIDO, None
            except Exception as exc:  # una instancia que rompe no corta la corrida
                estado_exacto, tiempo_exacto, optimo = "error", OMITIDO, None
                print(f"  error en el exacto: {type(exc).__name__}: {exc}")

            cota_lp = cotas.cota_lp_entera(inst)
            cota_mt = cotas.cota_martello_toth(inst)
            valor_sahni = greedy(inst).valor

            # La comparacion de los cuatro valores solo tiene sentido si el
            # orden teorico se cumple. Se verifica aca, con la instancia en la
            # mano, en vez de descubrirlo mirando la tabla del informe.
            problemas = []
            if cota_mt > cota_lp:
                problemas.append(f"MT {cota_mt} > LP {cota_lp}")
            if valor_sahni > cota_mt:
                problemas.append(f"Sahni {valor_sahni} > MT {cota_mt}")
            if optimo is not None:
                if optimo > cota_mt:
                    problemas.append(f"optimo {optimo} > MT {cota_mt}")
                if optimo < valor_sahni:
                    problemas.append(f"optimo {optimo} < Sahni {valor_sahni}")
            if problemas:
                estado_sahni = "invalido"
                estado_cota_lp = "invalido"
                estado_cota_mt = "invalido"
                print(f"  INVALIDO: {'; '.join(problemas)}")

            memoria_sahni = medicion.medir_memoria(greedy, inst)
            memoria_lp = medicion.medir_memoria(cotas.cota_lp_entera, inst)
            memoria_mt = medicion.medir_memoria(cotas.cota_martello_toth, inst)

            print(
                f"  sahn={valor_sahni} (opt={optimo}) cota_mt={cota_mt} cota_lp={cota_lp}"
                f"  t_sahni={t_sahni if isinstance(t_sahni, str) else f'{t_sahni:.6f}'}"
                f" t_mt={t_mt if isinstance(t_mt, str) else f'{t_mt:.6f}'}"
                f" t_pl={tiempo_exacto if isinstance(tiempo_exacto, str) else f'{tiempo_exacto:.6f}'}"
            )

            filas.append(
                _fila(
                    "sahni",
                    inst,
                    FAMILIA,
                    semilla,
                    repeticion,
                    estado_sahni,
                    t_sahni,
                    memoria_sahni,
                    valor_sahni,
                    cota_lp,
                    cota_mt,
                    optimo,
                )
            )
            filas.append(
                _fila(
                    "cota_lp",
                    inst,
                    FAMILIA,
                    semilla,
                    repeticion,
                    estado_cota_lp,
                    t_lp,
                    memoria_lp,
                    cota_lp,
                    cota_lp,
                    cota_mt,
                    optimo,
                )
            )
            filas.append(
                _fila(
                    "cota_martello_toth",
                    inst,
                    FAMILIA,
                    semilla,
                    repeticion,
                    estado_cota_mt,
                    t_mt,
                    memoria_mt,
                    cota_mt,
                    cota_lp,
                    cota_mt,
                    optimo,
                )
            )
            filas.append(
                _fila(
                    f"optimo_{metodo}",
                    inst,
                    FAMILIA,
                    semilla,
                    repeticion,
                    estado_exacto,
                    tiempo_exacto,
                    OMITIDO,  # la memoria del solver no es del algoritmo
                    optimo,
                    cota_lp,
                    cota_mt,
                    optimo,
                )
            )
    return filas


def escribir(filas: list[dict], ruta: pathlib.Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as arch:
        escritor = csv.DictWriter(arch, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(filas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--tamanos",
        default=",".join(str(n) for n in TAMANOS),
        help="tamanos separados por coma (default: los del informe)",
    )
    parser.add_argument(
        "--repeticiones",
        type=int,
        default=REPETICIONES,
        help="instancias distintas por tamano (default: %(default)s)",
    )
    parser.add_argument(
        "--exacto",
        choices=("pl", "pd"),
        default="pl",
        help="metodo del optimo exacto (default: %(default)s)",
    )
    parser.add_argument(
        "--limite",
        type=float,
        default=LIMITE_EXACTO,
        help="segundos por corrida del exacto (default: %(default)s)",
    )
    parser.add_argument(
        "--salida",
        default=str(RAIZ / "p1" / "resultados" / "crudo" / "p1_corridas.csv"),
        help="ruta del CSV crudo",
    )
    args = parser.parse_args()

    tamanos = [int(n) for n in args.tamanos.split(",") if n.strip()]
    if not tamanos:
        print("no hay tamanos para correr", file=sys.stderr)
        return 2
    if args.repeticiones <= 0:
        print("--repeticiones tiene que ser positivo", file=sys.stderr)
        return 2

    print(f"P1: tamanos={tamanos} repeticiones={args.repeticiones} exacto={args.exacto}")
    inicio = time.perf_counter()
    filas = correr(tamanos, args.repeticiones, args.exacto, args.limite)
    escribir(filas, pathlib.Path(args.salida))
    total = time.perf_counter() - inicio

    invalidas = [f for f in filas if f["estado"] == "invalido"]
    rotas = [f for f in filas if f["estado"] == "error"]
    print(f"\n{len(filas)} filas -> {args.salida} en {total:.1f}s")
    if invalidas:
        print(f"FILAS INVALIDAS: {len(invalidas)} (ver arriba)")
        return 1
    if rotas:
        print(f"FILAS CON ERROR: {len(rotas)} (ver arriba)")
        return 1
    print("comparacion de los cuatro valores: valida en todas las instancias")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
