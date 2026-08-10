"""
Simulation d'une attaque par éclipse sur wallet SPV en réseau 3G/4G.

Modèle à événements discrets (SimPy) :
- Un wallet SPV victime dispose de K slots de connexion (entrants/sortants).
- Des pairs honnêtes occupent ces slots en conditions normales.
- Des événements de mobilité/signal (handover, perte de connexion, reconnexion)
  provoquent des re-bootstraps du voisinage P2P -> fenêtres de vulnérabilité.
- Un attaquant contrôlant r adresses tente d'occuper les K slots pendant ces
  fenêtres (S2/S3 : attente de reconnexion / bootstrap).
- Un processus simule l'arrivée périodique de nouveaux blocs et mesure le
  délai avant que la victime en ait connaissance via un slot honnête.
- Un processus de détection surveille la distribution des sous-réseaux des
  pairs et signale une tentative d'éclipse par chute d'entropie.

Ce script est un POINT DE DÉPART volontairement simple. Il ne modélise pas de
chaîne de Markov formelle (hors scope, cf. notes du projet) : les probabilités
d'événements sont exprimées comme taux exponentiels paramétrables.
"""

import argparse
import csv
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

import simpy


# --------------------------------------------------------------------------
# Paramètres de scénario
# --------------------------------------------------------------------------

@dataclass
class ScenarioConfig:
    name: str
    # taux moyen (événements / heure simulée) de perte de connexion / handover
    disconnect_rate: float
    # temps moyen (secondes) pour qu'un wallet reconstitue un voisinage stable
    # après une reconnexion (bootstrap complet)
    mean_reboot_time: float
    # probabilité qu'une reconnexion échoue une première fois (mauvais signal)
    reconnect_retry_prob: float = 0.0


SCENARIOS = {
    "wired": ScenarioConfig(
        name="Référence filaire",
        disconnect_rate=0.02,      # quasi jamais de coupure
        mean_reboot_time=5.0,
        reconnect_retry_prob=0.0,
    ),
    "4g_pedestrian": ScenarioConfig(
        name="4G piéton (<5 km/h)",
        disconnect_rate=0.5,
        mean_reboot_time=15.0,
        reconnect_retry_prob=0.05,
    ),
    "4g_vehicular": ScenarioConfig(
        name="4G véhicule (>30 km/h)",
        disconnect_rate=3.0,       # handovers fréquents
        mean_reboot_time=25.0,
        reconnect_retry_prob=0.15,
    ),
    "degraded_signal": ScenarioConfig(
        name="Zone signal dégradé",
        disconnect_rate=5.0,
        mean_reboot_time=40.0,
        reconnect_retry_prob=0.35,
    ),
}


# --------------------------------------------------------------------------
# État du wallet SPV et métriques
# --------------------------------------------------------------------------

@dataclass
class Metrics:
    vulnerability_windows: list = field(default_factory=list)   # durées (s)
    adverse_slot_seconds: float = 0.0     # slot-secondes occupées par l'attaquant
    total_slot_seconds: float = 0.0       # slot-secondes totales écoulées
    reconstitution_times: list = field(default_factory=list)    # durées (s)
    eclipse_events: int = 0               # nb de fois où K/K slots = attaquant
    propagation_delays: list = field(default_factory=list)
    detection_delays: list = field(default_factory=list)        # durées (s)
    n_detected_windows: int = 0

    def summary(self):
        n_win = len(self.vulnerability_windows)
        return {
            "adverse_occupancy_rate": (
                self.adverse_slot_seconds / self.total_slot_seconds
                if self.total_slot_seconds > 0 else 0.0
            ),
            "mean_vulnerability_window_s": (
                sum(self.vulnerability_windows) / n_win if n_win else 0.0
            ),
            "n_vulnerability_windows": n_win,
            "mean_reconstitution_time_s": (
                sum(self.reconstitution_times) / len(self.reconstitution_times)
                if self.reconstitution_times else 0.0
            ),
            "eclipse_events": self.eclipse_events,
            "mean_propagation_delay_s": (
                sum(self.propagation_delays) / len(self.propagation_delays)
                if self.propagation_delays else 0.0
            ),
            "max_propagation_delay_s": (
                max(self.propagation_delays) if self.propagation_delays else 0.0
            ),
            "detection_rate": (
                self.n_detected_windows / n_win if n_win else 0.0
            ),
            "mean_detection_delay_s": (
                sum(self.detection_delays) / len(self.detection_delays)
                if self.detection_delays else 0.0
            ),
        }


