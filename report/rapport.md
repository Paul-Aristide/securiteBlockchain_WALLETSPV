# Modélisation et simulation d'une attaque par éclipse sur wallet SPV en réseau 3G/4G

Projet Master 1 — 2025/2026. Simulation à événements discrets (SimPy)
évaluant l'impact de la mobilité (3G/4G) sur la vulnérabilité d'un wallet
SPV à une attaque par éclipse.

## Résultat principal

Une éclipse complète nécessite structurellement `r ≥ K` (adresses
attaquant ≥ slots de connexion), indépendamment de tout facteur réseau.
Mais **la mobilité détermine si ce seuil combinatoire devient exploitable
en pratique** :

| r/K | Filaire | 4G piéton | 4G véhicule | Signal dégradé |
|---|---|---|---|---|
| < 1 | 0 % | 0 % | 0 % | 0 % |
| ≥ 1 | ~0–10 % | 70–80 % | 100 % | 100 % |

Et l'impact utilisateur associé (délai avant connaissance d'un nouveau
bloc) passe de ~2s en régime normal à plusieurs minutes une fois l'éclipse
active (jusqu'à ~6.5 min en signal dégradé). Détails complets :
[`report/rapport.md`](report/rapport.md).

## Structure du repo

```
├── docs/                 # énoncé, bibliographie, notes de cadrage
├── python-sim/           # simulateur SimPy (prototype principal)
│   ├── main.py           # modèle : wallet, attaquant, mobilité, propagation
│   ├── sweep.py          # balayage de paramètres (r, K) sur les 4 scénarios
│   └── plot_results.py   # génération des graphiques
├── ns3/                  # non utilisé (voir choix de scope ci-dessous)
├── results/              # CSV + graphiques générés
├── scripts/
│   └── run_experiments.sh  # pipeline complet : sweep + graphiques
└── report/
    └── rapport.md        # analyse, recommandations, limites
```

## Reproduire les résultats

```bash
cd python-sim
pip install simpy networkx matplotlib pandas numpy
bash ../scripts/run_experiments.sh
```

Génère `results/sweep_results.csv` et 5 graphiques :
`p_eclipse_vs_rk.png`, `adverse_occupancy_vs_rk.png`,
`propagation_delay_vs_rk.png`, `detection_rate_vs_rk.png`,
`vulnerability_window_by_scenario.png`.

Pour un run unique et rapide (debug) :
```bash
python3 main.py --scenario 4g_vehicular --k 8 --r 10 --duration 3600
```

## Couverture du cahier des charges (§4.3)

Les 5 métriques demandées sont implémentées : taux d'occupation adverse,
fenêtre de vulnérabilité, temps de reconstitution, délai de propagation, et
détection par changement de distribution (test d'entropie sur les
sous-réseaux). Seul le balayage continu vitesse/SINR (§5.3) reste en
scénarios discrets plutôt qu'en fonction continue — voir §5 de
[`report/rapport.md`](report/rapport.md) pour le détail des limites.

## Choix de scope

- **Modèle Markovien formel** : hors scope (cf. `docs/notes.md`). Les
  probabilités d'événements sont des taux exponentiels calibrés
  empiriquement, pas dérivées d'une chaîne de Markov démontrée.
- **NS-3** : non implémenté. Le prototype Python (SimPy) couvre les
  métriques demandées avec un coût de développement largement inférieur ;
  NS-3 reste une extension possible si une modélisation réseau plus fine
  (SINR, LTE réel) devient nécessaire.
- **Mobilité isolée** : non étudiée indépendamment de l'attaque, seulement
  en tant que facteur amplificateur de l'éclipse (cf. `docs/notes.md`).

## Limites connues

Voir §5 de [`report/rapport.md`](report/rapport.md) : granularité du modèle
de slot, taux de mobilité non calibrés sur mesures réseau réelles,
attaquant modélisé comme bloquant (pas de falsification active de la
chaîne).