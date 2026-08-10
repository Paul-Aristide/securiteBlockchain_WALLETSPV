"""
Simulation visuelle d'une attaque par éclipse sur wallet SPV.

Architecture :
- Graphe NetworkX : wallet SPV au centre, noeuds honnêtes (bleu), attaquants (rouge).
- 4 scénarios de connectivité : stable, piéton, véhicule, dégradé.
- Animation matplotlib montrant les connexions dynamiques et les métriques.

Exécution :
    python3 visual_sim.py --scenario degraded --duration 120
"""

import argparse
import math
import os
import random
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import networkx as nx

matplotlib.use("Agg")

SCREEN_SERVERS = ["DISPLAY", "WAYLAND_DISPLAY", "MIR_SOCKET"]
HEADLESS = not any(os.environ.get(v) for v in SCREEN_SERVERS)


# ---------------------------------------------------------------------------
# Configuration des scénarios (cohérent avec la demande utilisateur)
# ---------------------------------------------------------------------------

@dataclass
class ScenarioConfig:
    name: str
    disconnect_rate: float          # taux moyen de coupures par heure
    slots_affected_min: int         # slots min déconnectés par coupure
    slots_affected_max: int         # slots max déconnectés par coupure
    mean_reconnect_time: float      # temps moyen de reconnexion (s)
    mobility_speed: float           # vitesse de déplacement du mobile (m/s)
    mobility_amplitude: float       # amplitude du mouvement (m)
    visual_rate_scale: float = 1.0 # facteur d'accélération pour la visualisation


SCENARIOS = {
    "stable": ScenarioConfig(
        name="Stable (filaire)",
        disconnect_rate=0.0,
        slots_affected_min=0,
        slots_affected_max=0,
        mean_reconnect_time=0.0,
        mobility_speed=0.0,
        mobility_amplitude=0.0,
        visual_rate_scale=1.0,
    ),
    "pedestrian": ScenarioConfig(
        name="Piéton (<5 km/h)",
        disconnect_rate=2.0,
        slots_affected_min=0,
        slots_affected_max=3,
        mean_reconnect_time=3.0,
        mobility_speed=1.4,
        mobility_amplitude=2.0,
        visual_rate_scale=120.0,
    ),
    "vehicular": ScenarioConfig(
        name="Véhicule (>30 km/h)",
        disconnect_rate=6.0,
        slots_affected_min=3,
        slots_affected_max=6,
        mean_reconnect_time=5.0,
        mobility_speed=8.33,
        mobility_amplitude=5.0,
        visual_rate_scale=360.0,
    ),
    "degraded": ScenarioConfig(
        name="Zone instable",
        disconnect_rate=12.0,
        slots_affected_min=8,
        slots_affected_max=8,
        mean_reconnect_time=8.0,
        mobility_speed=0.0,
        mobility_amplitude=0.3,
        visual_rate_scale=720.0,
    ),
}


# ---------------------------------------------------------------------------
# État global de la simulation
# ---------------------------------------------------------------------------

