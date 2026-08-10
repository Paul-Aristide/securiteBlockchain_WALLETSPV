# Guide de présentation PowerPoint — Sécurité des wallets SPV sur réseaux mobiles 3G/4G

## Structure recommandée du PowerPoint

### Slide 1 : Titre
- **Titre** : Sécurité des wallets SPV sur réseaux mobiles 3G/4G
- **Sous-titre** : Modélisation et simulation d'une attaque par éclipse
- **Auteurs** : Master 1 RIST — Blockchain et Technologies Distribuées — Université Félix Houphouët-Boigny, 2025-2026

---

### Slide 2 : Contexte et problématique
- **Contexte** : wallets SPV sur mobile (lightweight, faible redondance, dépendance aux pairs)
- **Problématique** : Comment les caractéristiques des réseaux mobiles 3G/4G augmentent-elles la faisabilité d'une attaque par éclipse ?
- **Approche** : simulation couplée (réseau mobile + blockchain P2P)

---

### Slide 3 : Architecture du projet
- **Deux couches** :
  - NS-3 : validation des taux de coupure (handovers LTE)
  - Python/SimPy : simulation de l'attaque par éclipse
- **Workflow** :
  ```
  NS-3 (handovers) → taux de coupure → Python (éclipse SPV)
  ├── main.py : simulation événementielle
  ├── sweep.py : balayage r/K
  ├── visual_sim.py : visualisation dynamique
  └── plot_results.py : graphiques statiques
  ```

---

### Slide 4 : Modèle de simulation
- **Wallet SPV** : K slots (K=8), pairs honnêtes vs attaquant
- **Attaquant** : r adresses/IP, occupe les slots pendant les fenêtres de vulnérabilité
- **Fenêtres de vulnérabilité** : coupures dues à la mobilité/handovers → re-bootstrap du voisinage
- **4 scénarios** :
  - `stable` : filaire, aucune coupure
  - `pedestrian` : 0–3 slots déconnectés, reconnexion rapide
  - `vehicular` : 3–6 slots déconnectés, mobilité élevée
  - `degraded` : 8 slots systématiques, reconnexion lente

---

### Slide 5 : Résultats clés — Probabilité d'éclipse
- **Capture à insérer** : `results/metriques/p_eclipse_vs_rk.png`
- **Message** : seuil critique r/K ≈ 1 ; en dessous, éclipse impossible
- **Gradient de risque** : wired < 4G piéton < 4G véhicule ≈ signal dégradé
- **Impact de la mobilité** : fait passer le taux de succès de ~10% à 100% quand r ≥ K

---

### Slide 6 : Résultats clés — Occupation adverse et délais
- **Captures à insérer** :
  - `results/metriques/adverse_occupancy_vs_rk.png`
  - `results/metriques/propagation_delay_vs_rk.png`
- **Message** :
  - Occupation adverse : temps cumulé où l'attaquant contrôle une fraction du voisinage
  - Délai de propagation : jusqu'à ~6.5 min en zone dégradée lors d'éclipse
  - Fenêtres de vulnérabilité : plus longues en véhicule/dégradé

---

### Slide 7 : Résultats clés — Détection par entropie
- **Capture à insérer** : `results/metriques/detection_rate_vs_rk.png`
- **Message** :
  - Test statistique : entropie de Shannon des sous-réseaux
  - Détection précoce : 70–90% dès r/K = 0.5, avant éclipse complète
  - Délai de détection : ~4–5 secondes
  - Limite : efficacité chute si l'attaquant diversifie ses sous-réseaux réels

---

### Slide 8 : Démonstration — Simulations visuelles
- **Action** : lancer les 4 GIFs de démo pendant la présentation
- **Commande pour générer les GIFs** :
  ```bash
  cd python-sim
  python3 visual_sim.py --scenario stable --duration 30
  python3 visual_sim.py --scenario pedestrian --duration 30
  python3 visual_sim.py --scenario vehicular --duration 30
  python3 visual_sim.py --scenario degraded --duration 30
  ```
- **Fichiers GIF** : `results/Demo/anim_stable.gif`, `anim_pedestrian.gif`, `anim_vehicular.gif`, `anim_degraded.gif`
- **Ce qu'on voit** :
  - Wallet SPV au centre (orange)
  - Nœuds honnêtes (bleu) et attaquants (rouge)
  - Connexions dynamiques selon le scénario
  - Métriques temps réel : occupation adverse, entropie, slots déconnectés, alertes d'éclipse

---

### Slide 9 : Validation NS-3
- **Objectif** : valider les taux de coupure utilisés dans le modèle Python
- **Résultat** :
  - Piéton (1.4 m/s) : 6.7 handovers/h
  - Véhicule (8.33 m/s) : 39.7 handovers/h
  - Ratio véhicule/piéton cohérent avec le modèle Python (~6×)
- **Commande pour reproduire** :
  ```bash
  bash scripts/ns3_validate.sh
  ```
- **Fichier de sortie** : `results/donnees/ns3_validation.csv`

---

