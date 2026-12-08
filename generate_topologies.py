import argparse
import json
import math
import os
import random
import sys

from config_loader import validate_config, ConfigError


def node_name(i):
    return f"n{i}"


def make_resources(n, per_node):
    return {
        node_name(i): [f"r{(i - 1) * per_node + j}" for j in range(1, per_node + 1)]
        for i in range(1, n + 1)
    }


def ring_edges(n):
    if n < 3:
        raise ValueError("O anel exige pelo menos 3 nós")
    return [[node_name(i), node_name(i % n + 1)] for i in range(1, n + 1)]


def grid_shape(n):
    for rows in range(math.isqrt(n), 1, -1):
        if n % rows == 0:
            return rows, n // rows
    raise ValueError(f"Não é possível montar uma grade com {n} nós (precisa ter divisor >= 2)")


def grid_edges(n):
    rows, cols = grid_shape(n)
    edges = []
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c + 1
            if c + 1 < cols:
                edges.append([node_name(i), node_name(i + 1)])
            if r + 1 < rows:
                edges.append([node_name(i), node_name(i + cols)])
    return edges


def _try_random(n, min_n, max_n, extra, rng):
    adj = {i: set() for i in range(1, n + 1)}
    order = list(adj)
    rng.shuffle(order)

    # 1) árvore aleatória: garante que a rede é conectada
    for idx in range(1, n):
        parents = [p for p in order[:idx] if len(adj[p]) < max_n]
        if not parents:
            return None
        p, v = rng.choice(parents), order[idx]
        adj[p].add(v)
        adj[v].add(p)

    # 2) completa o mínimo de vizinhos
    while True:
        deficient = [v for v in adj if len(adj[v]) < min_n]
        if not deficient:
            break
        v = rng.choice(deficient)
        candidates = [u for u in adj if u != v and u not in adj[v] and len(adj[u]) < max_n]
        if not candidates:
            return None
        u = rng.choice(candidates)
        adj[v].add(u)
        adj[u].add(v)

    # 3) arestas extras aleatórias (respeitando o máximo)
    added = tries = 0
    while added < extra and tries < extra * 20:
        tries += 1
        a, b = rng.sample(list(adj), 2)
        if b in adj[a] or len(adj[a]) >= max_n or len(adj[b]) >= max_n:
            continue
        adj[a].add(b)
        adj[b].add(a)
        added += 1

    return [[node_name(a), node_name(b)] for a in adj for b in sorted(adj[a]) if a < b]


def random_edges(n, min_n, max_n, extra, rng):
    if max_n < 2 or min_n > min(max_n, n - 1):
        raise ValueError("Parâmetros impossíveis: confira --min, --max e --nodes")
    for _ in range(1000):
        edges = _try_random(n, min_n, max_n, extra, rng)
        if edges is not None:
            return edges
    raise ValueError("Não foi possível gerar a rede aleatória com esses parâmetros")


def generate(topology, n, per_node=2, min_n=2, max_n=4, extra=None, seed=42):
    rng = random.Random(seed)
    if topology == "ring":
        edges, min_n, max_n = ring_edges(n), 2, 2
    elif topology == "grid":
        edges, min_n, max_n = grid_edges(n), 2, 4
    else:
        edges = random_edges(n, min_n, max_n, n // 2 if extra is None else extra, rng)

    config = {
        "num_nodes": n,
        "min_neighbors": min_n,
        "max_neighbors": max_n,
        "resources": make_resources(n, per_node),
        "edges": edges,
    }
    validate_config(config)
    return config


def save(config, path):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print(f"Gerado: {path} ({config['num_nodes']} nós, {len(config['edges'])} arestas)")


SUITE_SIZES = [16, 36, 100]


def main():
    parser = argparse.ArgumentParser(description="Gerador de topologias P2P de teste")
    parser.add_argument("--type", choices=["ring", "grid", "random"], help="tipo de topologia")
    parser.add_argument("--nodes", type=int, help="número de nós")
    parser.add_argument("--out", help="arquivo JSON de saída")
    parser.add_argument("--resources-per-node", type=int, default=2)
    parser.add_argument("--min", type=int, default=2, help="min_neighbors (só random)")
    parser.add_argument("--max", type=int, default=4, help="max_neighbors (só random)")
    parser.add_argument("--extra", type=int, help="arestas extras (só random; padrão: nós/2)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--all", action="store_true", help="gera a suíte padrão de testes")
    parser.add_argument("--outdir", default="topologies", help="pasta de saída do --all")
    args = parser.parse_args()

    try:
        if args.all:
            for topology in ["ring", "grid", "random"]:
                for n in SUITE_SIZES:
                    config = generate(topology, n, args.resources_per_node, seed=args.seed)
                    save(config, os.path.join(args.outdir, f"{topology}_{n}.json"))
            return

        if not (args.type and args.nodes and args.out):
            parser.error("informe --type, --nodes e --out (ou use --all)")
        config = generate(
            args.type, args.nodes, args.resources_per_node,
            args.min, args.max, args.extra, args.seed,
        )
        save(config, args.out)
    except (ValueError, ConfigError) as e:
        print(f"Erro: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()