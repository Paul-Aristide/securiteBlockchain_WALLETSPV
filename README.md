# Sécurité des wallets SPV sur réseaux mobiles 3G/4G

Modélisation et simulation d'une attaque par éclipse sur wallet SPV en réseau mobile contraint.

## Structure du projet

```
├── README.md                  # Ce fichier
├── docs/
│   ├── enonce.md              # Énoncé du projet (deadline 08/08/2026)
│   ├── notes.md               # Notes de recherche
│   └── bibliographie.md       # Références bibliographiques
├── python-sim/                # Prototype SimPy (prioritaire)
│   ├── main.py                # Simulation à événements discrets
│   ├── sweep.py               # Balayage de paramètres r/K
│   └── plot_results.py        # Génération des graphiques
├── ns3/                       # Validation optionnelle NS-3
│   └── ns-3-dev/              # Source NS-3 (exemple LTE handover)
├── scripts/
│   ├── run_experiments.sh     # Campagne complète Python + graphs
│   ├── ns3_validate.sh        # Validation NS-3 (handovers LTE)
│   ├── plot_results.py        # Graphiques pour campagne multi-run
│   └── parse_ns3_results.py   # Extraction métriques depuis logs NS-3
├── results/
│   ├── sweep_results.csv      # Résultats du sweep r/K (Python)
│   ├── experiments.csv        # Campagne multi-scénarios (Python)
│   ├── ns3_validation.csv     # Résultats validation NS-3
│   └── *.png                  # Graphiques générés
└── report/
    └── rapport.md             # Rapport final
```

## Dépendances

### Partie Python (obligatoire)

```bash
cd python-sim
pip install simpy networkx matplotlib pandas numpy seaborn
```

### Partie NS-3 (optionnelle, validation)

```bash
cd ns3/ns-3-dev
./ns3 configure --enable-examples --enable-tests
./ns3 build lena-x2-handover-measures
```

## Exécution

### Pipeline principal (Python)

Lance la campagne complète : sweep de paramètres + génération des graphiques.

```bash
bash scripts/run_experiments.sh
```

Cela produit dans `results/` :
- `sweep_results.csv` — 240 runs (4 scénarios × 6 valeurs de r × 10 répétitions)
- `p_eclipse_vs_rk.png` — Probabilité d'éclipse vs r/K
- `adverse_occupancy_vs_rk.png` — Occupation adverse vs r/K
- `vulnerability_window_by_scenario.png` — Fenêtres de vulnérabilité par scénario
- `propagation_delay_vs_rk.png` — Délai de propagation vs r/K
- `detection_rate_vs_rk.png` — Taux de détection par entropie vs r/K

### Lancement d'un scénario unique

```bash
cd python-sim
python3 main.py --scenario 4g_vehicular --duration 3600 --k 8 --r 10
```

### Validation NS-3 (optionnelle)

Génère des logs de handover LTE pour les scénarios piéton et véhicule, puis extrait les métriques.

```bash
bash scripts/ns3_validate.sh
```

Cela produit dans `results/` :
- `ns3_pedestrian.log` — Log NS-3 pour 1.4 m/s
- `ns3_vehicular.log` — Log NS-3 pour 8.33 m/s
- `ns3_validation.csv` — Taux de handover extraits

### Extraction manuelle depuis logs NS-3

Si vous avez déjà des logs NS-3 :

```bash
python3 scripts/parse_ns3_results.py \
    --log pedestrian:/path/to/pedestrian.log:1.4 \
    --log vehicular:/path/to/vehicular.log:8.33 \
    --out results/ns3_validation.csv
```

## Métriques simulées

| Métrique | Définition | Fichier |
|---|---|---|
| Taux d'occupation adverse | Proportion des slots contrôlés par l'attaquant | `main.py:Metrics` |
| Fenêtre de vulnérabilité | Durée entre coupure et reconstitution du voisinage | `main.py:mobility_process` |
| Temps de reconstitution | Délai de bootstrap après reconnexion | `main.py:mobility_process` |
| Délai de propagation | Retard de réception d'un bloc en cas d'éclipse | `main.py:block_propagation_process` |
| Détection par entropie | Taux de détection par chute d'entropie des sous-réseaux | `main.py:detection_process` |

## Résultats clés

- Seuil critique `r/K ≈ 1` : en dessous, l'éclipse complète est impossible
- Gradient de risque : `wired < 4G piéton < 4G véhicule ≈ signal dégradé`
- Détection précoce : le test d'entropie détecte la concentration adverse avant l'éclipse complète (dès r/K ≈ 0.5)
- Impact utilisateur : délai de propagation jusqu'à ~46 min en scénario véhicule avec éclipse

## Reproductibilité

Toutes les simulations utilisent des seeds déterministes (`random.seed(rep)`). Les résultats sont reproductibles à l'identique.

```bash
# Reproduire exactement les résultats du rapport
cd python-sim
python3 sweep.py --k 8 --r-values 2 4 6 8 10 12 --duration 21600 --repetitions 10 --out ../results/sweep_results.csv
cd ..
python3 scripts/plot_results.py --csv results/sweep_results.csv --outdir results
```

## Limites

- Prototype SimPy, pas NS-3 complet (hors scope pour la deadline)
- Taux de coupure calibrés sur des valeurs raisonnables, pas sur mesures réelles
- Pas de modèle Markovien formel (explicitement hors scope)
- Délai de propagation modélisé de façon simplifiée

## Auteurs

Projet de recherche — Master 1 RIST, Blockchain et Technologies Distribuées, Université Félix Houphouët-Boigny, 2025-2026.
