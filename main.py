import argparse
import json
import random
import sys
from pathlib import Path

from config_loader import load_config, ConfigError
from network import Network
from algorithms import flooding, informed_flooding, random_walk, informed_random_walk

ALGORITHMS = {
    "flooding": flooding,
    "informed_flooding": informed_flooding,
    "random_walk": random_walk,
    "informed_random_walk": informed_random_walk,
}


def run_search(network, algo, node_id, resource_id, ttl, rng):
    """Valida os parâmetros e executa uma operação de busca."""
    if algo not in ALGORITHMS:
        raise ValueError(f"Algoritmo desconhecido: '{algo}'. Opções: {', '.join(ALGORITHMS)}")
    if node_id not in network.nodes:
        raise ValueError(f"Nó inexistente: '{node_id}'")
    if ttl < 0:
        raise ValueError("O TTL não pode ser negativo")
    func = ALGORITHMS[algo]
    if algo.endswith("random_walk"):
        return func(network, node_id, resource_id, ttl, rng)
    return func(network, node_id, resource_id, ttl)

def show_animation(network, result, positions, show, gif_path):
    from visualize import animate_search  # importado aqui: matplotlib só é exigido se usado
    if gif_path:
        Path(gif_path).parent.mkdir(parents=True, exist_ok=True)   # cria a pasta, se não existir
    animate_search(network, result, positions=positions, save_path=gif_path, show=show)


def interactive(network, rng, positions=None, show=False, gif_path=None):
    """Modo interativo: os caches persistem entre buscas (útil p/ busca informada)."""
    print("Comandos:")
    print("  search <node_id> <resource_id> <ttl> <algo>")
    print("  clear   (esvazia os caches)")
    print("  quit")
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        if cmd in ("quit", "exit"):
            break
        elif cmd == "clear":
            network.clear_caches()
            print("Caches esvaziados.")
        elif cmd == "search" and len(parts) == 5:
            if not parts[3].lstrip("-").isdigit():
                print("Erro: o TTL deve ser um número inteiro")
                continue
            try:
                result = run_search(network, parts[4], parts[1], parts[2], int(parts[3]), rng)
                print(result)
                if show or gif_path:
                    show_animation(network, result, positions, show, gif_path)
            except ValueError as e:
                print(f"Erro: {e}")
        else:
            print("Comando inválido. Uso: search <node_id> <resource_id> <ttl> <algo>")


def main():
    parser = argparse.ArgumentParser(description="Busca de recursos em redes P2P não estruturadas")
    parser.add_argument("config", help="caminho do arquivo JSON de configuração")
    parser.add_argument("--node", help="nó que inicia a busca")
    parser.add_argument("--resource", help="recurso buscado")
    parser.add_argument("--ttl", type=int, help="TTL da busca")
    parser.add_argument("--algo", choices=ALGORITHMS, help="algoritmo de busca")
    parser.add_argument("--seed", type=int, help="seed do gerador aleatório (reprodutibilidade)")
    parser.add_argument("--draw", action="store_true", help="exibe a representação gráfica da rede")
    parser.add_argument("--animate", action="store_true", help="anima cada busca em uma janela")
    parser.add_argument("--gif", help="salva a animação de cada busca neste arquivo .gif (ex.: busca.gif)")
    args = parser.parse_args()

    if args.gif and not args.gif.lower().endswith(".gif"):
        print("O arquivo de --gif deve terminar em .gif (ex.: busca.gif)")
        sys.exit(1)

    try:
        config = load_config(args.config)
    except ConfigError as e:
        print("Configuração inválida:")
        print(e)
        sys.exit(1)
    except FileNotFoundError:
        print(f"Arquivo não encontrado: {args.config}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Arquivo JSON malformado: {e}")
        sys.exit(1)

    network = Network.from_config(config)
    rng = random.Random(args.seed)
    print(f"Rede carregada: {len(network.nodes)} nós.")

    if args.draw:
        from visualize import draw_network  # importado aqui: matplotlib só é exigido se usado
        draw_network(network, positions=config.get("positions"))

    single = [args.node, args.resource, args.ttl, args.algo]
    if all(v is not None for v in single):
        try:
            result = run_search(network, args.algo, args.node, args.resource, args.ttl, rng)
            print(result)
            if args.animate or args.gif:
                show_animation(network, result, config.get("positions"), args.animate, args.gif)
        except ValueError as e:
            print(f"Erro: {e}")
            sys.exit(1)
    elif any(v is not None for v in single):
        print("Para uma busca única, informe --node, --resource, --ttl e --algo juntos.")
        sys.exit(1)
    else:
        interactive(network, rng, config.get("positions"), args.animate, args.gif)


if __name__ == "__main__":
    main()