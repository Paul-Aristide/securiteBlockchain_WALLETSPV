#!/usr/bin/env python3
"""
Lanceur unifié des simulations du projet.

Utilisation :
    python3 run_simulations.py                    # menu interactif
    python3 run_simulations.py --mode all         # tout exécuter
    python3 run_simulations.py --mode sweep       # sweep r/K (CSV)
    python3 run_simulations.py --mode visual      # animations GIF
    python3 run_simulations.py --mode ns3         # validation NS-3
    python3 run_simulations.py --mode single      # scénario unique CSV
    python3 run_simulations.py --mode all --scenario degraded  # tout + visuel dégradé
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
PYTHON_SIM_DIR = PROJECT_ROOT / "python-sim"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
RESULTS_DIR = PROJECT_ROOT / "results"


def run(cmd, cwd=None, check=True):
    print(f">>> {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd, text=True)
    if check and result.returncode != 0:
        print(f"ERREUR : {cmd} a échoué (code {result.returncode})")
        sys.exit(result.returncode)
    return result


def mode_sweep(args):
    print("=== Sweep r/K + graphiques statiques ===")
    run(
        f"python3 sweep.py --k {args.k} --r-values {' '.join(map(str, args.r_values))} "
        f"--duration {args.duration} --repetitions {args.repetitions} "
        f"--out {RESULTS_DIR / 'donnees' / 'sweep_results.csv'}",
        cwd=PYTHON_SIM_DIR,
    )
    run(
        f"python3 plot_results.py --csv {RESULTS_DIR / 'sweep_results.csv'} --outdir {RESULTS_DIR / 'metriques'}",
        cwd=PYTHON_SIM_DIR,
    )
    print("Sweep terminé.")


def mode_visual(args):
    print("=== Simulations visuelles (GIF) ===")
    scenarios = args.scenarios if args.scenarios else ["stable", "pedestrian", "vehicular", "degraded"]
    for scen in scenarios:
        print(f"-- Scénario : {scen}")
        run(
            f"python3 visual_sim.py --scenario {scen} --duration {args.duration} --interval-ms {args.interval_ms}",
            cwd=PYTHON_SIM_DIR,
        )
    print("Animations terminées.")


def mode_ns3(args):
    print("=== Validation NS-3 ===")
    run(f"bash {SCRIPTS_DIR / 'ns3_validate.sh'}")
    print("Validation NS-3 terminée.")


def mode_single(args):
    print(f"=== Scénario unique : {args.scenario} ===")
    out = RESULTS_DIR / "donnees" / f"single_{args.scenario}.csv"
    run(
        f"python3 main.py --scenario {args.scenario} --duration {args.duration * 3600} "
        f"--k {args.k} --r {args.r} --out {out}",
        cwd=PYTHON_SIM_DIR,
    )
    print(f"Résultat : {out}")


def mode_all(args):
    mode_sweep(args)
    mode_visual(args)
    if args.ns3:
        mode_ns3(args)


def menu():
    print("""
╔══════════════════════════════════════════════════════════╗
║   Simulation éclipse SPV — Lanceur unifié               ║
╠══════════════════════════════════════════════════════════╣
║  1. Sweep r/K + graphiques statiques (CSV + PNG)        ║
║  2. Simulations visuelles (GIF animés)                   ║
║  3. Validation NS-3 (handovers LTE)                      ║
║  4. Scénario unique (CSV métriques)                      ║
║  5. Tout exécuter (1 + 2)                                ║
║  6. Tout + NS-3 (1 + 2 + 3)                              ║
║  7. Quitter                                              ║
╚══════════════════════════════════════════════════════════╝
""")
    choix = input("Choisir une option (1-7) : ").strip()
    return choix


def main():
    parser = argparse.ArgumentParser(description="Lanceur unifié des simulations SPV")
    parser.add_argument("--mode", choices=["sweep", "visual", "ns3", "single", "all"], default=None)
    parser.add_argument("--scenario", default="4g_vehicular")
    parser.add_argument("--scenarios", nargs="+", default=None)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--r", type=int, default=6)
    parser.add_argument("--r-values", nargs="+", type=int, default=[2, 4, 6, 8, 10, 12])
    parser.add_argument("--duration", type=float, default=120, help="Durée visuelle (s) ou heures*3600 pour sweep/single")
    parser.add_argument("--repetitions", type=int, default=10)
    parser.add_argument("--interval-ms", type=int, default=50)
    parser.add_argument("--ns3", action="store_true", help="Inclure validation NS-3 dans le mode all")
    args = parser.parse_args()

    if args.mode is None:
        choix = menu()
        mapping = {
            "1": "sweep",
            "2": "visual",
            "3": "ns3",
            "4": "single",
            "5": "all",
            "6": "all_ns3",
        }
        args.mode = mapping.get(choix)
        if args.mode is None:
            print("Au revoir.")
            sys.exit(0)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.mode == "sweep":
        mode_sweep(args)
    elif args.mode == "visual":
        mode_visual(args)
    elif args.mode == "ns3":
        mode_ns3(args)
    elif args.mode == "single":
        mode_single(args)
    elif args.mode == "all":
        mode_all(args)
    elif args.mode == "all_ns3":
        args.ns3 = True
        mode_all(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
