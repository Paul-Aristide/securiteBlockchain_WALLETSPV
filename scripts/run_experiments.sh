#!/usr/bin/env bash
# Lance la campagne complète : sweep de paramètres + génération des graphiques.
# À exécuter depuis la racine du repo :
#   bash scripts/run_experiments.sh
#
# Options :
#   VISUAL=1          Inclut les animations GIF (visual_sim.py)
#   NS3_VALIDATE=1    Inclut la validation NS-3 (handovers LTE)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

mkdir -p "$PROJECT_ROOT/results"

echo "=== Pipeline principal (sweep r/K + graphiques) ==="
python3 "$PROJECT_ROOT/run_simulations.py" --mode sweep

if [ "${VISUAL:-0}" = "1" ]; then
    echo ""
    echo "=== Simulations visuelles (GIF) ==="
    python3 "$PROJECT_ROOT/run_simulations.py" --mode visual
else
    echo ""
    echo "=== Animations GIF ignorées (VISUAL=1 pour les exécuter) ==="
fi

if [ "${NS3_VALIDATE:-0}" = "1" ]; then
    echo ""
    echo "=== Validation NS-3 ==="
    python3 "$PROJECT_ROOT/run_simulations.py" --mode ns3
else
    echo ""
    echo "=== Validation NS-3 ignorée (NS3_VALIDATE=1 pour l'exécuter) ==="
fi

echo ""
echo "Terminé. Résultats dans results/"
