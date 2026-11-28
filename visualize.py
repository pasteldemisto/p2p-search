import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.lines import Line2D

COLOR_IDLE = "#edf2f7"       # nó que ainda não recebeu a requisição
COLOR_VISITED = "#fbd38d"    # nó que já recebeu a requisição
COLOR_ORIGIN = "#63b3ed"     # nó que iniciou a busca
COLOR_FOUND = "#68d391"      # nó que respondeu
COLOR_REQUEST = "#dd6b20"    # requisição no passo atual
COLOR_REPLY = "#2f855a"      # resposta no passo atual
COLOR_TRAIL = "#f6ad55"      # arestas já usadas em passos anteriores
COLOR_EDGE = "#cbd5e0"       # arestas da rede


def build_graph(network):
    """Converte a Network para um grafo do networkx (só para desenho)."""
    graph = nx.Graph()
    for node in network.nodes.values():
        graph.add_node(node.id)
        for neighbor in node.neighbors:
            graph.add_edge(node.id, neighbor.id)
    return graph


def compute_layout(graph, seed=42):
    """Posições dos nós. A seed fixa mantém o desenho igual a cada execução."""
    return nx.spring_layout(graph, seed=seed)


def _resolve_positions(graph, positions):
    if positions:   # posições vindas do JSON (campo opcional "positions")
        return {node_id: tuple(xy) for node_id, xy in positions.items()}
    return compute_layout(graph)


def _make_labels(network, graph, small):
    labels = {}
    for node_id in graph.nodes:
        if small:   # em redes pequenas, mostra também os recursos
            resources = ", ".join(sorted(network.get(node_id).resources))
            labels[node_id] = f"{node_id}\n{resources}"
        else:
            labels[node_id] = node_id.removeprefix("n")   # "n12" -> "12"
    return labels


def draw_network(network, positions=None, title=None, save_path=None, show=True):
    graph = build_graph(network)
    pos = _resolve_positions(graph, positions)
    small = len(graph) <= 12

    fig, ax = plt.subplots(figsize=(10, 8))
    nx.draw_networkx_edges(graph, pos, ax=ax, edge_color="#999999")
    nx.draw_networkx_nodes(
        graph, pos, ax=ax,
        node_color="#cfe8ff", edgecolors="#2b6cb0",
        node_size=2200 if small else 450,
    )
    nx.draw_networkx_labels(
        graph, pos, _make_labels(network, graph, small), ax=ax, font_size=9 if small else 7
    )

    ax.set_title(title or f"Rede P2P: {graph.number_of_nodes()} nós, {graph.number_of_edges()} arestas")
    ax.axis("off")
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150)
    if show:
        plt.show()
    return fig


def animate_search(network, result, positions=None, interval=900, save_path=None, show=True):
    """Anima uma busca a partir de result.events.
    Quadro 0 = rede inicial; quadros 1..N = um passo (salto) cada; último = resultado."""
    graph = build_graph(network)
    pos = _resolve_positions(graph, positions)
    small = len(graph) <= 12
    node_size = 2200 if small else 450
    labels = _make_labels(network, graph, small)

    steps = sorted({e[0] for e in result.events})
    by_step = {s: [e for e in result.events if e[0] == s] for s in steps}
    n_frames = len(steps) + 2

    fig, ax = plt.subplots(figsize=(11, 8))
    fig.subplots_adjust(left=0.02, right=0.80, top=0.90, bottom=0.02)   # espaço p/ legenda

    def draw_frame(i):
        ax.clear()
        ax.axis("off")

        executed = steps[:min(i, len(steps))]
        current = steps[i - 1] if 1 <= i <= len(steps) else None

        visited = {result.origin}
        trail, active_req, active_rep = [], [], []
        for s in executed:
            for _, kind, src, dst in by_step[s]:
                if kind == "request":
                    visited.add(dst)
                if s == current:
                    (active_req if kind == "request" else active_rep).append((src, dst))
                else:
                    trail.append((src, dst))
        total_so_far = sum(len(by_step[s]) for s in executed)

        colors = []
        for n in graph.nodes:
            if result.found and n == result.responder and n in visited:
                colors.append(COLOR_FOUND)
            elif n == result.origin:
                colors.append(COLOR_ORIGIN)
            elif n in visited:
                colors.append(COLOR_VISITED)
            else:
                colors.append(COLOR_IDLE)

        nx.draw_networkx_edges(graph, pos, ax=ax, edge_color=COLOR_EDGE)
        if trail:
            nx.draw_networkx_edges(graph, pos, ax=ax, edgelist=trail,
                                   edge_color=COLOR_TRAIL, width=1.8, arrows=False)
        for edges, color in ((active_req, COLOR_REQUEST), (active_rep, COLOR_REPLY)):
            if edges:
                nx.draw_networkx_edges(
                    graph, pos, ax=ax, edgelist=edges, edge_color=color, width=3,
                    arrows=True, arrowstyle="-|>", arrowsize=20,
                    connectionstyle="arc3,rad=0.12", node_size=node_size,
                )
        nx.draw_networkx_nodes(graph, pos, ax=ax, node_color=colors,
                               edgecolors="#2b6cb0", node_size=node_size)
        nx.draw_networkx_labels(graph, pos, labels, ax=ax, font_size=9 if small else 7)

        if i == 0:
            title = (f"{result.algo}: {result.origin} busca {result.resource_id} "
                     f"(ttl={result.ttl})\nInício da busca")
        elif current is not None:
            kind = "Resposta voltando à origem" if active_rep else "Requisições em andamento"
            title = (f"Salto {current}: {kind}\n"
                     f"Mensagens neste passo: {len(active_req) + len(active_rep)} | "
                     f"total até agora: {total_so_far}")
        else:
            title = str(result)
            if result.found and result.responder != result.owner:
                title += f"\n(respondido pelo cache de {result.responder})"
            if not result.events:
                title += "\n(a origem já tinha a resposta: nenhuma mensagem enviada)"

        ax.set_title(title, fontsize=11)
        legend = [
            Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_ORIGIN, markersize=11, label="origem"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_VISITED, markersize=11, label="recebeu a requisição"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_FOUND, markersize=11, label="respondeu"),
            Line2D([0], [0], color=COLOR_REQUEST, lw=3, label="requisição (passo atual)"),
            Line2D([0], [0], color=COLOR_REPLY, lw=3, label="resposta (passo atual)"),
            Line2D([0], [0], color=COLOR_TRAIL, lw=2, label="passos anteriores"),
        ]
        ax.legend(handles=legend, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8)

    anim = FuncAnimation(fig, draw_frame, frames=n_frames, interval=interval, repeat=False)

    if save_path:
        anim.save(save_path, writer=PillowWriter(fps=1000 / interval))
    if show:
        plt.show()
    else:
        plt.close(fig)
    return anim