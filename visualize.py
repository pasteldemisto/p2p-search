from matplotlib.animation import FuncAnimation
import matplotlib.pyplot as plt
import networkx as nx


def build_graph(net):
    graph = nx.Graph()
    for node_id, node in net.nodes.items():
        graph.add_node(node_id)
        for neighbor_id in node.neighbors:
            graph.add_edge(node_id, neighbor_id)
    return graph


def compute_layout(graph):
    return nx.spring_layout(graph, seed=42)  # semente fixa: mesma posição em toda execução


def draw_network(net, save=None):
    graph = build_graph(net)
    pos = compute_layout(graph)

    fig, ax = plt.subplots(figsize=(9, 7))
    nx.draw_networkx_edges(graph, pos, ax=ax, edge_color="#999999", width=1.5)
    nx.draw_networkx_nodes(graph, pos, ax=ax, node_color="#4c78a8", node_size=900)
    nx.draw_networkx_labels(graph, pos, ax=ax, font_color="white", font_size=10)

    for node_id, (x, y) in pos.items():
        resources = ", ".join(sorted(net.get_node(node_id).resources))
        ax.annotate(
            resources,
            (x, y),
            textcoords="offset points",
            xytext=(0, -26),
            ha="center",
            fontsize=8,
        )

    ax.set_title(f"Rede P2P: {graph.number_of_nodes()} nós, {graph.number_of_edges()} arestas")
    ax.margins(0.15)
    ax.axis("off")
    fig.tight_layout()

    if save:
        fig.savefig(save, dpi=150)
        plt.close(fig)
        print(f"Imagem salva em {save}")
    else:
        plt.show()

def animate_search(net, result, save=None, interval=1000):
    graph = build_graph(net)
    pos = compute_layout(graph)

    # Um quadro por salto: (hop, [eventos do salto]). O quadro 0 é o estado inicial.
    groups = {}
    for ev in result.events:
        groups.setdefault(ev["hop"], []).append(ev)
    frames = [(None, [])] + [(hop, groups[hop]) for hop in sorted(groups)]
    ttl_by_hop = {s["hop"]: s["ttl_after_hop"] for s in result.ttl_trace}
    total = result.total_messages

    if result.found:
        final_text = f"Encontrado em {result.found_at} (resposta de {result.answered_by})"
    else:
        final_text = "Recurso não encontrado"

    fig, ax = plt.subplots(figsize=(9, 7))

    def update(i):
        ax.clear()
        hop, events = frames[i]

        visited = {result.origin}
        sent = 0
        for _, past_events in frames[1 : i + 1]:
            sent += len(past_events)
            for ev in past_events:
                if ev["type"] == "request":
                    visited.add(ev["dst"])

        colors = []
        for node_id in graph.nodes:
            if node_id == result.origin:
                colors.append("#ff9896")
            elif result.found and node_id == result.answered_by and node_id in visited:
                colors.append("#98df8a")
            elif node_id in visited:
                colors.append("#ffd966")
            else:
                colors.append("#9ecae1")

        nx.draw_networkx_edges(graph, pos, ax=ax, edge_color="#bbbbbb", width=1.5)
        nx.draw_networkx_nodes(
            graph, pos, ax=ax, node_color=colors, node_size=900, edgecolors="#555555"
        )
        nx.draw_networkx_labels(graph, pos, ax=ax, font_color="black", font_size=10)

        for node_id, (x, y) in pos.items():
            resources = ", ".join(sorted(net.get_node(node_id).resources))
            ax.annotate(
                resources,
                (x, y),
                textcoords="offset points",
                xytext=(0, -26),
                ha="center",
                fontsize=8,
            )

        # Setas das mensagens deste salto (DiGraph só para desenhar com direção)
        for ev in events:
            arrow_graph = nx.DiGraph()
            arrow_graph.add_edge(ev["src"], ev["dst"])
            nx.draw_networkx_edges(
                arrow_graph,
                pos,
                ax=ax,
                edgelist=[(ev["src"], ev["dst"])],
                edge_color={"request": "#d62728", "backtrack": "#ff7f0e", "response": "#2ca02c"}[ev["type"]],
                width=3,
                arrows=True,
                arrowstyle="-|>",
                arrowsize=22,
                node_size=900,
                connectionstyle="arc3,rad=0.15",
            )

        line1 = (
            f"{result.algo} | {result.origin} busca {result.resource_id} "
            f"(ttl inicial {result.ttl})"
        )
        if hop is None:
            line2 = "Início da busca"
        else:
            names = {"request": "requisições", "backtrack": "retrocessos", "response": "respostas"}
            counts = {}
            for ev in events:
                counts[ev["type"]] = counts.get(ev["type"], 0) + 1
            kinds = ", ".join(f"{counts[t]} {names[t]}" for t in names if t in counts)
            line2 = f"Salto {hop}: {kinds} | mensagens enviadas: {sent}/{total}"
            if hop in ttl_by_hop:
                line2 += f" | ttl restante: {ttl_by_hop[hop]}"
        title = f"{line1}\n{line2}"
        if i == len(frames) - 1:
            title += f"\n{final_text} | total: {total} mensagens"
        ax.set_title(title, fontsize=10)
        ax.margins(0.15)
        ax.axis("off")

    anim = FuncAnimation(
        fig,
        update,
        frames=len(frames),
        interval=interval,
        repeat=True,
        repeat_delay=2000,
    )

    if save:
        anim.save(save, writer="pillow", fps=1000 / interval)
        plt.close(fig)
        print(f"Animação salva em {save}")
    else:
        plt.show()