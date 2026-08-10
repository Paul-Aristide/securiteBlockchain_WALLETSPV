"""
Génère les graphiques principaux à partir de results/donnees/sweep_results.csv :

1. P(éclipse) vs r/K, une courbe par scénario
2. Taux d'occupation adverse moyen vs r/K, une courbe par scénario
3. Fenêtre de vulnérabilité moyenne par scénario (barres)
4. Délai de propagation moyen vs r/K, une courbe par scénario
5. Taux de détection (test entropie sous-réseaux) vs r/K

Usage :
    python3 plot_results.py --csv ../results/donnees/sweep_results.csv --outdir ../results/metriques
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

SCENARIO_ORDER = ["wired", "4g_pedestrian", "4g_vehicular", "degraded_signal"]
SCENARIO_LABELS = {
    "wired": "Filaire (réf.)",
    "4g_pedestrian": "4G piéton",
    "4g_vehicular": "4G véhicule",
    "degraded_signal": "Signal dégradé",
}


def plot_p_eclipse(df: pd.DataFrame, outdir: Path):
    fig, ax = plt.subplots(figsize=(7, 5))
    for scenario in SCENARIO_ORDER:
        sub = df[df["scenario"] == scenario]
        grouped = sub.groupby("r_over_k")["had_eclipse"].mean().reset_index()
        ax.plot(grouped["r_over_k"], grouped["had_eclipse"],
                marker="o", label=SCENARIO_LABELS[scenario])
    ax.set_xlabel("r / K (ratio adresses attaquant / slots)")
    ax.set_ylabel("P(éclipse) [proportion de runs avec ≥1 éclipse]")
    ax.set_title("Probabilité d'éclipse vs r/K, par scénario de mobilité")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(outdir / "p_eclipse_vs_rk.png", dpi=150)
    plt.close(fig)


def plot_adverse_occupancy(df: pd.DataFrame, outdir: Path):
    fig, ax = plt.subplots(figsize=(7, 5))
    for scenario in SCENARIO_ORDER:
        sub = df[df["scenario"] == scenario]
        grouped = sub.groupby("r_over_k")["adverse_occupancy_rate"].mean().reset_index()
        ax.plot(grouped["r_over_k"], grouped["adverse_occupancy_rate"],
                marker="o", label=SCENARIO_LABELS[scenario])
    ax.set_xlabel("r / K (ratio adresses attaquant / slots)")
    ax.set_ylabel("Taux d'occupation adverse moyen")
    ax.set_title("Occupation adverse des slots vs r/K, par scénario")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(outdir / "adverse_occupancy_vs_rk.png", dpi=150)
    plt.close(fig)


def plot_propagation_delay(df: pd.DataFrame, outdir: Path):
    fig, ax = plt.subplots(figsize=(7, 5))
    for scenario in SCENARIO_ORDER:
        sub = df[df["scenario"] == scenario]
        grouped = sub.groupby("r_over_k")["mean_propagation_delay_s"].mean().reset_index()
        ax.plot(grouped["r_over_k"], grouped["mean_propagation_delay_s"],
                marker="o", label=SCENARIO_LABELS[scenario])
    ax.set_xlabel("r / K (ratio adresses attaquant / slots)")
    ax.set_ylabel("Délai moyen de propagation d'un bloc (s)")
    ax.set_title("Délai de propagation vs r/K, par scénario")
    ax.set_yscale("log")
    ax.legend()
    ax.grid(True, alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(outdir / "propagation_delay_vs_rk.png", dpi=150)
    plt.close(fig)


def plot_detection_rate(df: pd.DataFrame, outdir: Path):
    fig, ax = plt.subplots(figsize=(7, 5))
    for scenario in SCENARIO_ORDER:
        sub = df[df["scenario"] == scenario]
        grouped = sub.groupby("r_over_k")["detection_rate"].mean().reset_index()
        ax.plot(grouped["r_over_k"], grouped["detection_rate"],
                marker="o", label=SCENARIO_LABELS[scenario])
    ax.set_xlabel("r / K (ratio adresses attaquant / slots)")
    ax.set_ylabel("Taux de détection (test entropie sous-réseaux)")
    ax.set_title("Détection par changement de distribution du voisinage vs r/K")
    ax.set_ylim(-0.05, 1.05)
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(outdir / "detection_rate_vs_rk.png", dpi=150)
    plt.close(fig)


def plot_vulnerability_window(df: pd.DataFrame, outdir: Path):
    grouped = df.groupby("scenario")["mean_vulnerability_window_s"].mean()
    grouped = grouped.reindex(SCENARIO_ORDER)
    fig, ax = plt.subplots(figsize=(7, 5))
    labels = [SCENARIO_LABELS[s] for s in grouped.index]
    ax.bar(labels, grouped.values, color="steelblue")
    ax.set_ylabel("Fenêtre de vulnérabilité moyenne (s)")
    ax.set_title("Durée moyenne de la fenêtre de vulnérabilité par scénario")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(outdir / "vulnerability_window_by_scenario.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=str, default="../results/donnees/sweep_results.csv")
    parser.add_argument("--outdir", type=str, default="../results/metriques")
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    plot_p_eclipse(df, outdir)
    plot_adverse_occupancy(df, outdir)
    plot_vulnerability_window(df, outdir)
    plot_propagation_delay(df, outdir)
    plot_detection_rate(df, outdir)

    print(f"Graphiques écrits dans {outdir.resolve()}")


if __name__ == "__main__":
    main()