@dataclass
class World:
    scenario: ScenarioConfig
    k_slots: int = 8
    n_honest: int = 20
    n_attacker: int = 6
    seed: int = 42

    wallet_node: str = "wallet"
    honest_nodes: list = field(default_factory=list)
    attacker_nodes: list = field(default_factory=list)

    slots: list = field(default_factory=list)
    slot_subnets: list = field(default_factory=list)
    slot_affected: list = field(default_factory=list)

    wallet_x: float = 0.0
    wallet_y: float = 0.0
    wallet_vx: float = 0.0
    wallet_vy: float = 0.0

    vulnerability_windows: list = field(default_factory=list)
    adverse_slot_seconds: float = 0.0
    total_slot_seconds: float = 0.0
    eclipse_events: int = 0
    detection_delays: list = field(default_factory=list)
    n_detected: int = 0
    current_window_start: float = 0.0
    current_window_detected: bool = False
    window_open: bool = False
    baseline_entropy: float = 0.0
    _last_update: float = 0.0

    time: float = 0.0
    pending_disconnect_at: float = 0.0
    pending_reconnect_at: float = 0.0
    in_reconnect: bool = False
    affected_indices: list = field(default_factory=list)

    def __post_init__(self):
        random.seed(self.seed)
        self.honest_nodes = [f"honest_{i}" for i in range(self.n_honest)]
        self.attacker_nodes = [f"attacker_{i}" for i in range(self.n_attacker)]
        self.slots = ["honest"] * self.k_slots
        self.slot_subnets = [random.randrange(50) for _ in range(self.k_slots)]
        self.slot_affected = [False] * self.k_slots
        self.baseline_entropy = self._entropy(self.slot_subnets)
        self._last_update = 0.0
        self.pending_disconnect_at = 0.0

    @staticmethod
    def _entropy(subnets):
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
        elapsed = self.time - self._last_update
        if elapsed <= 0:
            return
        occupied_by_attacker = sum(1 for s in self.slots if s == "attacker")
        occupied_total = sum(1 for s in self.slots if s is not None)
        self.adverse_slot_seconds += occupied_by_attacker * elapsed
        self.total_slot_seconds += occupied_total * elapsed
        self._last_update = self.time

    def occupy(self, index: int, who: str):
        self._accrue()
        self.slots[index] = who
        self.slot_affected[index] = False
        if who == "attacker":
            self.slot_subnets[index] = random.randrange(2)
        else:
            self.slot_subnets[index] = random.randrange(50)
        if all(s == "attacker" for s in self.slots):
            self.eclipse_events += 1

    def vacate_some(self, indices: list):
        self._accrue()
        for i in indices:
            self.slots[i] = None
            self.slot_subnets[i] = None
            self.slot_affected[i] = True

    def step(self, dt: float = 1.0):
        self.time += dt

        if self.scenario.mobility_speed > 0 or self.scenario.mobility_amplitude > 0:
            self.wallet_vx += random.uniform(-0.02, 0.02)
            self.wallet_vy += random.uniform(-0.02, 0.02)
            speed = math.hypot(self.wallet_vx, self.wallet_vy)
            max_speed = self.scenario.mobility_speed * dt
            if speed > max_speed and max_speed > 0:
                self.wallet_vx = (self.wallet_vx / speed) * max_speed
                self.wallet_vy = (self.wallet_vy / speed) * max_speed
            self.wallet_x += self.wallet_vx * dt
            self.wallet_y += self.wallet_vy * dt
            self.wallet_vx *= 0.95
            self.wallet_vy *= 0.95
        else:
            self.wallet_x = 0.0
            self.wallet_y = 0.0
            self.wallet_vx = 0.0
            self.wallet_vy = 0.0

        if not self.in_reconnect:
            if self.time >= self.pending_disconnect_at:
                self._trigger_disconnect()
        else:
            if self.time >= self.pending_reconnect_at:
                self._finish_reconnect()

        if any(s is None for s in self.slots):
            free = [i for i, s in enumerate(self.slots) if s is None]
            idx = random.choice(free)
            if self.window_open and random.random() < 0.6:
                self.occupy(idx, "attacker")
            else:
                self.occupy(idx, "honest")

        if self.window_open and not self.current_window_detected:
            occupied = sum(1 for s in self.slots if s is not None)
            if occupied >= max(2, math.ceil(self.k_slots * 0.5)):
                if self.current_entropy() < self.baseline_entropy * 0.5:
                    self.current_window_detected = True
                    self.n_detected += 1
                    self.detection_delays.append(self.time - self.current_window_start)

    def _trigger_disconnect(self):
        if self.scenario.disconnect_rate == 0:
            return
        self.window_open = True
        self.current_window_start = self.time
        self.current_window_detected = False
        n = random.randint(self.scenario.slots_affected_min,
                           self.scenario.slots_affected_max)
        if n > 0:
            indices = random.sample(range(self.k_slots), n)
            self.vacate_some(indices)
            self.affected_indices = indices
        else:
            self.affected_indices = []
        self.in_reconnect = True
        self.pending_reconnect_at = self.time + random.expovariate(
            1.0 / self.scenario.mean_reconnect_time
        )
        interval = random.expovariate(
            self.scenario.disconnect_rate / 3600 * self.scenario.visual_rate_scale
        )
        self.pending_disconnect_at = self.time + interval

    def _finish_reconnect(self):
        self.in_reconnect = False
        self.window_open = False
        window_end = self.time
        self.vulnerability_windows.append(window_end - self.current_window_start)
        self.current_window_start = None
        self.affected_indices = []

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
            "eclipse_events": self.eclipse_events,
            "detection_rate": (
                self.n_detected / n_win if n_win else 0.0
            ),
            "mean_detection_delay_s": (
                sum(self.detection_delays) / len(self.detection_delays)
                if self.detection_delays else 0.0
            ),
        }


# ---------------------------------------------------------------------------
# Construction du graphe pour l'affichage
# ---------------------------------------------------------------------------

def build_display_graph(world: World):
    G = nx.Graph()
    G.add_node(world.wallet_node, kind="wallet",
               pos=(world.wallet_x, world.wallet_y))
    angle_step = 2 * math.pi / world.n_honest
    radius = 3.0
    for i, n in enumerate(world.honest_nodes):
        angle = i * angle_step
        x = world.wallet_x + radius * math.cos(angle)
        y = world.wallet_y + radius * math.sin(angle)
        G.add_node(n, kind="honest", pos=(x, y))
    a_radius = 5.0
    for i, n in enumerate(world.attacker_nodes):
        angle = i * 2 * math.pi / world.n_attacker + math.pi / 8
        x = world.wallet_x + a_radius * math.cos(angle)
        y = world.wallet_y + a_radius * math.sin(angle)
        G.add_node(n, kind="attacker", pos=(x, y))
    for idx, who in enumerate(world.slots):
        if who == "honest":
            G.add_edge(world.wallet_node, world.honest_nodes[idx % world.n_honest])
        elif who == "attacker":
            G.add_edge(world.wallet_node, world.attacker_nodes[idx % world.n_attacker])
    return G


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------

