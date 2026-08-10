# Sécurité des wallets SPV sur réseaux mobiles 3G/4G

Modélisation et simulation d'une attaque par éclipse sur wallet SPV en réseau mobile contraint.

## Structure du projet

```
├── README.md                  # Ce fichier
├── run_simulations.py         # Lanceur unifié (menu interactif + CLI)
├── docs/
│   ├── enonce.md              # Énoncé du projet (deadline 08/08/2026)
│   ├── notes.md               # Notes de recherche
│   └── bibliographie.md       # Références bibliographiques
├── python-sim/                # Simulation principale (SimPy + visualisation)
│   ├── main.py                # Simulation à événements discrets (métriques CSV)
│   ├── visual_sim.py          # Simulation visuelle animée (graphe NetworkX + GIF)
│   ├── sweep.py               # Balayage de paramètres r/K
│   └── plot_results.py        # Génération des graphiques statiques
├── ns3/                       # Validation optionnelle NS-3
│   └── ns-3-dev/              # Source NS-3 (exemple LTE handover)
├── scripts/
│   ├── run_experiments.sh     # Pipeline bash (sweep + visual + NS-3 via env vars)
│   ├── ns3_validate.sh        # Validation NS-3 (handovers LTE)
│   ├── plot_results.py        # Graphiques pour campagne multi-run
│   └── parse_ns3_results.py   # Extraction métriques depuis logs NS-3
├── results/
│   ├── sweep_results.csv      # Résultats du sweep r/K (Python)
│   ├── experiments.csv        # Campagne multi-scénarios (Python)
│   ├── ns3_validation.csv     # Résultats validation NS-3
│   ├── Demo/                  # Animations GIF par scénario
│   │   ├── anim_stable.gif
│   │   ├── anim_pedestrian.gif
│   │   ├── anim_vehicular.gif
│   │   └── anim_degraded.gif
│   └── metriques/             # Graphiques PNG générés
│       ├── p_eclipse_vs_rk.png
│       ├── adverse_occupancy_vs_rk.png
│       ├── vulnerability_window_by_scenario.png
│       ├── propagation_delay_vs_rk.png
│       └── detection_rate_vs_rk.png
└── report/
    └── rapport.md             # Rapport final
```

## Dépendances

### Partie Python (obligatoire)

```bash
cd python-sim
pip install simpy networkx matplotlib pandas numpy seaborn
```

> La simulation visuelle nécessite `networkx` et `matplotlib` en plus des dépendances SimPy.

### Partie NS-3 (optionnelle, validation)

```bash
cd ns3/ns-3-dev
./ns3 configure --enable-examples --enable-tests
./ns3 build lena-x2-handover-measures
```

## Architecture du workflow

**NS-3 ≠ simulation de l'attaque.** NS-3 est utilisé uniquement pour **valider les taux de coupure** (handovers LTE) qui alimentent ensuite la simulation Python principale.

```
NS-3 (couche réseau mobile)
  └─ mesure les handovers (piéton/véhicule)
       ↓ taux de coupure (handovers/heure)
Python SimPy (couche blockchain + attaque)
  └─ utilise ces taux pour simuler l'éclipse
       ├─ main.py          → métriques quantitatives (CSV)
       ├─ sweep.py         → balayage paramétrique r/K
       ├─ plot_results.py  → graphiques statiques
       └─ visual_sim.py    → visualisation dynamique (graphe animé)
```

## Exécution

### Lanceur unifié (recommandé)

Le script `run_simulations.py` propose un **menu interactif** et une **CLI** pour exécuter exactement la simulation que vous voulez observer.

```bash
# Menu interactif
python3 run_simulations.py

# CLI directe
python3 run_simulations.py --mode visual --scenarios stable pedestrian vehicular degraded
python3 run_simulations.py --mode sweep --k 8 --r-values 2 4 6 8 10 12 --duration 21600
python3 run_simulations.py --mode single --scenario 4g_vehicular --k 8 --r 10
python3 run_simulations.py --mode all --ns3
```

**Modes disponibles** :

| Mode | Ce qu'il fait |
|---|---|
| `sweep` | Sweep r/K + graphiques statiques (CSV + PNG) |
| `visual` | Animations GIF pour les scénarios choisis |
| `ns3` | Validation NS-3 (handovers LTE) |
| `single` | Scénario unique → CSV métriques |
| `all` | Sweep + visual (et `--ns3` pour ajouter NS-3) |

### Pipeline bash (alternatif)

```bash
# Sweep + graphiques uniquement
bash scripts/run_experiments.sh

# Avec animations GIF
VISUAL=1 bash scripts/run_experiments.sh

# Avec validation NS-3
NS3_VALIDATE=1 bash scripts/run_experiments.sh

# Tout ensemble
VISUAL=1 NS3_VALIDATE=1 bash scripts/run_experiments.sh
```

### Simulation visuelle dynamique (graphe animé)

Lance une animation matplotlib montrant le réseau P2P en temps réel et sauvegarde un GIF.

```bash
cd python-sim
python3 visual_sim.py --scenario degraded --duration 120
```

Cela produit dans `results/Demo/` :
- `anim_stable.gif`, `anim_pedestrian.gif`, `anim_vehicular.gif`, `anim_degraded.gif`

**Comportement des 4 scénarios visuels** :

| Scénario | Mobilité | Déconnexions | Reconnexion | Observation visuelle |
|---|---|---|---|---|
| `stable` | Aucune | Aucune | N/A | Point SPV immobile, graphe figé, métriques à zéro |
| `pedestrian` | Lente (1.4 m/s) | 0–3 slots sur 8 | Rapide (~8 s) | Léger mouvement, coupures partielles |
| `vehicular` | Rapide (8.33 m/s) | 3–6 slots sur 8 | Moyenne (~18 s) | Mouvement ample, coupures plus larges |
| `degraded` | Nulle (tremblement) | 8 slots systématiques | Lente (~35 s) | Point quasi immobile, coupures totales fréquentes |

### Lancement d'un scénario unique (métriques CSV)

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
python3 run_simulations.py --mode sweep --k 8 --r-values 2 4 6 8 10 12 --duration 21600 --repetitions 10

# Générer les animations visuelles
VISUAL=1 python3 run_simulations.py --mode visual
```

## Limites

- Prototype SimPy, pas NS-3 complet (hors scope pour la deadline)
- Taux de coupure calibrés sur des valeurs raisonnables, pas sur mesures réelles
- Pas de modèle Markovien formel (explicitement hors scope)
- Délai de propagation modélisé de façon simplifiée

## Auteurs

Projet de recherche — Master 1 RIST, Blockchain et Technologies Distribuées, Université Félix Houphouët-Boigny, 2025-2026.
