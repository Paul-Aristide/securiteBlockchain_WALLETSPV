# Modélisation et simulation d'une attaque par éclipse sur wallet SPV en réseau 3G/4G

## 1. Objectif

Évaluer, par simulation à événements discrets, dans quelle mesure la mobilité
(handovers, pertes de signal, reconnexions) augmente la vulnérabilité d'un
wallet SPV à une attaque par éclipse, par rapport à une connexion filaire
stable.

**Hors scope (volontairement)** : modèle Markovien formel avec démonstration
mathématique complète, et étude isolée de l'impact de la mobilité sans lien
avec l'attaque.

## 2. Modèle

- Wallet SPV victime disposant de **K slots** de connexion (K = 8 dans nos
  expériences, valeur usuelle pour un client SPV léger).
- Attaquant contrôlant **r adresses/IP**, capable d'occuper au plus r slots
  simultanément.
- Événements de mobilité générés selon un taux exponentiel par scénario :
  chaque coupure vide tous les slots et ouvre une **fenêtre de
  vulnérabilité**, pendant laquelle l'attaquant et les pairs honnêtes sont en
  concurrence pour réoccuper les slots libres. Hors fenêtre, l'attaquant n'a
  pas d'accès privilégié (hypothèse : en régime établi, le voisinage est
  stable et l'attaque frontale échoue).
- 4 scénarios comparatifs : `wired` (référence), `4g_pedestrian`,
  `4g_vehicular`, `degraded_signal` — se distinguant par le taux de coupure et
  le temps moyen de reconstitution du voisinage.

Détails d'implémentation : `python-sim/main.py`, `python-sim/sweep.py`.

## 3. Résultats

### 3.1 Effet de seuil r/K

| r/K | wired | 4G piéton | 4G véhicule | Signal dégradé |
|-----|-------|-----------|-------------|-----------------|
| ≤ 0.75 | 0.00 | 0.00 | 0.00 | 0.00 |
| ≥ 1.00 | 0.10 | 0.70 | 1.00 | 1.00 |

