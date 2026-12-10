import random
from dataclasses import dataclass, field


@dataclass
class SearchResult:
    algo: str
    origin: str
    resource_id: str
    ttl: int
    found: bool = False
    found_at: str | None = None
    answered_by: str | None = None
    path: list = field(default_factory=list)
    request_messages: int = 0
    response_messages: int = 0
    backtrack_messages: int = 0
    nodes_involved: set = field(default_factory=set)
    ttl_trace: list = field(default_factory=list)
    events: list = field(default_factory=list)  # uma entrada por mensagem trocada

    @property
    def total_messages(self):
        return self.request_messages + self.response_messages


def format_result(r):
    lines = [
        f"Algoritmo: {r.algo} | origem: {r.origin} | recurso: {r.resource_id} | ttl: {r.ttl}",
        f"Encontrado: {'sim' if r.found else 'não'}",
    ]
    if r.found:
        lines.append(f"Nó com o recurso: {r.found_at}")
        if r.answered_by and r.answered_by != r.found_at:
            lines.append(f"Localização informada pelo cache de: {r.answered_by}")
        lines.append(f"Caminho: {' -> '.join(r.path)}")
    lines.append(
        f"Mensagens: {r.total_messages} "
        f"(requisições: {r.request_messages}, respostas: {r.response_messages})"
    )

    if r.backtrack_messages:
        lines.append(f"Retrocessos (já incluídos nas requisições): {r.backtrack_messages}")

    lines.append(f"Nós envolvidos: {len(r.nodes_involved)} ({', '.join(sorted(r.nodes_involved))})")
    for step in r.ttl_trace:
        lines.append(
            f"  salto {step['hop']}: ttl restante = {step['ttl_after_hop']}, "
            f"mensagens = {step['messages']}"
        )
    return "\n".join(lines)


def _build_path(parent, node_id):
    """Reconstrói o caminho origem -> node_id a partir do mapa de pais."""
    path = []
    while node_id is not None:
        path.append(node_id)
        node_id = parent[node_id]
    return list(reversed(path))

def _lookup(network, node_id, resource_id, informed):
    """Devolve o nó que possui o recurso, se node_id souber onde ele está
    (porque o tem ou, na busca informada, porque está no seu cache). Senão, None."""
    node = network.get_node(node_id)
    if node.has_resource(resource_id):
        return node_id
    if informed:
        return node.cache.get(resource_id)
    return None


def _respond(network, result, path, holder, hop, informed):
    """Registra a resposta voltando pelo caminho e, na busca informada, atualiza os caches."""
    result.found = True
    result.found_at = holder
    result.answered_by = path[-1]
    result.path = path
    result.response_messages = len(path) - 1
    for i in range(len(path) - 1, 0, -1):
        result.events.append(
            {
                "hop": hop + (len(path) - i),
                "src": path[i],
                "dst": path[i - 1],
                "type": "response",
            }
        )
    if informed:
        for node_id in path:
            if node_id != holder:
                network.get_node(node_id).cache[result.resource_id] = holder


def _respond_all(network, result, parent, hits, informed):
    """Cada nó em `hits` responde pelo seu próprio caminho de volta à origem.
    hits: lista de (salto do acerto, nó que responde, nó que possui o recurso)."""
    best = None
    for hit_hop, responder, holder in hits:
        path = _build_path(parent, responder)
        result.response_messages += len(path) - 1
        for i in range(len(path) - 1, 0, -1):
            result.events.append(
                {"hop": hit_hop + (len(path) - i), "src": path[i], "dst": path[i - 1], "type": "response"}
            )
        arrival = hit_hop + len(path) - 1  # salto em que a resposta chega à origem
        if best is None or (arrival, responder) < best[0]:
            best = ((arrival, responder), path, holder)
        if informed:
            for node_id in path:
                if node_id != holder:
                    network.get_node(node_id).cache[result.resource_id] = holder
    _, path, holder = best  # a origem considera achado o recurso na primeira resposta que chega
    result.found = True
    result.found_at = holder
    result.answered_by = path[-1]
    result.path = path


