class Node:
    def __init__(self, node_id, resources):
        self.id = node_id
        self.resources = set(resources)
        self.neighbors = []   # lista de objetos Node
        self.cache = {}       # resource_id -> id do nó que guarda o recurso

    def has_resource(self, resource_id):
        return resource_id in self.resources

    def __repr__(self):
        return f"Node({self.id})"


class Network:
    def __init__(self, nodes):
        self.nodes = nodes  # dict: node_id -> Node

    @classmethod
    def from_config(cls, config):
        """Constrói a rede a partir de um config já validado."""
        resources = config["resources"]

        node_ids = set(resources)
        for a, b in config["edges"]:
            node_ids.update((a, b))

        nodes = {nid: Node(nid, resources.get(nid, [])) for nid in node_ids}

        # Arestas não direcionadas; usa set para ignorar duplicatas
        links = set()
        for a, b in config["edges"]:
            links.add((a, b))
            links.add((b, a))
        for a, b in sorted(links):
            nodes[a].neighbors.append(nodes[b])

        return cls(nodes)

    def get(self, node_id):
        return self.nodes[node_id]

    def clear_caches(self):
        """Esvazia o cache de todos os nós (útil entre testes comparativos)."""
        for node in self.nodes.values():
            node.cache.clear()