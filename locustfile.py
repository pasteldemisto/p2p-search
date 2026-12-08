import csv
import os
import random
import time

from locust import User, constant, events, task

from config_loader import load_config
from main import ALGOS, run_search
from network import Network

STATE = {}


class ResourceNotFound(Exception):
    """Busca terminou sem encontrar o recurso (conta como 'falha' só para estatística)."""


@events.init_command_line_parser.add_listener
def add_arguments(parser):
    parser.add_argument("--topology", type=str, default="examples/example.json",
                        help="arquivo JSON da topologia")
    parser.add_argument("--ttl", type=int, default=10, help="TTL das buscas")
    parser.add_argument("--p2p-seed", type=int, default=42, help="semente do sorteio das buscas")
    parser.add_argument("--p2p-out", type=str, default="",
                        help="arquivo CSV onde gravar o resumo por algoritmo")
    parser.add_argument("--reset-every", type=int, default=1,
                        help="limpa os caches a cada N iterações (1 = cache frio, 0 = nunca)")


@events.init.add_listener
def on_init(environment, **kwargs):
    opts = environment.parsed_options
    config = load_config(opts.topology)
    # uma rede por algoritmo: o cache de um não contamina os outros
    STATE["nets"] = {algo: Network.from_config(config) for algo in ALGOS}
    STATE["ttl"] = opts.ttl
    STATE["rng"] = random.Random(opts.p2p_seed)
    STATE["nodes"] = sorted(config["resources"])
    STATE["resources"] = sorted({r for rs in config["resources"].values() for r in rs})
    STATE["reset_every"] = opts.reset_every
    STATE["iter"] = 0
    STATE["acc"] = {algo: {"n": 0, "msgs": 0, "nf": 0} for algo in ALGOS}
    STATE["topology"] = opts.topology
    STATE["out"] = opts.p2p_out
    print(
        f"[p2p] topologia={opts.topology} nós={config['num_nodes']} ttl={opts.ttl} "
        f"seed={opts.p2p_seed} reset-every={opts.reset_every}"
    )


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    print("\n=== Resumo: mensagens por busca ===")
    print(f"{'algoritmo':<24}{'buscas':>8}{'média msgs':>12}{'não achou %':>13}")
    rows = []
    for algo in ALGOS:
        a = STATE["acc"][algo]
        if a["n"] == 0:
            continue
        avg = a["msgs"] / a["n"]
        not_found = a["nf"] / a["n"] * 100
        print(f"{algo:<24}{a['n']:>8}{avg:>12.2f}{not_found:>13.1f}")
        rows.append([STATE["topology"], STATE["ttl"], STATE["reset_every"], algo, a["n"], round(avg, 2), round(not_found, 1)])

    out = STATE.get("out")
    if out:
        folder = os.path.dirname(out)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["topology", "ttl", "reset_every", "algo", "searches", "avg_messages", "not_found_pct"])
            writer.writerows(rows)
        print(f"[p2p] resultados salvos em {out}")


class P2PUser(User):
    wait_time = constant(0)

    @task
    def compare_algorithms(self):
        every = STATE["reset_every"]
        if every > 0 and STATE["iter"] % every == 0:
            for net in STATE["nets"].values():
                net.clear_caches()
        STATE["iter"] += 1

        rng = STATE["rng"]
        origin = rng.choice(STATE["nodes"])
        resource = rng.choice(STATE["resources"])
        for algo in ALGOS:
            self.run_one(algo, origin, resource)

    def run_one(self, algo, origin, resource):
        net = STATE["nets"][algo]

        start = time.perf_counter()
        result = run_search(net, algo, origin, resource, STATE["ttl"], STATE["rng"])
        elapsed_ms = (time.perf_counter() - start) * 1000

        acc = STATE["acc"][algo]
        acc["n"] += 1
        acc["msgs"] += result.total_messages
        if not result.found:
            acc["nf"] += 1

        exception = None
        if not result.found:
            exception = ResourceNotFound(f"{resource} não encontrado a partir de {origin}")

        self.environment.events.request.fire(
            request_type="P2P",
            name=algo,
            response_time=elapsed_ms,
            response_length=result.total_messages,
            exception=exception,
            context={},
        )