### Slide 10 : Reproductibilité et commandes
- **Toutes les simulations sont déterministes** (seeds fixes)
- **Commandes principales** :
  ```bash
  # Menu interactif
  python3 run_simulations.py

  # Sweep complet (CSV + PNG)
  python3 run_simulations.py --mode sweep --k 8 --r-values 2 4 6 8 10 12 --duration 21600

  # Simulations visuelles
  python3 run_simulations.py --mode visual --scenarios stable pedestrian vehicular degraded

  # Scénario unique
  python3 run_simulations.py --mode single --scenario 4g_vehicular --k 8 --r 10

  # Tout + NS-3
  python3 run_simulations.py --mode all --ns3
  ```

---

### Slide 11 : Limites et perspectives
- **Limites** :
  - Pas de modèle Markovien formel (hors scope)
  - Taux de coupure calibrés sur valeurs réalistes, pas mesures réelles
  - Détection par entropie sensible à la diversification IP de l'attaquant
- **Perspectives** :
  - Implémenter le modèle Markovien semi-Markovien
  - Calibrer les taux sur mesures NS-3 réelles (plus de runs, trajectoires variées)
  - Étendre à d'autres métriques de détection (latence, corrélation de trafic)
  - Tester sur d'autres scénarios de mobilité (Rural, indoor, etc.)

---

### Slide 12 : Conclusion
- **Résultat principal** : la mobilité ne crée pas la vulnérabilité, mais elle la rend exploitable
- **Seuil critique** : r/K ≈ 1
- **Détection précoce** : possible avant éclipse complète (dès r/K = 0.5)
- **Impact utilisateur** : délais de propagation significatifs en mobilité élevée

---

## Où insérer les captures et médias

| Slide | Fichier à insérer | Type | Chemin |
|-------|-------------------|------|--------|
| 5 | `p_eclipse_vs_rk.png` | PNG | `results/metriques/p_eclipse_vs_rk.png` |
| 6 | `adverse_occupancy_vs_rk.png` | PNG | `results/metriques/adverse_occupancy_vs_rk.png` |
| 6 | `propagation_delay_vs_rk.png` | PNG | `results/metriques/propagation_delay_vs_rk.png` |
| 7 | `detection_rate_vs_rk.png` | PNG | `results/metriques/detection_rate_vs_rk.png` |
| 8 | `anim_stable.gif` | GIF | `results/Demo/anim_stable.gif` |
| 8 | `anim_pedestrian.gif` | GIF | `results/Demo/anim_pedestrian.gif` |
| 8 | `anim_vehicular.gif` | GIF | `results/Demo/anim_vehicular.gif` |
| 8 | `anim_degraded.gif` | GIF | `results/Demo/anim_degraded.gif` |
| 9 | `ns3_validation.csv` | tableau | `results/donnees/ns3_validation.csv` |

### Comment insérer les GIFs dans PowerPoint
- **PowerPoint 2019+** : Insertion > Images > Sélectionner le fichier GIF
- **Alternative** : faire une capture d'écran du GIF en lecture dans un navigateur ou VLC, puis insérer l'image
- **Conseil** : pour la démo live, ouvrir le GIF dans un navigateur ou un lecteur dédié pendant la présentation

---

## Commandes pour préparer la démo

### Générer tous les artefacts de présentation
```bash
# 1. Sweep complet (CSV + graphiques PNG)
python3 run_simulations.py --mode sweep --k 8 --r-values 2 4 6 8 10 12 --duration 21600 --repetitions 10

# 2. Générer les 4 GIFs de démo
python3 run_simulations.py --mode visual --scenarios stable pedestrian vehicular degraded --duration 30 --interval-ms 200

# 3. (Optionnel) Validation NS-3
bash scripts/ns3_validate.sh
```

### Lancer une démo live pendant la présentation
```bash
# Ouvrir un terminal et lancer :
cd python-sim
python3 visual_sim.py --scenario degraded --duration 60 --interval-ms 100
```
Cela sauvegarde `results/Demo/anim_degraded.gif` et, si un display est disponible, ouvre une fenêtre matplotlib animée.

### Vérifier les chemins
- GIFs : `ls results/Demo/`
- PNGs : `ls results/metriques/`
- CSV : `ls results/donnees/`

---

## Points clés à mettre en évidence à l'oral

1. **Deux couches de simulation** : NS-3 pour le réseau mobile, Python pour l'attaque blockchain
2. **4 scénarios contrastés** : stable (immobile) → piéton (0-3 slots) → véhicule (3-6 slots) → dégradé (8 slots)
3. **Seuil r/K ≈ 1** : en dessous, éclipse impossible ; au-dessus, la mobilité fait le reste
4. **Détection précoce** : l'entropie détecte la concentration adverse avant l'éclipse complète (dès r/K = 0.5)
5. **Impact utilisateur** : délais de propagation jusqu'à ~6.5 minutes en zone dégradée

---

## Checklist avant la présentation

- [ ] Tous les PNG sont dans `results/metriques/`
- [ ] Tous les CSV sont dans `results/donnees/`
- [ ] Les 4 GIFs sont dans `results/Demo/` et s'ouvrent correctement
- [ ] La commande `python3 run_simulations.py --mode all` fonctionne sans erreur
- [ ] Avoir un terminal prêt pour la démo live
- [ ] Avoir une capture du graphe NetworkX pour illustrer l'architecture (slide 4)