class SPVWallet:
    """Wallet SPV victime avec K slots de connexion."""

    def __init__(self, env: simpy.Environment, k_slots: int, metrics: Metrics,
                 honest_subnet_pool=50, attacker_subnet_pool=2):
        self.env = env
        self.k_slots = k_slots
        self.metrics = metrics
        # Connexion déjà établie au démarrage : slots occupés par des pairs
        # honnêtes (on ne simule pas le bootstrap initial, hors scope).
        self.slots = ["honest"] * k_slots
        # Sous-réseau/IP d'origine de chaque occupant. Hypothèse réaliste :
        # les pairs honnêtes proviennent d'un grand nombre de sous-réseaux
        # distincts (honest_subnet_pool), tandis qu'un attaquant, même avec
        # r identités logiques, dispose en pratique d'un nombre restreint
        # de sous-réseaux réels (attacker_subnet_pool) — c'est cette
        # concentration qui rend une éclipse statistiquement détectable.
        self.honest_subnet_pool = honest_subnet_pool
        self.attacker_subnet_pool = attacker_subnet_pool
        self.slot_subnets = [
            random.randrange(honest_subnet_pool) for _ in range(k_slots)
        ]
        self._last_update = env.now
        # Fenêtre de vulnérabilité ouverte = True juste après une coupure,
        # tant que le voisinage n'est pas reconstitué. L'attaquant ne peut
        # agir activement qu'à ce moment-là (cf. doc : attaque pendant
        # S2/S3, pas en régime établi).
        self.window_open = False
        # Suivi de la fenêtre courante pour la détection (posé par
        # mobility_process, lu par detection_process).
        self.current_window_start = None
        self.current_window_detected = False
        # Entropie de référence (voisinage sain, calculée au démarrage).
        self.baseline_entropy = self._entropy(self.slot_subnets)

    @staticmethod
    def _entropy(subnets):
        """Entropie de Shannon (bits) de la distribution des sous-réseaux
        actuellement occupés. Un voisinage diversifié a une entropie élevée ;
        une éclipse (peu de sous-réseaux distincts, répétés) fait chuter
        cette entropie -- c'est le signal statistique exploité pour la
        détection."""
        occupied = [s for s in subnets if s is not None]
        if not occupied:
            return 0.0
        counts = {}
        for s in occupied:
            counts[s] = counts.get(s, 0) + 1
        n = len(occupied)
        return -sum((c / n) * math.log2(c / n) for c in counts.values())

    def current_entropy(self):
        return self._entropy(self.slot_subnets)

    def _accrue(self):
        """Met à jour les compteurs de slot-secondes avant toute modification."""
        elapsed = self.env.now - self._last_update
        occupied_by_attacker = sum(1 for s in self.slots if s == "attacker")
        occupied_total = sum(1 for s in self.slots if s is not None)
        self.metrics.adverse_slot_seconds += occupied_by_attacker * elapsed
        self.metrics.total_slot_seconds += occupied_total * elapsed
        self._last_update = self.env.now

    def free_slot_index(self):
        for i, occ in enumerate(self.slots):
            if occ is None:
                return i
        return None

    def occupy(self, index: int, who: str):
        self._accrue()
        self.slots[index] = who
        if who == "attacker":
            self.slot_subnets[index] = random.randrange(self.attacker_subnet_pool)
        else:
            self.slot_subnets[index] = random.randrange(self.honest_subnet_pool)
        if all(s == "attacker" for s in self.slots):
            self.metrics.eclipse_events += 1

    def vacate_all(self):
        """Coupure de connexion : tous les slots se vident (handover/reset)."""
        self._accrue()
        self.slots = [None] * self.k_slots
        self.slot_subnets = [None] * self.k_slots


# --------------------------------------------------------------------------
# Processus SimPy
# --------------------------------------------------------------------------

