from typing import Dict, Set
from config import DEBUG


class Network:
    def __init__(self):
        self.nodes_by_name: Dict[str, "Node"] = {}
        self.nodes_by_id: Dict[str, "Node"] = {}
        self.links: Dict[str, Set[str]] = {}

    def add_node(self, node: "Node"):
        if node.name in self.nodes_by_name:
            raise ValueError(f"Node name '{node.name}' already exists")
        if node.node_id in self.nodes_by_id:
            raise ValueError("Duplicate node_id detected")

        self.nodes_by_name[node.name] = node
        self.nodes_by_id[node.node_id] = node
        self.links[node.node_id] = set()
        node.network = self

        if DEBUG:
            print(f"[NETWORK] узел добавлен: {node.name}")

    def connect(self, name_a: str, name_b: str):
        node_a = self.nodes_by_name[name_a]
        node_b = self.nodes_by_name[name_b]

        self.links[node_a.node_id].add(node_b.node_id)
        self.links[node_b.node_id].add(node_a.node_id)

        if DEBUG:
            print(f"[NETWORK] {name_a} ⇄ {name_b} CONNECTED")

        self.update_topology()

    def disconnect(self, name_a: str, name_b: str):
        node_a = self.nodes_by_name[name_a]
        node_b = self.nodes_by_name[name_b]

        self.links[node_a.node_id].discard(node_b.node_id)
        self.links[node_b.node_id].discard(node_a.node_id)

        if DEBUG:
            print(f"[NETWORK] {name_a} ✖ {name_b} DISCONNECTED")

        self.update_topology()

    def update_topology(self):
        if DEBUG:
            print("[NETWORK] обновление топологии...")

        for node_id, node in self.nodes_by_id.items():
            neighbors = self.links.get(node_id, set())
            node.update_neighbors(neighbors)

        if DEBUG:
            self._print_topology()

    def _print_topology(self):
        print("[NETWORK] топология:")
        for node_id, neighbors in self.links.items():
            node_name = self.nodes_by_id[node_id].name
            neighbor_names = [self.nodes_by_id[n].name for n in neighbors]
            print(f"  {node_name} -> {neighbor_names}")
