import random

class SearchResult:
    def __init__(self, algo, origin, resource_id, ttl):
        self.algo = algo
        self.origin = origin
        self.resource_id = resource_id
        self.ttl = ttl
        self.found = False
        self.owner = None              # nó que guarda o recurso
        self.messages = 0
        self.nodes_involved = {origin}
        self.events = []               # (salto, tipo, remetente, destinatário)
        self.responder = None          # nó que respondeu (dono ou nó com cache)

    def __str__(self):
        status = f"encontrado em {self.owner}" if self.found else "NÃO encontrado"
        return (
            f"{self.algo} | {self.origin} busca {self.resource_id} (ttl={self.ttl}): "
            f"{status} | mensagens={self.messages} | nós envolvidos={len(self.nodes_involved)}"
        )


def _lookup(node, resource_id, informed):
    """Retorna o id do dono do recurso se este nó o conhece, senão None."""
    if node.has_resource(resource_id):
        return node.id
    if informed:
        return node.cache.get(resource_id)
    return None


def _update_caches(network, path_end, parent, resource_id, owner):
    """Percorre o caminho de volta (path_end -> origem) gravando o recurso no cache."""
    current = path_end
    while current is not None:
        network.get(current).cache[resource_id] = owner
        current = parent[current]

def _add_reply_events(result, route, first_step):
    """Registra a resposta voltando por `route` (nós do respondente até a origem)."""
    for i in range(len(route) - 1):
        result.events.append((first_step + i, "reply", route[i], route[i + 1]))

def _flooding(network, origin_id, resource_id, ttl, informed):
    algo = "informed_flooding" if informed else "flooding"
    result = SearchResult(algo, origin_id, resource_id, ttl)
    origin = network.get(origin_id)

    # A origem já sabe onde está o recurso: 0 mensagens

    owner = _lookup(origin, resource_id, informed)
    if owner is not None:
        result.found = True
        result.owner = owner
        result.responder = origin_id
        return result

    parent = {origin_id: None}   # quem enviou a requisição pela 1ª vez
    depth = {origin_id: 0}       # saltos desde a origem
    frontier = [origin]
    hits = []

    for hop in range(1, ttl + 1):   # cada iteração = 1 salto
        next_frontier = []
        for node in frontier:
            for neighbor in node.neighbors:
                if neighbor.id == parent[node.id]:
                    continue                       # não devolve ao remetente
                result.messages += 1               # requisição enviada
                result.events.append((hop, "request", node.id, neighbor.id))
                if neighbor.id in parent:
                    continue                       # duplicata: descartada
                parent[neighbor.id] = node.id
                depth[neighbor.id] = depth[node.id] + 1
                result.nodes_involved.add(neighbor.id)

                owner = _lookup(neighbor, resource_id, informed)
                if owner is not None:
                    hits.append((neighbor.id, owner))   # responde, não repassa
                else:
                    next_frontier.append(neighbor)
        if hits or not next_frontier:
            break
        frontier = next_frontier

    if hits:
        hit_id, owner = hits[0]
        result.messages += depth[hit_id]           # resposta volta pelo caminho inverso
        result.found = True
        result.owner = owner
        result.responder = hit_id
        route = [hit_id]                           # do respondente de volta à origem
        while parent[route[-1]] is not None:
            route.append(parent[route[-1]])
        _add_reply_events(result, route, hop + 1)
        if informed:
            _update_caches(network, hit_id, parent, resource_id, owner)
    return result


def flooding(network, origin_id, resource_id, ttl):
    return _flooding(network, origin_id, resource_id, ttl, informed=False)


def informed_flooding(network, origin_id, resource_id, ttl):
    return _flooding(network, origin_id, resource_id, ttl, informed=True)

def _random_walk(network, origin_id, resource_id, ttl, informed, rng):
    algo = "informed_random_walk" if informed else "random_walk"
    result = SearchResult(algo, origin_id, resource_id, ttl)
    rng = rng or random

    current = network.get(origin_id)
    owner = _lookup(current, resource_id, informed)
    if owner is not None:
        result.found = True
        result.owner = owner
        result.responder = current.id
        return result

    path = [origin_id]   # nós visitados, na ordem (pode repetir nós)
    previous = None

    for hop in range(1, ttl + 1):              # cada iteração = 1 salto
        candidates = [n for n in current.neighbors if n.id != previous]
        if not candidates:                     # só há o nó anterior: volta
            candidates = current.neighbors
        nxt = rng.choice(candidates)

        result.messages += 1                   # requisição enviada
        result.events.append((hop, "request", current.id, nxt.id))
        result.nodes_involved.add(nxt.id)
        path.append(nxt.id)
        previous = current.id
        current = nxt

        owner = _lookup(current, resource_id, informed)
        if owner is not None:
            result.messages += len(path) - 1   # resposta volta pelo caminho inverso
            result.found = True
            result.owner = owner
            result.responder = current.id
            _add_reply_events(result, path[::-1], hop + 1)
            if informed:
                for node_id in path:
                    network.get(node_id).cache[resource_id] = owner
            break
    return result


def random_walk(network, origin_id, resource_id, ttl, rng=None):
    return _random_walk(network, origin_id, resource_id, ttl, informed=False, rng=rng)


def informed_random_walk(network, origin_id, resource_id, ttl, rng=None):
    return _random_walk(network, origin_id, resource_id, ttl, informed=True, rng=rng)