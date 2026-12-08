import json
from collections import deque


class ConfigError(Exception):
    """Erro de validação do arquivo de configuração (guarda todos os problemas)."""

    def __init__(self, errors):
        self.errors = errors
        super().__init__("\n".join(f"- {e}" for e in errors))


REQUIRED_FIELDS = ["num_nodes", "min_neighbors", "max_neighbors", "resources", "edges"]


def load_config(path):
    """Lê o JSON, valida e devolve o dicionário de configuração."""
    with open(path, encoding="utf-8") as f:
        try:
            config = json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigError([f"JSON inválido: {e}"])
    validate_config(config)
    return config


def validate_config(config):
    errors = []

    # 0) Campos obrigatórios
    missing = [k for k in REQUIRED_FIELDS if k not in config]
    if missing:
        raise ConfigError([f"Campos obrigatórios ausentes: {', '.join(missing)}"])

    num_nodes = config["num_nodes"]
    min_n = config["min_neighbors"]
    max_n = config["max_neighbors"]

    if not isinstance(num_nodes, int) or num_nodes < 2:
        raise ConfigError(["num_nodes deve ser um inteiro >= 2"])
    if not isinstance(min_n, int) or not isinstance(max_n, int) or min_n < 1 or min_n > max_n:
        raise ConfigError(["min_neighbors e max_neighbors devem ser inteiros com 1 <= min <= max"])

    nodes = {f"n{i}" for i in range(1, num_nodes + 1)}

    # 1) Recursos: nós válidos e nenhum nó sem recursos
    resources = config["resources"]
    for node in resources:
        if node not in nodes:
            errors.append(f"Recursos definidos para nó inexistente: {node}")
    for node in sorted(nodes):
        if not resources.get(node):
            errors.append(f"Nó sem recursos: {node}")

    # 2) Arestas: formato, nós válidos, auto-aresta, duplicadas
    adjacency = {node: set() for node in nodes}
    seen = set()
    for edge in config["edges"]:
        if not isinstance(edge, list) or len(edge) != 2:
            errors.append(f"Aresta mal formada: {edge}")
            continue
        a, b = edge
        if a not in nodes or b not in nodes:
            errors.append(f"Aresta com nó inexistente: {edge}")
            continue
        if a == b:
            errors.append(f"Aresta de um nó para ele mesmo: {edge}")
            continue
        key = frozenset((a, b))
        if key in seen:
            errors.append(f"Aresta duplicada: {edge}")
            continue
        seen.add(key)
        adjacency[a].add(b)
        adjacency[b].add(a)

    # 3) Limites de vizinhos
    for node in sorted(nodes):
        degree = len(adjacency[node])
        if degree < min_n or degree > max_n:
            errors.append(
                f"Nó {node} tem {degree} vizinhos (permitido: {min_n} a {max_n})"
            )

    # 4) Rede não particionada (BFS a partir de n1)
    visited = {"n1"}
    queue = deque(["n1"])
    while queue:
        current = queue.popleft()
        for neighbor in adjacency[current]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    if visited != nodes:
        unreachable = ", ".join(sorted(nodes - visited))
        errors.append(f"Rede particionada. Nós inalcançáveis a partir de n1: {unreachable}")

    if errors:
        raise ConfigError(errors)


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "examples/example.json"
    try:
        cfg = load_config(path)
        print(f"OK: configuração válida ({cfg['num_nodes']} nós, {len(cfg['edges'])} arestas)")
    except ConfigError as e:
        print("Configuração inválida:")
        print(e)
        sys.exit(1)