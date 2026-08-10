#!/usr/bin/env python3
"""
Extrait les événements de handover depuis les logs NS-3 (lena-x2-handover-measures
patché avec timestamp) et produit un CSV cohérent avec results/sweep_results.csv,
pour que la validation NS-3 soit exploitable de la même façon que le reste du
projet (tableur, graphique, citation dans le rapport).

Usage :
    ./ns3 run "lena-x2-handover-measures --speed=1.4 --simTime=1200" > /tmp/out_pedestrian.log 2>&1
    ./ns3 run "lena-x2-handover-measures --speed=8.33 --simTime=300" > /tmp/out_vehicular.log 2>&1
    python3 parse_ns3_results.py \
        --log pedestrian:/tmp/out_pedestrian.log:1.4 \
        --log vehicular:/tmp/out_vehicular.log:8.33 \
        --out ../results/donnees/ns3_validation.csv
"""

import argparse
import csv
import re
from pathlib import Path

HANDOVER_RE = re.compile(r"\[t=([\d.]+)s\].*doing handover")


def parse_log(path: str):
    """Retourne la liste des timestamps (s) de handover trouvés dans le log."""
    timestamps = []
    with open(path) as f:
        for line in f:
            m = HANDOVER_RE.search(line)
            if m:
                timestamps.append(float(m.group(1)))
    return timestamps


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--log", action="append", required=True,
        help="Format label:chemin_log:vitesse_m_s (répétable)"
    )
    parser.add_argument("--out", type=str, default="../results/donnees/ns3_validation.csv")
    parser.add_argument(
        "--handover-distance-m", type=float, default=755.0,
        help="Distance représentative entre deux handovers, pour convertir "
             "un timestamp unique en taux horaire (cf. limites en §6 du rapport)."
    )
    args = parser.parse_args()

    rows = []
    for entry in args.log:
        label, log_path, speed_str = entry.split(":", 2)
        speed = float(speed_str)
        timestamps = parse_log(log_path)
        n_handovers = len(timestamps)
        first_handover_s = timestamps[0] if timestamps else None
        rate_per_hour = (
            speed * 3600 / args.handover_distance_m if speed > 0 else 0.0
        )
        rows.append({
            "scenario_label": label,
            "speed_m_s": speed,
            "log_path": log_path,
            "n_handovers_observed": n_handovers,
            "first_handover_s": first_handover_s,
            "estimated_rate_per_hour": round(rate_per_hour, 2),
        })
        print(f"[{label}] speed={speed} m/s -> "
              f"{n_handovers} handover(s), "
              f"1er à t={first_handover_s}s, "
              f"taux estimé={rate_per_hour:.2f}/h")

    out_file = Path(args.out)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nRésultats écrits dans {out_file.resolve()}")


if __name__ == "__main__":
    main()
