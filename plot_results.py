import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt

RESULTS_DIR = Path("results")
ALGOS = ["flooding", "informed_flooding", "random_walk", "informed_random_walk"]
COLORS = {
    "flooding": "#2b6cb0",
    "informed_flooding": "#90cdf4",
    "random_walk": "#dd6b20",
    "informed_random_walk": "#fbd38d",
}


def load_rows():
    path = RESULTS_DIR / "resultados.csv"
    if not path.exists():
        print("results/resultados.csv não encontrado. Rode primeiro: py compare.py")
        sys.exit(1)
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["ttl"] = int(r["ttl"])
        for key in ("success_rate", "avg_messages", "avg_nodes"):
            r[key] = float(r[key])
    return rows


def grouped_bars(rows, value_fn, ylabel, title, filename, ylim=None):
    """Um subgráfico por TTL; no eixo x as topologias; uma barra por algoritmo."""
    topologies = list(dict.fromkeys(r["topology"] for r in rows))
    ttls = sorted({r["ttl"] for r in rows})
    width = 0.2

    fig, axes = plt.subplots(1, len(ttls), figsize=(18, 5.5), sharey=True)
    for ax, ttl in zip(axes, ttls):
        for k, algo in enumerate(ALGOS):
            values = []
            for topo in topologies:
                row = next(r for r in rows if r["topology"] == topo and r["ttl"] == ttl and r["algo"] == algo)
                values.append(value_fn(row))
            positions = [i + (k - 1.5) * width for i in range(len(topologies))]
            ax.bar(positions, values, width, color=COLORS[algo], edgecolor="#4a5568",
                   linewidth=0.5, label=algo)
        ax.set_xticks(range(len(topologies)))
        ax.set_xticklabels(topologies, rotation=20, ha="right")
        ax.set_title(f"TTL = {ttl}")
        ax.grid(axis="y", alpha=0.3)
        ax.set_axisbelow(True)
        if ylim:
            ax.set_ylim(*ylim)
    axes[0].set_ylabel(ylabel)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(ALGOS), frameon=False)
    fig.suptitle(title, fontsize=14)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    fig.savefig(RESULTS_DIR / filename, dpi=150)
    plt.close(fig)
    print(f"Gerado: results/{filename}")


def main():
    rows = load_rows()
    grouped_bars(rows, lambda r: r["avg_messages"],
                 "mensagens por busca (média)",
                 "Média de mensagens por busca", "grafico_mensagens.png")
    grouped_bars(rows, lambda r: r["success_rate"],
                 "buscas com sucesso (%)",
                 "Taxa de sucesso das buscas", "grafico_sucesso.png", ylim=(0, 105))
    grouped_bars(rows, lambda r: r["avg_messages"] / (r["success_rate"] / 100),
                 "mensagens por busca bem-sucedida",
                 "Custo por busca bem-sucedida (média de mensagens ÷ taxa de sucesso)",
                 "grafico_custo_por_sucesso.png")


if __name__ == "__main__":
    main()