*(P(éclipse) = proportion de simulations avec au moins un événement
d'éclipse complète, sur 10 répétitions par point)*

Voir `results/metriques/p_eclipse_vs_rk.png`.

**Lecture** : tant que l'attaquant contrôle moins d'adresses que de slots
disponibles (`r < K`), l'éclipse complète est structurellement impossible,
quel que soit le scénario — c'est une contrainte combinatoire, pas un effet
de la mobilité. Le résultat intéressant est ce qui se passe **une fois ce
seuil franchi** :

- En **filaire**, même avec `r ≥ K`, l'éclipse reste rare (P ≈ 0.10) : sans
  coupure de connexion, l'attaquant n'a quasiment jamais l'occasion de
  raccrocher ses adresses aux slots libérés.
- En **4G piéton**, la probabilité grimpe déjà à 0.70 : les handovers,
  même peu fréquents, suffisent à ouvrir des fenêtres exploitables.
- En **4G véhicule** et **signal dégradé**, l'éclipse devient quasi
  certaine (P = 1.00) dès que `r ≥ K`.

**Conclusion clé** : la mobilité ne crée pas la vulnérabilité (le seuil
combinatoire `r ≥ K` existe indépendamment), mais elle est ce qui la rend
**exploitable en pratique**. Un attaquant disposant des ressources
suffisantes (`r ≥ K`) voit son taux de succès passer de ~10 % à 100 % selon
que la victime est fixe ou mobile.

### 3.2 Délai de propagation d'un bloc

Résultats du run de référence (K = 8, 10 répétitions, 6h simulées par point) :

| Scénario | Délai normal (r/K < 1) | Délai avec éclipse (r/K ≥ 1) |
|---|---|---|
| Filaire | 1.8 s | 1.8 s (éclipse jamais atteinte) |
| 4G piéton | ~1.8 s | **192.8 s (~3.2 min)** |
| 4G véhicule | ~1.9 s | **348.2 s (~5.8 min)** |
| Signal dégradé | ~1.9 s | **391.7 s (~6.5 min)** |

Voir `results/metriques/propagation_delay_vs_rk.png`.

**Lecture** : tant qu'aucune éclipse n'est possible, le délai reste au niveau
de la latence réseau de base (~2s) quel que soit le scénario — la mobilité
seule, sans éclipse effective, n'a pas d'impact mesurable sur ce délai. Dès
que `r/K ≥ 1` rend l'éclipse possible, le délai bondit de 2 à 3 ordres de
grandeur, et l'ampleur de ce saut suit la même hiérarchie que la probabilité
d'éclipse (piéton < véhicule < dégradé). C'est le résultat le plus parlant
en termes d'impact utilisateur : un wallet éclipsé en zone de signal
dégradé peut rester jusqu'à ~6.5 minutes en moyenne sans connaissance d'un
nouveau bloc, une fenêtre largement suffisante pour une double-dépense
ciblée ou une désynchronisation exploitable.

### 3.4 Détection par changement de distribution du voisinage

Test statistique implémenté (§4.3 du cahier des charges, 5ᵉ métrique) :
entropie de Shannon des sous-réseaux d'origine des pairs occupant les slots.
Hypothèse de modélisation : les pairs honnêtes proviennent d'un grand
nombre de sous-réseaux distincts, tandis qu'un attaquant, même avec `r`
identités logiques, dispose en pratique d'un nombre restreint de
sous-réseaux réels — cette concentration fait chuter l'entropie observable.
Détection déclenchée si l'entropie courante passe sous 50 % de l'entropie
de référence (voisinage sain), une fois au moins la moitié des slots
réoccupés (pour éviter de confondre "slots encore vides après coupure" et
"concentration adverse").

Résultats (K = 8, attaquant limité à 2 sous-réseaux réels) :

| r/K | wired | 4G piéton | 4G véhicule | Signal dégradé |
|---|---|---|---|---|
| 0.25 | 0.00 | 0.02 | 0.03 | 0.05 |
| 0.50 | 0.10 | 0.70 | 0.85 | 0.85 |
| ≥ 0.75 | 0.10 | 0.86–0.87 | 0.82–0.91 | 0.85–0.88 |

Délai moyen de détection, une fois l'attaque significative (r/K ≥ 0.5) :
**~4 à 5 secondes**, stable entre scénarios.

**Résultat notable** : la détection dépasse déjà 70–90 % dès `r/K = 0.5`,
alors que la probabilité d'éclipse complète y est encore nulle (cf. §3.1).
Le test capte donc une tentative de concentration adverse **avant** qu'elle
n'aboutisse à une éclipse totale — un signal exploitable comme alerte
précoce, en amont du pire cas.

**Limite importante** : ce résultat dépend directement de l'hypothèse que
l'attaquant dispose d'une diversité de sous-réseaux réels limitée. Un test
de sensibilité (non inclus dans le sweep principal) montre que faire passer
ce paramètre de 2 à 3 sous-réseaux fait chuter le taux de détection de
~90 % à ~47 % dans les mêmes conditions : un attaquant plus sophistiqué,
répartissant ses adresses sur davantage de sous-réseaux réels, réduit
significativement l'efficacité de ce test. La détection par entropie n'est
donc pas robuste face à un adversaire qui investit dans la diversité d'IP.

### 3.5 Occupation adverse et fenêtres de vulnérabilité

Voir `results/metriques/adverse_occupancy_vs_rk.png` et
`results/metriques/vulnerability_window_by_scenario.png`.

- Le taux d'occupation adverse moyen suit la même hiérarchie
  (`wired < pedestrian < vehicular ≈ degraded`), confirmant que ce n'est pas
  seulement la probabilité d'éclipse totale qui augmente, mais aussi le temps
  cumulé pendant lequel l'attaquant contrôle une fraction significative du
  voisinage — pertinent pour des attaques partielles (censure de
  transactions, double-dépense ciblée) qui n'exigent pas un contrôle total
  des K slots.
- Les fenêtres de vulnérabilité sont mécaniquement plus longues et plus
  fréquentes dans les scénarios à fort taux de handover ou signal dégradé,
  ce qui est cohérent avec le modèle : la fenêtre dure le temps que le
  voisinage se reconstitue après une coupure, et un signal dégradé allonge
  ce temps de reconstitution (plus de tentatives de reconnexion échouées).

## 4. Recommandations

1. **Diversification proactive du voisinage** : ne pas attendre une
   coupure pour renouveler les pairs. Un wallet qui maintient en permanence
   un excédent de connexions candidates (au-delà de K) réduit la fenêtre où
   il dépend entièrement de la reconnexion post-coupure.
2. **Détection de changement brutal de distribution du voisinage** : nos
   résultats (§3.4) montrent qu'un test simple basé sur l'entropie des
   sous-réseaux d'origine des pairs détecte une tentative de concentration
   adverse dans 70 à 90 % des cas, souvent **avant** qu'une éclipse complète
   ne soit atteinte, avec un délai de détection de l'ordre de 4-5 secondes.
   C'est un mécanisme à faible coût à intégrer côté client. Limite à
   documenter clairement : son efficacité chute fortement (~90 % → ~47 %)
   face à un attaquant qui diversifie ses sous-réseaux réels — ce n'est donc
   pas une protection suffisante à elle seule, mais un signal utile en
   complément d'autres mesures.
3. **Timers de reconnexion adaptatifs** : nos résultats montrent que le
   temps de reconstitution du voisinage est le paramètre qui pèse le plus
   sur la fenêtre de vulnérabilité. Un backoff mal calibré en environnement
   mobile (trop de tentatives rapprochées, ou au contraire trop lent)
   allonge cette fenêtre inutilement.
4. **Whitelisting de pairs de confiance persistants** : conserver quelques
   connexions à des pairs connus et éprouvés (pas nécessairement dans les K
   slots actifs, mais en réserve) pour raccourcir le temps de
   reconstitution après une coupure, sans dépendre uniquement de la
   découverte de nouveaux pairs.
5. **Alerte utilisateur au-delà d'un délai anormal** : un client SPV
   pourrait signaler explicitement à l'utilisateur si aucun nouveau bloc
   n'a été reçu depuis un seuil (par exemple 3–5 minutes, cohérent avec les
   délais mesurés en §3.2), plutôt que de rester silencieusement
   désynchronisé — utile en particulier avant de valider une transaction
   entrante.
