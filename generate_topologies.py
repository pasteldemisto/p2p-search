import json
import math
import random
from pathlib import Path

from config_loader import load_config

OUT_DIR = Path("configs")


def node_ids(n):
    return [f"n{i}" for i in range(1, n + 1)]


def make_resources(nodes, per_node=2):
    """Cada nó guarda `per_node` recursos únicos (r1, r2, ... sem repetição)."""
    resources = {}
    counter = 1
    for node in nodes:
        resources[node] = [f"r{counter + k}" for k in range(per_node)]
        counter += per_node
    return resources


def ring_edges(nodes):
    return [[nodes[i], nodes[(i + 1) % len(nodes)]] for i in range(len(nodes))]


def grid_edges(rows, cols):
    nodes = node_ids(rows * cols)
    edges = []
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            if c + 1 < cols:
                edges.append([nodes[idx], nodes[idx + 1]])
            if r + 1 < rows:
                edges.append([nodes[idx], nodes[idx + cols]])
    return nodes, edges


def random_edges(nodes, max_neighbors, avg_degree, rng):
    """Começa com um anel (garante conexidade e grau 2) e adiciona arestas
    aleatórias até atingir o grau médio, respeitando max_neighbors."""
    edges = ring_edges(nodes)
    existing = {frozenset(e) for e in edges}
    degree = {n: 2 for n in nodes}
    target = len(nodes) * avg_degree // 2
    attempts = 0
    while len(edges) < target and attempts < 100 * len(nodes):
        attempts += 1
        a, b = rng.sample(nodes, 2)
        if frozenset((a, b)) in existing:
            continue
        if degree[a] >= max_neighbors or degree[b] >= max_neighbors:
            continue
        edges.append([a, b])
        existing.add(frozenset((a, b)))
        degree[a] += 1
        degree[b] += 1
    return edges


def circular_positions(nodes):
    """Nós distribuídos em círculo (só para o desenho)."""
    n = len(nodes)
    return {
        node: [round(math.cos(2 * math.pi * i / n), 4), round(math.sin(2 * math.pi * i / n), 4)]
        for i, node in enumerate(nodes)
    }


def grid_positions(rows, cols):
    """Nós em grade, linha 1 no topo (só para o desenho)."""
    nodes = node_ids(rows * cols)
    return {nodes[r * cols + c]: [c, -r] for r in range(rows) for c in range(cols)}


def write_config(name, nodes, edges, min_neighbors, max_neighbors, positions=None):
    config = {
        "num_nodes": len(nodes),
        "min_neighbors": min_neighbors,
        "max_neighbors": max_neighbors,
        "resources": make_resources(nodes),
        "edges": edges,
    }
    if positions:
        config["positions"] = positions   # campo opcional, usado só para desenhar
    path = OUT_DIR / f"{name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    load_config(path)  # valida com as mesmas regras do programa
    print(f"{path}: {len(nodes)} nós, {len(edges)} arestas (válida)")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    rng = random.Random(42)

    nodes = node_ids(50)
    write_config("ring_50", nodes, ring_edges(nodes), 2, 2, circular_positions(nodes))

    grid_nodes, edges = grid_edges(5, 10)
    write_config("grid_5x10", grid_nodes, edges, 2, 4, grid_positions(5, 10))

    write_config("random_50_deg4", nodes, random_edges(nodes, 4, 3, rng), 2, 4)
    write_config("random_50_deg8", nodes, random_edges(nodes, 8, 6, rng), 2, 8)

    nodes100 = node_ids(100)
    write_config("random_100_deg4", nodes100, random_edges(nodes100, 4, 3, rng), 2, 4)


if __name__ == "__main__":
    main()