def honest_peer_filler(env, wallet: SPVWallet, rate_per_slot=0.1):
    """Processus qui tente de reremplir les slots libres avec des pairs honnêtes."""
    while True:
        yield env.timeout(random.expovariate(rate_per_slot))
        idx = wallet.free_slot_index()
        if idx is not None:
            wallet.occupy(idx, "honest")


def attacker_process(env, wallet: SPVWallet, r_addresses: int, flood_rate=1.0):
    """
    L'attaquant surveille les slots libres et tente de les occuper avec ses
    r adresses, mais UNIQUEMENT pendant une fenêtre de vulnérabilité ouverte
    (juste après une coupure/handover). En régime établi, il n'a pas d'accès
    privilégié aux slots (hors scope : attaque active permanente / sybil
    massif hors mobilité, cf. notes "ne pas faire").
    """
    while True:
        yield env.timeout(random.expovariate(flood_rate))
        if not wallet.window_open:
            continue
        attacker_used = sum(1 for s in wallet.slots if s == "attacker")
        if attacker_used >= r_addresses:
            continue  # capacité d'adresses épuisée
        idx = wallet.free_slot_index()
        if idx is not None:
            wallet.occupy(idx, "attacker")


def block_propagation_process(env, wallet: SPVWallet, metrics: Metrics,
                               block_interval_s=600):
    """
    Modélise l'arrivée périodique de nouveaux blocs sur le réseau honnête et
    mesure le délai avant que la victime en ait connaissance via un slot
    honnête.

    - Si le wallet a au moins un slot honnête au moment de l'annonce, le
      délai est un simple délai réseau (latence de propagation normale).
    - Si le wallet est totalement éclipsé (aucun slot honnête), il ne peut
      recevoir le bloc qu'une fois qu'un slot honnête réapparaît : le délai
      mesuré inclut alors toute la durée de l'éclipse. C'est la métrique la
      plus directement liée à l'impact utilisateur (double-dépense, retard
      de confirmation, vue tronquée de la chaîne).
    """
    while True:
        yield env.timeout(random.expovariate(1 / block_interval_s))
        broadcast_time = env.now

        if any(s == "honest" for s in wallet.slots):
            delay = random.uniform(0.5, 3.0)  # latence réseau normale
            metrics.propagation_delays.append(delay)
        else:
            # Éclipsé : attend qu'un slot honnête réapparaisse
            while not any(s == "honest" for s in wallet.slots):
                yield env.timeout(1.0)
            delay = env.now - broadcast_time
            metrics.propagation_delays.append(delay)


def detection_process(env, wallet: SPVWallet, metrics: Metrics,
                       check_interval_s=2.0, entropy_drop_threshold=0.5,
                       min_occupied_fraction=0.5):
    """
    Test statistique simple de détection de changement de distribution du
    voisinage (§4.3 du cahier des charges : "détection par changement de
    distribution").

    Surveille périodiquement l'entropie de Shannon des sous-réseaux occupant
    les slots. Si l'entropie chute en dessous d'une fraction
    (entropy_drop_threshold) de l'entropie de référence PENDANT une fenêtre
    de vulnérabilité ouverte, on considère la tentative d'éclipse détectée.

    IMPORTANT : on n'évalue l'entropie qu'une fois au moins
    min_occupied_fraction des slots réoccupés. Juste après une coupure, les
    slots sont vides et l'entropie est trivialement nulle (aucun sous-réseau
    observé) -- ce n'est pas un signal d'attaque, juste l'absence de
    données. Sans ce garde-fou, le test détecterait n'importe quelle
    reconnexion normale, pas spécifiquement une concentration adverse.
    """
    threshold = wallet.baseline_entropy * entropy_drop_threshold
    min_occupied = max(2, math.ceil(wallet.k_slots * min_occupied_fraction))
    while True:
        yield env.timeout(check_interval_s)
        if not wallet.window_open or wallet.current_window_detected:
            continue
        occupied_count = sum(1 for s in wallet.slots if s is not None)
        if occupied_count < min_occupied:
            continue
        if wallet.current_entropy() < threshold:
            wallet.current_window_detected = True
            metrics.n_detected_windows += 1
            if wallet.current_window_start is not None:
                metrics.detection_delays.append(
                    env.now - wallet.current_window_start
                )


