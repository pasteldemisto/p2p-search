class Node:
    def __init__(self, node_id, resources):
        self.id = node_id
        self.resources = set(resources)
        self.neighbors = set()
        self.cache = {}  # resource_id -> node_id que possui o recurso (usado na busca informada)

    def has_resource(self, resource_id):
        return resource_id in self.resources

    def __repr__(self):
        return f"Node({self.id}, vizinhos={sorted(self.neighbors)}, recursos={sorted(self.resources)})"


class Network:
    def __init__(self):
        self.nodes = {}

    @classmethod
    def from_config(cls, config):
        network = cls()
        for node_id, resources in config["resources"].items():
            network.nodes[node_id] = Node(node_id, resources)
        for a, b in config["edges"]:
            network.nodes[a].neighbors.add(b)
            network.nodes[b].neighbors.add(a)
        return network

    def get_node(self, node_id):
        return self.nodes[node_id]

    def clear_caches(self):
        for node in self.nodes.values():
            node.cache.clear()


if __name__ == "__main__":
    import sys
    from config_loader import load_config

    path = sys.argv[1] if len(sys.argv) > 1 else "examples/example.json"
    net = Network.from_config(load_config(path))
    for node in net.nodes.values():
        print(node)