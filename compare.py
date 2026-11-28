import csv
import random
from pathlib import Path

from config_loader import load_config
from network import Network
from main import ALGORITHMS, run_search

TOPOLOGIES = ["ring_50", "grid_5x10", "random_50_deg4", "random_50_deg8", "random_100_deg4"]
TTLS = [5, 25, 100]
NUM_SEARCHES = 200
SEED = 42
RESULTS_DIR = Path("results")


def make_queries(config, count, rng):
    """Sorteia `count` pares (nó de origem, recurso). Todos os recursos existem."""
    nodes = sorted(config["resources"])
    resources = sorted(r for rs in config["resources"].values() for r in rs)
    return [(rng.choice(nodes), rng.choice(resources)) for _ in range(count)]


def run_batch(network, algo, ttl, queries):
    """Executa todas as buscas em sequência (caches persistem dentro do lote)."""
    network.clear_caches()
    rng = random.Random(SEED)
    total_msgs = total_nodes = found = 0
    for origin, resource in queries:
        r = run_search(network, algo, origin, resource, ttl, rng)
        total_msgs += r.messages
        total_nodes += len(r.nodes_involved)
        found += r.found
    n = len(queries)
    return {
        "success_rate": 100 * found / n,
        "avg_messages": total_msgs / n,
        "avg_nodes": total_nodes / n,
    }


def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    rows = []
    for topo in TOPOLOGIES:
        config = load_config(f"configs/{topo}.json")
        network = Network.from_config(config)
        # Mesma sequência de buscas para todos os algoritmos (comparação justa)
        queries = make_queries(config, NUM_SEARCHES, random.Random(SEED))
        for ttl in TTLS:
            for algo in ALGORITHMS:
                stats = run_batch(network, algo, ttl, queries)
                rows.append({"topology": topo, "ttl": ttl, "algo": algo, **stats})

    header = ["topology", "ttl", "algo", "success_rate", "avg_messages", "avg_nodes"]
    with open(RESULTS_DIR / "resultados.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()})

    lines = ["| Topologia | TTL | Algoritmo | Sucesso (%) | Msgs (média) | Nós (média) |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['topology']} | {r['ttl']} | {r['algo']} | "
                     f"{r['success_rate']:.1f} | {r['avg_messages']:.1f} | {r['avg_nodes']:.1f} |")
    table = "\n".join(lines)
    (RESULTS_DIR / "resultados.md").write_text(table + "\n", encoding="utf-8")
    print(table)


if __name__ == "__main__":
    main()