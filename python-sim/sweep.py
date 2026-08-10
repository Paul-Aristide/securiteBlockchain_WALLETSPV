"""
Balayage de paramètres : pour chaque scénario, fait varier r (adresses de
l'attaquant) à K fixe, sur plusieurs répétitions, et exporte un CSV agrégé.

C'est ce CSV qui alimente les courbes P(éclipse) vs vitesse/scénario et
occupation adverse vs r/K.
"""

import argparse
import csv
from pathlib import Path

from main import SCENARIOS, run_scenario


def run_sweep(k_slots=8, r_values=None, sim_duration_s=3600 * 6,
              repetitions=10, out_path="../results/donnees/sweep_results.csv",
              block_interval_s=600):
    if r_values is None:
        r_values = [2, 4, 6, 8, 10, 12]

    rows = []
    for scenario_key in SCENARIOS:
        for r in r_values:
            eclipse_count = 0
            for rep in range(repetitions):
                res = run_scenario(
                    scenario_key,
                    k_slots=k_slots,
                    r_addresses=r,
                    sim_duration_s=sim_duration_s,
                    seed=rep,
                    block_interval_s=block_interval_s,
                )
                res["repetition"] = rep
                res["r_over_k"] = r / k_slots
                res["had_eclipse"] = 1 if res["eclipse_events"] > 0 else 0
                eclipse_count += res["had_eclipse"]
                rows.append(res)
            p_eclipse = eclipse_count / repetitions
            print(f"[{scenario_key}] r={r} (r/K={r/k_slots:.2f}): "
                  f"P(eclipse)={p_eclipse:.2f}")

    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with out_file.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nRésultats du sweep écrits dans {out_file.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="Balayage r/K sur tous les scénarios")
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--r-values", type=int, nargs="+",
                         default=[2, 4, 6, 8, 10, 12])
    parser.add_argument("--duration", type=float, default=3600 * 6)
    parser.add_argument("--repetitions", type=int, default=10)
    parser.add_argument("--out", type=str, default="../results/donnees/sweep_results.csv")
    args = parser.parse_args()

    run_sweep(
        k_slots=args.k,
        r_values=args.r_values,
        sim_duration_s=args.duration,
        repetitions=args.repetitions,
        out_path=args.out,
    )


if __name__ == "__main__":
    main()