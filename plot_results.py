import argparse
import csv
import os
import sys

import matplotlib.pyplot as plt

ALGOS = ["flooding", "informed_flooding", "random_walk", "informed_random_walk"]
TOPOS = ["ring", "grid", "random"]
SIZES = [16, 36, 100]
COLORS = {
    "flooding": "#4c78a8",
    "informed_flooding": "#9ecae1",
    "random_walk": "#f58518",
    "informed_random_walk": "#ffbf79",
}
MSGS, NOT_FOUND = 0, 1  # posições na tupla (avg_messages, not_found_pct)


def load(path):
    data = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = os.path.basename(row["topology"].replace("\\", "/")).replace(".json", "")
            topo, size = name.split("_")
            key = (topo, int(size), int(row["reset_every"]), row["algo"])
            data[key] = (float(row["avg_messages"]), float(row["not_found_pct"]))
    return data


def check(data, resets):
    missing = [
        (t, s, r, a)
        for t in TOPOS for s in SIZES for r in resets for a in ALGOS
        if (t, s, r, a) not in data
    ]
    if missing:
        print(f"Faltam {len(missing)} combinações no CSV, por exemplo: {missing[0]}")
        sys.exit(1)


def results_table(data, reset):
    lines = [
        f"### Média de mensagens por busca (% não encontrado), reset_every = {reset}",
        "",
        "| Topologia | Nós | " + " | ".join(ALGOS) + " |",
        "|---|---|" + "---|" * len(ALGOS),
    ]
    for t in TOPOS:
        for s in SIZES:
            cells = []
            for a in ALGOS:
                m, nf = data[(t, s, reset, a)]
                cells.append(f"{m:.2f} ({nf:.1f}%)")
            lines.append(f"| {t} | {s} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def reduction(data, t, s, reset, base, informed):
    return (1 - data[(t, s, reset, informed)][MSGS] / data[(t, s, reset, base)][MSGS]) * 100


def reduction_table(data, reset):
    lines = [
        f"### Redução de mensagens com cache (reset_every = {reset})",
        "",
        "| Topologia | Nós | flooding -> informed_flooding | random_walk -> informed_random_walk |",
        "|---|---|---|---|",
    ]
    for t in TOPOS:
        for s in SIZES:
            f = reduction(data, t, s, reset, "flooding", "informed_flooding")
            r = reduction(data, t, s, reset, "random_walk", "informed_random_walk")
            lines.append(f"| {t} | {s} | {f:.1f}% | {r:.1f}% |")
    return "\n".join(lines)


def grouped_bars(data, reset, metric, ylabel, title, path):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    width = 0.2
    for ax, t in zip(axes, TOPOS):
        for i, a in enumerate(ALGOS):
            values = [data[(t, s, reset, a)][metric] for s in SIZES]
            xs = [j + (i - 1.5) * width for j in range(len(SIZES))]
            ax.bar(xs, values, width, label=a, color=COLORS[a])
        ax.set_xticks(range(len(SIZES)))
        ax.set_xticklabels([f"{s} nós" for s in SIZES])
        ax.set_title(t)
        ax.set_ylabel(ylabel)
    axes[0].legend(fontsize=8)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Figura salva: {path}")


def reduction_plot(data, reset, path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    pairs = [("flooding", "informed_flooding", "Flooding"),
             ("random_walk", "informed_random_walk", "Random walk")]
    for ax, (base, informed, title) in zip(axes, pairs):
        for t in TOPOS:
            values = [reduction(data, t, s, reset, base, informed) for s in SIZES]
            ax.plot(SIZES, values, marker="o", label=t)
        ax.set_title(title)
        ax.set_xlabel("nós")
        ax.set_xticks(SIZES)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("redução de mensagens (%)")
    axes[0].legend()
    fig.suptitle(f"Ganho da busca informada (cache morno, reset_every = {reset})")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Figura salva: {path}")


def main():
    parser = argparse.ArgumentParser(description="Gera tabelas e gráficos a partir de all_results.csv")
    parser.add_argument("--input", default=os.path.join("results", "all_results.csv"))
    parser.add_argument("--outdir", default="results")
    parser.add_argument("--cold", type=int, default=1)
    parser.add_argument("--warm", type=int, default=100)
    args = parser.parse_args()

    data = load(args.input)
    check(data, [args.cold, args.warm])

    tables = "\n\n".join([
        results_table(data, args.cold),
        results_table(data, args.warm),
        reduction_table(data, args.warm),
    ])
    os.makedirs(args.outdir, exist_ok=True)
    tables_path = os.path.join(args.outdir, "tables.md")
    with open(tables_path, "w", encoding="utf-8") as f:
        f.write(tables + "\n")
    print(tables)
    print(f"\nTabelas salvas: {tables_path}\n")

    figdir = os.path.join(args.outdir, "figures")
    os.makedirs(figdir, exist_ok=True)
    grouped_bars(data, args.cold, MSGS, "mensagens por busca",
                 "Média de mensagens por busca (cache frio)",
                 os.path.join(figdir, "fig1_cache_frio_mensagens.png"))
    grouped_bars(data, args.warm, MSGS, "mensagens por busca",
                 f"Média de mensagens por busca (cache morno, reset_every = {args.warm})",
                 os.path.join(figdir, "fig2_cache_morno_mensagens.png"))
    grouped_bars(data, args.cold, NOT_FOUND, "% de buscas sem resultado",
                 "Buscas que terminaram sem encontrar o recurso (TTL 20, cache frio)",
                 os.path.join(figdir, "fig3_nao_encontrado.png"))
    reduction_plot(data, args.warm, os.path.join(figdir, "fig4_reducao_cache.png"))


if __name__ == "__main__":
    main()