def mobility_process(env, wallet: SPVWallet, config: ScenarioConfig, metrics: Metrics):
    """
    Génère les événements de coupure/reconnexion selon le scénario, et mesure
    la fenêtre de vulnérabilité (temps entre coupure et reconstitution d'un
    voisinage majoritairement honnête).
    """
    while True:
        yield env.timeout(random.expovariate(config.disconnect_rate / 3600))
        window_start = env.now
        wallet.vacate_all()
        wallet.window_open = True
        wallet.current_window_start = window_start
        wallet.current_window_detected = False

        # simulate possible retry failure (mauvais signal) avant reconnexion effective
        if random.random() < config.reconnect_retry_prob:
            yield env.timeout(random.expovariate(1 / (config.mean_reboot_time / 2)))

        # attend la reconstitution : on considère le voisinage "reconstitué"
        # quand K slots sont occupés (peu importe par qui, ici) ou après un
        # délai max
        reboot_deadline = env.now + config.mean_reboot_time * 3
        while (
            sum(1 for s in wallet.slots if s is not None) < wallet.k_slots
            and env.now < reboot_deadline
        ):
            yield env.timeout(1.0)

        wallet.window_open = False
        wallet.current_window_start = None
        window_end = env.now
        metrics.vulnerability_windows.append(window_end - window_start)
        metrics.reconstitution_times.append(window_end - window_start)


# --------------------------------------------------------------------------
# Lancement d'un scénario
# --------------------------------------------------------------------------

def run_scenario(scenario_key: str, k_slots=8, r_addresses=6,
                  sim_duration_s=3600 * 6, seed=None, block_interval_s=600):
    if seed is not None:
        random.seed(seed)

    config = SCENARIOS[scenario_key]
    env = simpy.Environment()
    metrics = Metrics()
    wallet = SPVWallet(env, k_slots, metrics)

    env.process(honest_peer_filler(env, wallet))
    env.process(attacker_process(env, wallet, r_addresses))
    env.process(mobility_process(env, wallet, config, metrics))
    env.process(block_propagation_process(env, wallet, metrics, block_interval_s))
    env.process(detection_process(env, wallet, metrics))

    env.run(until=sim_duration_s)

    result = metrics.summary()
    result["scenario"] = scenario_key
    result["scenario_label"] = config.name
    result["k_slots"] = k_slots
    result["r_addresses"] = r_addresses
    return result


def run_all_scenarios(k_slots=8, r_addresses=6, sim_duration_s=3600 * 6,
                        repetitions=5, out_path="../results/donnees/results.csv"):
    rows = []
    for scenario_key in SCENARIOS:
        for rep in range(repetitions):
            res = run_scenario(
                scenario_key,
                k_slots=k_slots,
                r_addresses=r_addresses,
                sim_duration_s=sim_duration_s,
                seed=rep,
            )
            res["repetition"] = rep
            rows.append(res)
            print(f"[{scenario_key}] rep {rep}: "
                  f"occupation_adverse={res['adverse_occupancy_rate']:.3f} "
                  f"fenetre_moy={res['mean_vulnerability_window_s']:.1f}s "
                  f"eclipses={res['eclipse_events']}")

    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with out_file.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nRésultats écrits dans {out_file.resolve()}")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Simulation d'attaque par éclipse sur wallet SPV mobile"
    )
    parser.add_argument("--scenario", choices=list(SCENARIOS.keys()) + ["all"],
                         default="all", help="Scénario à exécuter")
    parser.add_argument("--k", type=int, default=8, help="Nombre de slots K")
    parser.add_argument("--r", type=int, default=6,
                         help="Nombre d'adresses contrôlées par l'attaquant")
    parser.add_argument("--duration", type=float, default=3600 * 6,
                         help="Durée simulée en secondes")
    parser.add_argument("--repetitions", type=int, default=5,
                         help="Nombre de répétitions par scénario")
    parser.add_argument("--out", type=str, default="../results/donnees/results.csv")
    args = parser.parse_args()

    if args.scenario == "all":
        run_all_scenarios(
            k_slots=args.k,
            r_addresses=args.r,
            sim_duration_s=args.duration,
            repetitions=args.repetitions,
            out_path=args.out,
        )
    else:
        res = run_scenario(
            args.scenario, k_slots=args.k, r_addresses=args.r,
            sim_duration_s=args.duration,
        )
        for k, v in res.items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()