6. **Priorité pratique** : ces mesures ont le plus d'impact précisément
   dans les scénarios où nos résultats montrent le risque le plus élevé —
   mobilité soutenue et zones de signal dégradé. Un wallet utilisé
   principalement en connexion fixe est nettement moins exposé, ce qui
   suggère de prioriser ces protections dans les clients mobiles plutôt que
   desktop.

## 5. Limites

- Le modèle simplifie l'occupation de slot à un état binaire
  (honnête/attaquant), sans distinguer slots entrants/sortants.
- Les taux de coupure/reconnexion par scénario sont des valeurs de départ
  raisonnables mais non calibrées sur des mesures réseau réelles.
- Le test de détection par entropie (§3.4) suppose une diversité de
  sous-réseaux limitée côté attaquant ; son efficacité n'est pas garantie
  face à un adversaire diversifiant ses IP réelles (cf. limite détaillée en
  §3.4).
- Volontairement, aucun modèle Markovien formel n'a été développé (hors
  scope défini en amont) ; les résultats reposent sur la simulation
  empirique (10 répétitions par point, à affiner si le temps le permet).
- Les scénarios de mobilité restent discrets (4 catégories) plutôt qu'un
  balayage continu de la vitesse et du SINR tel que suggéré en §5.3 du
  cahier des charges ; les seuils identifiés (r/K ≈ 1) sont donc valables
  par catégorie de scénario, pas en fonction continue de ces paramètres
  physiques.

## 6. Validation partielle par simulation NS-3

Pour évaluer la calibration des taux de coupure utilisés dans le prototype
Python, une preuve de concept a été réalisée sur NS-3 (module `lte`,
exemple `lena-x2-handover-measures`, un UE traversant deux eNodeB en
ligne droite, distance inter-eNB = 500 m).

| Scénario | Vitesse | Taux de handover NS-3 (/h) | `disconnect_rate` Python (/h) | Ratio |
|---|---|---|---|---|
| Piéton | 1.4 m/s | 6.7 | 0.5 | ×13.4 |
| Véhicule | 8.33 m/s | 39.7 | 3.0 | ×13.2 |

