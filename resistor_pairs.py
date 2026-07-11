#!/usr/bin/env python3
"""
Ricerca combinazioni di resistenze standard in serie o in parallelo.

Supporta combinazioni di 2, 3 o 4 resistenze (collegamento omogeneo:
tutte in serie oppure tutte in parallelo) e segnala se il valore
desiderato coincide con un valore standard di una serie E.

Esempi:
    python3 resistor_pairs.py "2490R" "1%"
    python3 resistor_pairs.py "2.49k" "1%" --series E96 --mode parallel
    python3 resistor_pairs.py "10k" "0.5%" --series E24 --mode series
    python3 resistor_pairs.py "1234" "1%" --components 3
    python3 resistor_pairs.py "2490R" "1%" --all-series

Autore: OpenAI / ChatGPT
Licenza suggerita: GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import bisect
import re
from dataclasses import dataclass
from typing import Iterable


E_SERIES: dict[str, list[float]] = {
    "E6":  [10, 15, 22, 33, 47, 68],
    "E12": [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82],
    "E24": [
        10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30,
        33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91
    ],
    "E48": [
        100, 105, 110, 115, 121, 127, 133, 140, 147, 154, 162, 169,
        178, 187, 196, 205, 215, 226, 237, 249, 261, 274, 287, 301,
        316, 332, 348, 365, 383, 402, 422, 442, 464, 487, 511, 536,
        562, 590, 619, 649, 681, 715, 750, 787, 825, 866, 909, 953
    ],
    "E96": [
        100, 102, 105, 107, 110, 113, 115, 118, 121, 124, 127, 130,
        133, 137, 140, 143, 147, 150, 154, 158, 162, 165, 169, 174,
        178, 182, 187, 191, 196, 200, 205, 210, 215, 221, 226, 232,
        237, 243, 249, 255, 261, 267, 274, 280, 287, 294, 301, 309,
        316, 324, 332, 340, 348, 357, 365, 374, 383, 392, 402, 412,
        422, 432, 442, 453, 464, 475, 487, 499, 511, 523, 536, 549,
        562, 576, 590, 604, 619, 634, 649, 665, 681, 698, 715, 732,
        750, 768, 787, 806, 825, 845, 866, 887, 909, 931, 953, 976
    ],
}

# Ordine "logico" delle serie (dalla più rada alla più fitta) per la
# stampa e per l'identificazione dei valori standard.
SERIES_ORDER: list[str] = ["E6", "E12", "E24", "E48", "E96"]

# Limite di sicurezza sul numero di combinazioni valide raccolte, per
# evitare tempi/memoria eccessivi con tolleranze molto ampie.
MAX_COLLECT = 200_000


@dataclass(frozen=True)
class Result:
    resistors: tuple[float, ...]
    equivalent: float
    error_percent: float


def parse_resistance(text: str) -> float:
    """
    Accetta formati come:
      2490
      2490R
      2.49k
      2k49
      1M
      4R7
    """
    s = text.strip().lower().replace("ohm", "").replace("Ω", "")
    s = s.replace(",", ".")

    # Formati europei: 2k49, 4r7, 1m2
    match = re.fullmatch(r"(\d+)([rkm])(\d+)", s)
    if match:
        integer, marker, fraction = match.groups()
        value = float(f"{integer}.{fraction}")
        multiplier = {"r": 1.0, "k": 1e3, "m": 1e6}[marker]
        return value * multiplier

    match = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*([rkm]?)", s)
    if not match:
        raise ValueError(f"Valore resistivo non riconosciuto: {text!r}")

    number, suffix = match.groups()
    multiplier = {"": 1.0, "r": 1.0, "k": 1e3, "m": 1e6}[suffix]
    return float(number) * multiplier


def parse_tolerance(text: str) -> float:
    s = text.strip().replace(",", ".").replace("%", "")
    value = float(s)
    if value <= 0:
        raise ValueError("La tolleranza deve essere maggiore di zero.")
    return value


def generate_values(
    series_name: str,
    min_ohm: float,
    max_ohm: float,
) -> list[float]:
    base_values = E_SERIES[series_name]
    values: set[float] = set()

    # Intervallo ampio di decadi: da milliohm a gigaohm.
    for exponent in range(-4, 10):
        decade = 10.0 ** exponent
        for base in base_values:
            # E6/E12/E24 sono normalizzate sulla decade 10..99,
            # E48/E96 sulla decade 100..999.
            divisor = 10.0 if series_name in {"E6", "E12", "E24"} else 100.0
            value = (base / divisor) * decade
            if min_ohm <= value <= max_ohm:
                values.add(round(value, 12))

    return sorted(values)


def standard_series(value: float, rel_tol: float = 0.001) -> list[str]:
    """
    Restituisce l'elenco delle serie E in cui *value* è un valore standard
    (entro una tolleranza relativa piccola, per assorbire l'arrotondamento
    con cui l'utente scrive il valore).
    """
    hits: list[str] = []
    for name in SERIES_ORDER:
        bases = E_SERIES[name]
        divisor = 10.0 if name in {"E6", "E12", "E24"} else 100.0
        matched = False
        for exponent in range(-4, 10):
            decade = 10.0 ** exponent
            for base in bases:
                candidate = (base / divisor) * decade
                if candidate > 0 and abs(value - candidate) <= rel_tol * candidate:
                    matched = True
                    break
            if matched:
                break
        if matched:
            hits.append(name)
    return hits


def equivalent_many(resistors: Iterable[float], mode: str) -> float:
    resistors = list(resistors)
    if mode == "parallel":
        return 1.0 / sum(1.0 / r for r in resistors)
    return sum(resistors)


def search_combos(
    target: float,
    tolerance_percent: float,
    series_name: str,
    mode: str,
    max_results: int,
    include_equal: bool,
    n_components: int = 2,
) -> list[Result]:
    """
    Cerca combinazioni di *n_components* resistenze standard (tutte in serie
    oppure tutte in parallelo) il cui valore equivalente approssima *target*
    entro la tolleranza richiesta.

    L'algoritmo sfrutta la grandezza additiva del collegamento
    (la resistenza per la serie, la conduttanza per il parallelo): fissate
    le prime resistenze in ordine non decrescente, l'intervallo utile per
    quella successiva viene individuato con una ricerca binaria, evitando
    l'esplosione combinatoria.
    """
    if n_components < 1:
        raise ValueError("Il numero di resistenze deve essere almeno 1.")

    tol = tolerance_percent / 100.0
    lo_eq = target * (1.0 - tol)
    hi_eq = target * (1.0 + tol)

    if mode == "parallel":
        # In parallelo ogni resistenza deve superare il valore finale.
        min_value = target * 1.000001
        max_value = target * 1000.0
    else:
        # In serie ogni resistenza è al più pari al valore finale; il limite
        # inferiore lascia spazio a resistenze di rifinitura.
        min_value = max(target / 1000.0, 1e-4)
        max_value = target

    values = generate_values(series_name, min_value, max_value)
    if not values or n_components < 1:
        return []

    results: list[Result] = []

    def additive(r: float) -> float:
        return r if mode == "series" else 1.0 / r

    def recurse(start: int, remaining: int, chosen: tuple[float, ...], q_partial: float) -> None:
        if len(results) >= MAX_COLLECT:
            return

        if remaining == 1:
            # Intervallo di r per l'ultima resistenza che tiene l'equivalente
            # entro [lo_eq, hi_eq].
            if mode == "series":
                r_lo = lo_eq - q_partial
                r_hi = hi_eq - q_partial
            else:
                g_hi = 1.0 / lo_eq - q_partial   # conduttanza massima ammessa
                if g_hi <= 0:
                    return
                g_lo = 1.0 / hi_eq - q_partial   # conduttanza minima ammessa
                r_lo = 1.0 / g_hi
                r_hi = 1.0 / g_lo if g_lo > 0 else float("inf")

            lo_idx = bisect.bisect_left(values, r_lo, start)
            hi_idx = bisect.bisect_right(values, r_hi, start)
            for k in range(lo_idx, hi_idx):
                combo = chosen + (values[k],)
                eq = equivalent_many(combo, mode)
                err = 100.0 * (eq - target) / target
                if abs(err) <= tolerance_percent + 1e-9:
                    results.append(Result(combo, eq, err))
                    if len(results) >= MAX_COLLECT:
                        return
            return

        # remaining >= 2: scelta della resistenza corrente (la più piccola
        # tra le rimanenti, dato l'ordine non decrescente degli indici).
        if mode == "series":
            needed_max = hi_eq - q_partial
            if needed_max <= 0:
                return
            # La più piccola delle 'remaining' resistenze non può superare la
            # media del residuo massimo.
            r_upper = needed_max / remaining
            lo_idx = start
            hi_idx = bisect.bisect_right(values, r_upper, start)
        else:
            g_needed_max = 1.0 / lo_eq - q_partial
            if g_needed_max <= 0:
                return
            g_needed_min = 1.0 / hi_eq - q_partial
            # La resistenza corrente ha la conduttanza più grande tra le
            # rimanenti: compresa tra (min/remaining) e max.
            g_lower_current = g_needed_min / remaining
            r_lower_bound = 1.0 / g_needed_max
            r_upper = 1.0 / g_lower_current if g_lower_current > 0 else float("inf")
            lo_idx = bisect.bisect_left(values, r_lower_bound, start)
            hi_idx = bisect.bisect_right(values, r_upper, start)

        for k in range(lo_idx, hi_idx):
            r = values[k]
            next_start = k if include_equal else k + 1
            recurse(next_start, remaining - 1, chosen + (r,), q_partial + additive(r))
            if len(results) >= MAX_COLLECT:
                return

    recurse(0, n_components, (), 0.0)

    # Ordina per errore assoluto crescente e rimuove eventuali duplicati.
    results.sort(key=lambda item: (abs(item.error_percent), sum(item.resistors)))
    seen: set[tuple[float, ...]] = set()
    unique: list[Result] = []
    for result in results:
        if result.resistors in seen:
            continue
        seen.add(result.resistors)
        unique.append(result)

    return unique[:max_results]


# Compatibilità: la ricerca di coppie è il caso a due componenti.
def search_pairs(
    target: float,
    tolerance_percent: float,
    series_name: str,
    mode: str,
    max_results: int,
    include_equal: bool,
) -> list[Result]:
    return search_combos(
        target=target,
        tolerance_percent=tolerance_percent,
        series_name=series_name,
        mode=mode,
        max_results=max_results,
        include_equal=include_equal,
        n_components=2,
    )


def format_resistance(value: float) -> str:
    if value >= 1e6:
        scaled, suffix = value / 1e6, "MΩ"
    elif value >= 1e3:
        scaled, suffix = value / 1e3, "kΩ"
    else:
        scaled, suffix = value, "Ω"

    if scaled >= 100:
        text = f"{scaled:.1f}"
    elif scaled >= 10:
        text = f"{scaled:.2f}"
    else:
        text = f"{scaled:.3f}"

    return text.rstrip("0").rstrip(".") + " " + suffix


def print_results(
    target: float,
    tolerance: float,
    series_name: str,
    mode: str,
    n_components: int,
    results: Iterable[Result],
) -> None:
    results = list(results)
    mode_text = "parallelo" if mode == "parallel" else "serie"

    print()
    print(
        f"Obiettivo: {format_resistance(target)} ±{tolerance:g}%"
        f" | {series_name} | {n_components} resistenze in {mode_text}"
    )
    print("-" * 76)

    if not results:
        print("Nessuna combinazione trovata entro la tolleranza richiesta.")
        return

    header = f"{'#':>3}  " + "  ".join(f"{f'R{i + 1}':>13}" for i in range(n_components))
    header += f"  {'Equivalente':>15}  {'Errore':>10}"
    print(header)
    print("-" * len(header))

    for index, result in enumerate(results, 1):
        row = f"{index:>3}  "
        row += "  ".join(f"{format_resistance(r):>13}" for r in result.resistors)
        row += (
            f"  {format_resistance(result.equivalent):>15}"
            f"  {result.error_percent:+9.4f}%"
        )
        print(row)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Trova combinazioni di resistenze standard in serie o parallelo."
    )
    parser.add_argument(
        "target",
        nargs="?",
        help='Valore desiderato, ad esempio "2490R", "2.49k" o "4k7".',
    )
    parser.add_argument(
        "tolerance",
        nargs="?",
        help='Tolleranza ammessa, ad esempio "1%%" o "0.5".',
    )
    parser.add_argument(
        "--series",
        choices=sorted(E_SERIES),
        default="E96",
        help="Serie normalizzata da utilizzare (default: E96).",
    )
    parser.add_argument(
        "--mode",
        choices=["parallel", "series"],
        default="parallel",
        help="Tipo di collegamento (default: parallel).",
    )
    parser.add_argument(
        "--components",
        type=int,
        choices=[2, 3, 4],
        default=2,
        help="Numero di resistenze da combinare (default: 2).",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=30,
        help="Numero massimo di risultati mostrati (default: 30).",
    )
    parser.add_argument(
        "--no-equal",
        action="store_true",
        help="Esclude le combinazioni con resistenze di valore uguale.",
    )
    parser.add_argument(
        "--all-series",
        action="store_true",
        help="Esegue la ricerca su tutte le serie disponibili.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    target_text = args.target or input("Valore desiderato (es. 2490R o 2.49k): ")
    tolerance_text = args.tolerance or input("Tolleranza ammessa (es. 1%): ")

    try:
        target = parse_resistance(target_text)
        tolerance = parse_tolerance(tolerance_text)
    except ValueError as exc:
        parser.error(str(exc))

    if target <= 0:
        parser.error("Il valore resistivo deve essere maggiore di zero.")

    # Segnalazione valore standard.
    hits = standard_series(target)
    if hits:
        print(
            f"\nNota: {format_resistance(target)} è un valore standard "
            f"delle serie {', '.join(hits)}."
        )
    else:
        print(
            f"\nNota: {format_resistance(target)} non è un valore standard "
            f"delle serie E."
        )

    series_to_search = sorted(E_SERIES) if args.all_series else [args.series]

    for series_name in series_to_search:
        results = search_combos(
            target=target,
            tolerance_percent=tolerance,
            series_name=series_name,
            mode=args.mode,
            max_results=max(1, args.max_results),
            include_equal=not args.no_equal,
            n_components=args.components,
        )
        print_results(
            target=target,
            tolerance=tolerance,
            series_name=series_name,
            mode=args.mode,
            n_components=args.components,
            results=results,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
