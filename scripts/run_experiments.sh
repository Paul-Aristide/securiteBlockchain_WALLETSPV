#!/usr/bin/env bash
# Lance la campagne complète : sweep de paramètres + génération des graphiques.
# À exécuter depuis la racine du repo :
#   bash scripts/run_experiments.sh

set -euo pipefail

cd "$(dirname "$0")/../python-sim"

echo "== Sweep r/K sur tous les scénarios =="
python3 sweep.py \
  --k 8 \
  --r-values 2 4 6 8 10 12 \
  --duration 21600 \
  --repetitions 10 \
  --out ../results/sweep_results.csv

echo ""
echo "== Génération des graphiques =="
python3 plot_results.py \
  --csv ../results/sweep_results.csv \
  --outdir ../results

echo ""
echo "Terminé. Résultats et graphiques dans results/"