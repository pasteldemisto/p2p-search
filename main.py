import argparse
import os
import random
import sys

from algorithms import flooding, random_walk, format_result
from config_loader import load_config, ConfigError
from network import Network

ALGOS = ["flooding", "informed_flooding", "random_walk", "informed_random_walk"]


def run_search(net, algo, origin, resource, ttl, rng, backtracking=False, flood_continue=False):
    informed = algo.startswith("informed_")
    if algo.endswith("flooding"):
        return flooding(
            net, origin, resource, ttl, informed=informed, flood_continue=flood_continue
        )
    return random_walk(
        net, origin, resource, ttl, rng, informed=informed, backtracking=backtracking
    )


def check_search_args(net, origin, resource, ttl, algo):
    """Devolve uma mensagem de erro, ou None se os parâmetros forem válidos."""
    if origin not in net.nodes:
        return f"Nó de origem inexistente: {origin}"
    if ttl < 0:
        return "O ttl deve ser >= 0"
    if algo not in ALGOS:
        return f"Algoritmo desconhecido: {algo}. Opções: {', '.join(ALGOS)}"
    if not any(node.has_resource(resource) for node in net.nodes.values()):
        print(f"Aviso: nenhum nó possui o recurso {resource} (a busca não deve encontrá-lo).")
    return None


def interactive_loop(net, rng, animate=False, gif_dir=None, backtracking=False, flood_continue=False):
    print("Modo interativo. Comandos:")
    print("  <node_id> <resource_id> <ttl> <algo>   executa uma busca")
    print("  clear                                  limpa os caches de todos os nós")
    print("  quit                                   sai")
    print(f"Algoritmos: {', '.join(ALGOS)}")
    count = 0
    if gif_dir:
        os.makedirs(gif_dir, exist_ok=True)
        print(f"Cada busca será salva como GIF em: {gif_dir}")
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        if not line:
            continue
        if line in ("quit", "exit"):
            break
        if line == "clear":
            net.clear_caches()
            print("Caches limpos.")
            continue
        parts = line.split()
        if len(parts) != 4 or not parts[2].lstrip("-").isdigit():
            print("Formato inválido. Use: <node_id> <resource_id> <ttl> <algo>")
            continue
        origin, resource, ttl, algo = parts[0], parts[1], int(parts[2]), parts[3]
        error = check_search_args(net, origin, resource, ttl, algo)
        if error:
            print(error)
            continue
        result = run_search(net, algo, origin, resource, ttl, rng, backtracking, flood_continue)
        print(format_result(result))
        if gif_dir:
            from visualize import animate_search

            count += 1
            safe_resource = "".join(c for c in resource if c.isalnum() or c in "-_")
            filename = f"{count:03d}_{algo}_{origin}_{safe_resource}_ttl{ttl}.gif"
            animate_search(net, result, save=os.path.join(gif_dir, filename))
        if animate:
            from visualize import animate_search

            animate_search(net, result)


def main():
    parser = argparse.ArgumentParser(description="Simulador de busca em redes P2P não estruturadas")
    parser.add_argument("config", help="caminho do arquivo JSON de configuração")
    parser.add_argument("--node", help="node_id: nó que inicia a busca")
    parser.add_argument("--resource", help="resource_id: recurso buscado")
    parser.add_argument("--ttl", type=int, help="ttl: limite de saltos da busca")
    parser.add_argument("--algo", choices=ALGOS, help="algo: algoritmo de busca")
    parser.add_argument("--seed", type=int, help="semente do random walk (reprodutibilidade)")
    parser.add_argument("--repeat", type=int, default=1, help="repete a busca N vezes (caches persistem)")
    parser.add_argument("--interactive", action="store_true", help="modo interativo")
    parser.add_argument("--draw", action="store_true", help="desenha a rede")
    parser.add_argument("--save", help="com --draw: salva a imagem neste arquivo em vez de abrir a janela")
    parser.add_argument("--animate", action="store_true", help="anima a busca (usa os eventos registrados)")
    parser.add_argument("--save-anim", help="com --animate: salva a animação neste arquivo .gif em vez de abrir a janela")
    parser.add_argument("--gif-dir", help="no modo interativo: salva o GIF de cada busca nesta pasta")
    parser.add_argument("--backtracking", action="store_true",
                        help="random walk com backtracking: não revisita nós e retrocede ao chegar a um beco sem saída")
    parser.add_argument("--flood-continue", action="store_true",
                        help="flooding sem parada antecipada: os nós continuam repassando a busca mesmo depois de um acerto")
    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except ConfigError as e:
        print("Configuração inválida:")
        print(e)
        sys.exit(1)
    except FileNotFoundError:
        print(f"Arquivo não encontrado: {args.config}")
        sys.exit(1)

    net = Network.from_config(config)
    rng = random.Random(args.seed)
    print(f"Configuração válida: {config['num_nodes']} nós, {len(config['edges'])} arestas.")

    if args.draw:
        from visualize import draw_network

        draw_network(net, save=args.save)
        if not args.interactive and args.node is None:
            return  # só desenhar, sem busca

    if args.interactive:
        interactive_loop(net, rng, args.animate, args.gif_dir, args.backtracking, args.flood_continue)
        return

    missing = [n for n, v in (("--node", args.node), ("--resource", args.resource),
                              ("--ttl", args.ttl), ("--algo", args.algo)) if v is None]
    if missing:
        parser.error(f"faltam argumentos: {', '.join(missing)} (ou use --interactive)")

    error = check_search_args(net, args.node, args.resource, args.ttl, args.algo)
    if error:
        print(error)
        sys.exit(1)

    result = None
    for i in range(1, args.repeat + 1):
        if args.repeat > 1:
            print(f"--- execução {i} ---")
        result = run_search(net, args.algo, args.node, args.resource, args.ttl, rng, args.backtracking, args.flood_continue)
        print(format_result(result))

    if args.animate:
        from visualize import animate_search

        animate_search(net, result, save=args.save_anim)


if __name__ == "__main__":
    main()