#!/usr/bin/env bash
# Lance la campagne complète : sweep de paramètres + génération des graphiques.
# À exécuter depuis la racine du repo :
#   bash scripts/run_experiments.sh
#
# Pour inclure la validation NS-3 (optionnel, beaucoup plus long) :
#   NS3_VALIDATE=1 bash scripts/run_experiments.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PYTHON_SIM_DIR="$PROJECT_ROOT/python-sim"
RESULTS_DIR="$PROJECT_ROOT/results"

mkdir -p "$RESULTS_DIR"

cd "$PYTHON_SIM_DIR"

echo "== Sweep r/K sur tous les scénarios (Python/SimPy) =="
python3 sweep.py \
  --k 8 \
  --r-values 2 4 6 8 10 12 \
  --duration 21600 \
  --repetitions 10 \
  --out ../results/sweep_results.csv

echo ""
echo "== Génération des graphiques Python =="
python3 plot_results.py \
  --csv ../results/sweep_results.csv \
  --outdir ../results

if [ "${NS3_VALIDATE:-0}" = "1" ]; then
    echo ""
    echo "== Validation NS-3 (optionnel) =="
    bash "$SCRIPT_DIR/ns3_validate.sh"
else
    echo ""
    echo "== Validation NS-3 ignorée (définir NS3_VALIDATE=1 pour l'exécuter) =="
fi

echo ""
echo "Terminé. Résultats et graphiques dans results/"