**Méthode** : le taux NS-3 est estimé à partir d'un seul passage de l'UE
entre les deux eNodeB (un seul événement de handover observé par run),
converti en taux horaire en supposant une distance inter-handover
représentative de ~755 m (moyenne des deux positions de déclenchement
observées). **Limite importante** : il s'agit d'un seul run par vitesse,
sans répétition ni variation de trajectoire — un ordre de grandeur, pas une
estimation statistiquement robuste.

**Lecture** : le taux absolu de handovers radio (NS-3) est systématiquement
~13× plus élevé que le `disconnect_rate` P2P utilisé côté Python — écart
attendu et plausible, puisqu'un handover X2 est généralement transparent au
niveau IP/TCP et ne provoque pas nécessairement une reconnexion P2P.
Le résultat le plus utile ici n'est pas l'échelle absolue mais le
**ratio entre scénarios** : NS-3 donne un ratio véhicule/piéton de 5.9,
quasi identique au ratio de 6.0 utilisé dans le modèle Python. Cette
cohérence relative apporte une validation partielle de l'hypothèse
structurante du modèle (la fréquence de perturbation croît proportionnellement
à la vitesse, dans une proportion comparable à celle observée sur une
simulation réseau réelle), sans valider l'échelle absolue des taux utilisés.

## 7. Reproductibilité

```bash
cd python-sim
pip install simpy networkx matplotlib pandas numpy
bash ../scripts/run_experiments.sh
```

Résultats regénérés dans `results/donnees/` : `sweep_results.csv` et les 3 graphiques
cités ci-dessus.



# NS-3 — Validation partielle de calibration

Ce dossier ne contient **pas** de réimplémentation complète de l'attaque par
éclipse en NS-3 (choix de scope assumé, voir `README.md` racine et
`report/rapport.md` §7). Il contient une **preuve de concept ciblée** :
valider l'ordre de grandeur du `disconnect_rate` utilisé dans le prototype
Python (`python-sim/main.py`) à partir d'une vraie simulation réseau LTE.

## Ce qui a été fait

Utilisation de l'exemple NS-3 `src/lte/examples/lena-x2-handover-measures.cc`
(module `lte`, handover X2 basé sur les mesures RSRQ, 2 eNodeB espacés de
500 m, 1 UE traversant en ligne droite). Un patch minimal a été appliqué
pour horodater les événements de handover (voir
`lena-x2-handover-measures-patched.cc` dans ce dossier — copie du fichier
source modifié, à réappliquer dans
`ns-3-dev/src/lte/examples/lena-x2-handover-measures.cc` pour reproduire).

Patch appliqué (fonction `NotifyHandoverStartUe`) : ajout d'un
`std::cout << "[t=" << Simulator::Now().GetSeconds() << "s] "` avant
l'affichage existant.

## Reproduire

Depuis `ns-3-dev/`, après avoir réappliqué le patch :

```bash
./ns3 build
./ns3 run "lena-x2-handover-measures --speed=1.4 --simTime=1200"   # piéton, ~5 km/h
./ns3 run "lena-x2-handover-measures --speed=8.33 --simTime=300"   # véhicule, ~30 km/h
```

## Résultats obtenus

| Scénario | Vitesse | Handover observé à | Taux estimé (/h) | `disconnect_rate` Python (/h) |
|---|---|---|---|---|
| Piéton | 1.4 m/s | t = 536.72 s | 6.7 | 0.5 |
| Véhicule | 8.33 m/s | t = 91.2 s | 39.7 | 3.0 |

Analyse complète : `report/rapport.md`, §6.

## Limites

- Un seul UE, un seul passage entre 2 eNodeB par run — pas de répétitions,
  pas de statistique robuste (ordre de grandeur seulement).
- Ne modélise pas l'attaque par éclipse elle-même, uniquement la couche
  mobilité/handover, pour comparaison avec le paramètre Python.
- `--numberOfUes` n'est pas un paramètre exposé par cet exemple (contrairement
  à `--speed`, `--simTime`, `--enbTxPowerDbm`).