def flooding(network, origin_id, resource_id, ttl, informed=False, flood_continue=False):
    algo = "informed_flooding" if informed else "flooding"
    result = SearchResult(algo, origin_id, resource_id, ttl)
    result.nodes_involved.add(origin_id)

    known = _lookup(network, origin_id, resource_id, informed)
    if known:
        result.found = True
        result.found_at = known
        result.answered_by = origin_id
        result.path = [origin_id]
        return result

    parent = {origin_id: None}
    frontier = [(origin_id, None)]  # (nó, quem enviou a requisição a ele)
    current_ttl = ttl
    hop = 0
    all_hits = []  # (salto do acerto, nó que responde, nó que possui o recurso)

    while frontier and current_ttl > 0:
        hop += 1
        current_ttl -= 1
        next_frontier = []
        hits = {}
        messages_in_hop = 0

        for node_id, sender in sorted(frontier):
            for neighbor_id in sorted(network.get_node(node_id).neighbors):
                if neighbor_id == sender:
                    continue
                messages_in_hop += 1
                result.events.append(
                    {"hop": hop, "src": node_id, "dst": neighbor_id, "type": "request"}
                )
                if neighbor_id in parent:
                    continue
                parent[neighbor_id] = node_id
                result.nodes_involved.add(neighbor_id)
                known = _lookup(network, neighbor_id, resource_id, informed)
                if known:
                    hits[neighbor_id] = known
                else:
                    next_frontier.append((neighbor_id, node_id))

        result.request_messages += messages_in_hop
        result.ttl_trace.append(
            {"hop": hop, "ttl_after_hop": current_ttl, "messages": messages_in_hop}
        )

        if hits:
            if not flood_continue:
                responder = sorted(hits)[0]
                _respond(
                    network, result, _build_path(parent, responder), hits[responder], hop, informed
                )
                return result
            for responder in sorted(hits):
                all_hits.append((hop, responder, hits[responder]))

        frontier = next_frontier

    if all_hits:
        _respond_all(network, result, parent, all_hits, informed)
    return result


def random_walk(network, origin_id, resource_id, ttl, rng=None, informed=False, backtracking=False):
    rng = rng or random.Random()
    algo = "informed_random_walk" if informed else "random_walk"
    result = SearchResult(algo, origin_id, resource_id, ttl)
    result.nodes_involved.add(origin_id)

    known = _lookup(network, origin_id, resource_id, informed)
    if known:
        result.found = True
        result.found_at = known
        result.answered_by = origin_id
        result.path = [origin_id]
        return result

    path = [origin_id]  # caminho atual: da origem até o nó onde a busca está
    walk = [origin_id]  # todos os nós por onde a busca passou, em ordem (inclui retrocessos)
    visited = {origin_id}
    previous = None

    for hop in range(1, ttl + 1):
        current = path[-1]
        neighbors = network.get_node(current).neighbors
        is_backtrack = False

        if backtracking:
            options = sorted(neighbors - visited)
            if options:
                chosen = rng.choice(options)
            elif len(path) > 1:
                chosen = path[-2]  # sem vizinhos novos: retrocede ao nó anterior
                is_backtrack = True
            else:
                break  # a origem não tem mais caminhos a tentar
        else:
            candidates = sorted(neighbors - {previous}) or sorted(neighbors)
            chosen = rng.choice(candidates)

        result.request_messages += 1
        if is_backtrack:
            result.backtrack_messages += 1
        result.events.append(
            {"hop": hop, "src": current, "dst": chosen, "type": "backtrack" if is_backtrack else "request"}
        )
        result.ttl_trace.append({"hop": hop, "ttl_after_hop": ttl - hop, "messages": 1})
        result.nodes_involved.add(chosen)
        walk.append(chosen)

        if is_backtrack:
            path.pop()
        else:
            path.append(chosen)
            visited.add(chosen)
            known = _lookup(network, chosen, resource_id, informed)
            if known:
                _respond(network, result, path, known, hop, informed)
                return result
        previous = current

    result.path = walk
    return result


if __name__ == "__main__":
    import sys
    from config_loader import load_config
    from network import Network

    if len(sys.argv) < 5:
        print(
            "Uso: python algorithms.py <config.json> <node_id> <resource_id> <ttl> "
            "[algo] [seed] [repeat]"
        )
        sys.exit(1)

    net = Network.from_config(load_config(sys.argv[1]))
    origin, resource, ttl = sys.argv[2], sys.argv[3], int(sys.argv[4])
    algo = sys.argv[5] if len(sys.argv) > 5 else "flooding"
    seed = int(sys.argv[6]) if len(sys.argv) > 6 else None
    repeat = int(sys.argv[7]) if len(sys.argv) > 7 else 1
    rng = random.Random(seed)

    runners = {
        "flooding": lambda: flooding(net, origin, resource, ttl),
        "informed_flooding": lambda: flooding(net, origin, resource, ttl, informed=True),
        "random_walk": lambda: random_walk(net, origin, resource, ttl, rng),
        "informed_random_walk": lambda: random_walk(
            net, origin, resource, ttl, rng, informed=True
        ),
    }
    if algo not in runners:
        print(f"Algoritmo desconhecido: {algo}. Opções: {', '.join(runners)}")
        sys.exit(1)

    for i in range(1, repeat + 1):
        print(f"--- execução {i} ---")
        print(format_result(runners[algo]()))