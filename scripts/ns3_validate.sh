#!/usr/bin/env bash
# Validation NS-3 : génère les logs de handover pour les scénarios piéton et véhicule,
# puis extrait les métriques vers un CSV exploitable.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
NS3_DIR="$PROJECT_ROOT/ns3/ns-3-dev"
RESULTS_DIR="$PROJECT_ROOT/results"
PARSE_SCRIPT="$SCRIPT_DIR/parse_ns3_results.py"

mkdir -p "$RESULTS_DIR"

echo "=== Validation NS-3 : handovers LTE ==="
echo "Répertoire NS-3 : $NS3_DIR"
echo ""

# Vérifier que l'exemple est compilé
if [ ! -x "$NS3_DIR/build/src/lte/examples/ns3-dev-lena-x2-handover-measures-default" ]; then
    echo ">> Compilation de l'exemple NS-3..."
    cd "$NS3_DIR"
    ./ns3 build lena-x2-handover-measures
fi

# Paramètres des scénarios
PEDESTRIAN_SPEED=1.4    # m/s (~5 km/h)
PEDESTRIAN_TIME=2000    # s
VEHICULAR_SPEED=8.33    # m/s (~30 km/h)
VEHICULAR_TIME=1000     # s

echo ">> Scénario piéton : speed=$PEDESTRIAN_SPEED m/s, simTime=$PEDESTRIAN_TIME s"
cd "$NS3_DIR"
./ns3 run "lena-x2-handover-measures --speed=$PEDESTRIAN_SPEED --simTime=$PEDESTRIAN_TIME" \
    > "$RESULTS_DIR/ns3_pedestrian.log" 2>&1
echo "   Log écrit dans $RESULTS_DIR/ns3_pedestrian.log"

echo ">> Scénario véhicule : speed=$VEHICULAR_SPEED m/s, simTime=$VEHICULAR_TIME s"
./ns3 run "lena-x2-handover-measures --speed=$VEHICULAR_SPEED --simTime=$VEHICULAR_TIME" \
    > "$RESULTS_DIR/ns3_vehicular.log" 2>&1
echo "   Log écrit dans $RESULTS_DIR/ns3_vehicular.log"

echo ""
echo "=== Extraction des métriques depuis les logs NS-3 ==="
python3 "$PARSE_SCRIPT" \
    --log pedestrian:"$RESULTS_DIR/ns3_pedestrian.log":$PEDESTRIAN_SPEED \
    --log vehicular:"$RESULTS_DIR/ns3_vehicular.log":$VEHICULAR_SPEED \
    --out "$RESULTS_DIR/donnees/ns3_validation.csv"

echo ""
echo "=== Terminé ==="
echo "Logs NS-3   : $RESULTS_DIR/ns3_pedestrian.log, $RESULTS_DIR/ns3_vehicular.log"
echo "CSV résultats: $RESULTS_DIR/donnees/ns3_validation.csv"