def animate_simulation(scenario_key: str, duration_s: float = 120, interval_ms: int = 50):
    config = SCENARIOS[scenario_key]
    world = World(scenario=config, seed=0)
    if config.disconnect_rate > 0:
        world.pending_disconnect_at = random.uniform(0.3, 1.5)
    else:
        world.pending_disconnect_at = float("inf")

    fig, (ax_net, ax_metrics) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Simulation éclipse SPV — {config.name}", fontsize=14)

    ax_net.set_title("Réseau P2P (wallet + pairs)")
    ax_net.set_aspect("equal")
    ax_net.axis("off")

    ax_metrics.set_title("Métriques en temps réel")
    ax_metrics.set_xlim(0, duration_s)
    ax_metrics.set_ylim(0, 1.1)
    ax_metrics.set_xlabel("Temps (s)")
    ax_metrics.grid(True, alpha=0.3)

    times = []
    occ_hist = []
    ent_hist = []
    affected_hist = []

    def init():
        return []

    def update(frame):
        dt = interval_ms / 1000.0
        world.step(dt)
        times.append(world.time)
        occ = sum(1 for s in world.slots if s == "attacker") / world.k_slots
        ent = world.current_entropy() / world.baseline_entropy if world.baseline_entropy > 0 else 0
        n_affected = sum(1 for flag in world.slot_affected if flag)
        occ_hist.append(occ)
        ent_hist.append(ent)
        affected_hist.append(n_affected)

        ax_net.clear()
        ax_net.set_aspect("equal")
        ax_net.axis("off")
        ax_net.set_title("Réseau P2P (wallet + pairs)")

        G = build_display_graph(world)
        pos = nx.get_node_attributes(G, "pos")
        node_colors = []
        for n in G.nodes():
            kind = G.nodes[n].get("kind", "honest")
            if kind == "wallet":
                node_colors.append("orange")
            elif kind == "attacker":
                node_colors.append("red")
            else:
                node_colors.append("skyblue")

        nx.draw_networkx_edges(G, pos, ax=ax_net, alpha=0.3, width=1.0)
        nx.draw_networkx_nodes(G, pos, ax=ax_net, node_color=node_colors,
                               node_size=300, alpha=0.9)
        labels = {n: "" for n in G.nodes()}
        labels[world.wallet_node] = "SPV"
        nx.draw_networkx_labels(G, pos, labels, ax=ax_net, font_size=10)

        if world.eclipse_events > 0:
            ax_net.text(0.5, 0.95, "ALERTE : ÉCLIPSE DÉTECTÉE",
                        transform=ax_net.transAxes, ha="center", va="top",
                        color="red", fontsize=12, weight="bold")

        ax_metrics.clear()
        ax_metrics.set_title("Métriques en temps réel")
        ax_metrics.set_xlim(0, max(duration_s, world.time + 10))
        ax_metrics.set_ylim(0, 1.1)
        ax_metrics.set_xlabel("Temps (s)")
        ax_metrics.grid(True, alpha=0.3)
        ax_metrics.plot(times, occ_hist, label="Occupation adverse (attaquant/K)", color="red")
        ax_metrics.plot(times, ent_hist, label="Entropie normalisée", color="blue")
        ax_metrics.legend(loc="upper right")

        summary = world.summary()
        n_affected_now = sum(1 for flag in world.slot_affected if flag)
        textstr = (
            f"Temps: {world.time:.1f}s\n"
            f"Slots attaquant: {sum(1 for s in world.slots if s == 'attacker')}/{world.k_slots}\n"
            f"Slots déconnectés: {n_affected_now}\n"
            f"Fenêtres vulnérabilité: {summary['n_vulnerability_windows']}\n"
            f"Événements éclipse: {world.eclipse_events}\n"
            f"Détection: {summary['detection_rate']:.0%}"
        )
        ax_net.text(0.02, 0.02, textstr, transform=ax_net.transAxes,
                    va="bottom", ha="left", fontsize=9,
                    bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))

        artists = []
        for coll in ax_net.collections:
            artists.append(coll)
        for line in ax_metrics.lines:
            artists.append(line)
        return artists

    ani = animation.FuncAnimation(
        fig, update, init_func=init,
        frames=int(duration_s / (interval_ms / 1000.0)),
        interval=interval_ms, blit=False
    )

    out_dir = Path(__file__).parent.parent / "results" / "Demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"anim_{scenario_key}.gif"
    print(f"Sauvegarde de l'animation vers {out_path} ...")
    ani.save(str(out_path), writer="pillow", fps=20)
    print("Terminé.")

    if not HEADLESS:
        plt.show()
    else:
        plt.close(fig)
    return ani


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Simulation visuelle d'attaque par éclipse SPV"
    )
    parser.add_argument("--scenario", choices=list(SCENARIOS.keys()), default="stable")
    parser.add_argument("--duration", type=float, default=120, help="Durée simulée (s)")
    parser.add_argument("--interval-ms", type=int, default=50, help="Pas de temps anim (ms)")
    args = parser.parse_args()
    animate_simulation(args.scenario, args.duration, args.interval_ms)


if __name__ == "__main__":
    main()
