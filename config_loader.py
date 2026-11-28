import json
from collections import deque


class ConfigError(Exception):
    """Erro de validação do arquivo de configuração."""


def load_config(path):
    """Lê o JSON, valida e retorna o dicionário de configuração."""
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    validate_config(config)
    return config


def is_connected(adjacency):
    """BFS a partir de um nó qualquer: a rede é conexa se alcança todos."""
    if not adjacency:
        return True
    start = next(iter(adjacency))
    visited = {start}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for neighbor in adjacency[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return len(visited) == len(adjacency)


def validate_config(config):
    for key in ("num_nodes", "min_neighbors", "max_neighbors", "resources", "edges"):
        if key not in config:
            raise ConfigError(f"Campo obrigatório ausente: '{key}'")

    resources = config["resources"]
    edges = config["edges"]

    # Conjunto de nós = quem tem recursos listados + quem aparece em arestas
    nodes = set(resources)
    for edge in edges:
        if len(edge) != 2:
            raise ConfigError(f"Aresta inválida (deve ter 2 nós): {edge}")
        nodes.update(edge)

    errors = []

    if len(nodes) != config["num_nodes"]:
        errors.append(
            f"num_nodes é {config['num_nodes']}, mas foram encontrados {len(nodes)} nós"
        )

    # Monta a lista de adjacência (arestas não direcionadas; duplicadas colapsam)
    adjacency = {node: set() for node in nodes}
    for a, b in edges:
        if a == b:  # regra 4
            errors.append(f"Aresta de {a} para ele mesmo")
            continue
        adjacency[a].add(b)
        adjacency[b].add(a)

    for node in sorted(nodes):
        degree = len(adjacency[node])
        if degree < config["min_neighbors"] or degree > config["max_neighbors"]:  # regra 2
            errors.append(
                f"{node} tem {degree} vizinhos (permitido: "
                f"{config['min_neighbors']} a {config['max_neighbors']})"
            )
        if not resources.get(node):  # regra 3
            errors.append(f"{node} não tem recursos")

    if not is_connected(adjacency):  # regra 1
        errors.append("A rede está particionada")

    if errors:
        raise ConfigError("\n".join(errors))