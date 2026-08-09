#!/usr/bin/env python3
"""
Génération de graphiques à partir du CSV de campagnes d'expériences.

Produit :
- adverse_occupancy_vs_scenario.png  : occupation adverse par scénario (boîtes à moustaches)
- eclipse_prob_vs_r_over_k.png       : P(éclipse) vs ratio r/K
- vulnerability_window_vs_scenario.png : fenêtre de vulnérabilité moyenne par scénario
"""

import argparse
import pathlib

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def parse_args():
    parser = argparse.ArgumentParser(description="Plot campaign results")
    parser.add_argument("--input", required=True, help="Chemin vers le CSV de résultats")
    parser.add_argument("--output-dir", required=True, help="Répertoire de sortie pour les PNG")
    return parser.parse_args()


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    # Normaliser le nom de scénario pour l'affichage
    label_map = {
        "wired": "Filaire",
        "4g_pedestrian": "4G piéton",
        "4g_vehicular": "4G véhicule",
        "degraded_signal": "Signal dégradé",
    }
    df["scenario_label"] = df["scenario"].map(label_map).fillna(df["scenario_label"])
    # Colonnes dérivées
    df["r_over_k"] = df["r_addresses"] / df["k_slots"]
    df["eclipse_flag"] = (df["eclipse_events"] > 0).astype(int)
    return df


def plot_adverse_occupancy_vs_scenario(df: pd.DataFrame, out_dir: pathlib.Path):
    plt.figure(figsize=(8, 5))
    order = ["Filaire", "4G piéton", "4G véhicule", "Signal dégradé"]
    sns.boxplot(data=df, x="scenario_label", y="adverse_occupancy_rate", order=order)
    plt.title("Taux d'occupation adverse par scénario")
    plt.xlabel("Scénario")
    plt.ylabel("Taux d'occupation adverse")
    plt.ylim(0, 1)
    plt.tight_layout()
    plt.savefig(out_dir / "adverse_occupancy_vs_scenario.png", dpi=300)
    plt.close()


def plot_eclipse_prob_vs_r_over_k(df: pd.DataFrame, out_dir: pathlib.Path):
    # Agrégation : P(éclipse) = moyenne de eclipse_flag par (scenario, r_over_k)
    agg = (
        df.groupby(["scenario_label", "r_over_k"])["eclipse_flag"]
        .mean()
        .reset_index()
        .rename(columns={"eclipse_flag": "p_eclipse"})
    )
    plt.figure(figsize=(8, 5))
    sns.lineplot(data=agg, x="r_over_k", y="p_eclipse", hue="scenario_label", marker="o")
    plt.title("Probabilité d'éclipse vs ratio r/K")
    plt.xlabel("Ratio r / K")
    plt.ylabel("P(éclipse)")
    plt.ylim(0, 1.05)
    plt.axvline(x=1.0, color="red", linestyle="--", linewidth=1, label="Seuil r = K")
    plt.legend(title="Scénario")
    plt.tight_layout()
    plt.savefig(out_dir / "eclipse_prob_vs_r_over_k.png", dpi=300)
    plt.close()


def plot_vulnerability_window_vs_scenario(df: pd.DataFrame, out_dir: pathlib.Path):
    # Ne garder que les runs avec au moins une fenêtre de vulnérabilité
    sub = df[df["n_vulnerability_windows"] > 0].copy()
    if sub.empty:
        print("Aucune fenêtre de vulnérabilité enregistrée, graphique sauté.")
        return
    plt.figure(figsize=(8, 5))
    order = ["Filaire", "4G piéton", "4G véhicule", "Signal dégradé"]
    sns.boxplot(data=sub, x="scenario_label", y="mean_vulnerability_window_s", order=order)
    plt.title("Fenêtre de vulnérabilité moyenne par scénario")
    plt.xlabel("Scénario")
    plt.ylabel("Durée moyenne (s)")
    plt.tight_layout()
    plt.savefig(out_dir / "vulnerability_window_vs_scenario.png", dpi=300)
    plt.close()


def main():
    args = parse_args()
    out_dir = pathlib.Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.input)
    df = prepare(df)

    plot_adverse_occupancy_vs_scenario(df, out_dir)
    plot_eclipse_prob_vs_r_over_k(df, out_dir)
    plot_vulnerability_window_vs_scenario(df, out_dir)

    print(f"Graphiques écrits dans {out_dir}")


if __name__ == "__main__":
    main()
