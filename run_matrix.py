import argparse
import csv
import os
import subprocess
import sys

SUITE = [f"{t}_{n}" for t in ("ring", "grid", "random") for n in (16, 36, 100)]
OUT_DIR = os.path.join("results", "matrix")


def main():
    parser = argparse.ArgumentParser(description="Roda a matriz de testes (Locust) e consolida os CSVs")
    parser.add_argument("--duration", type=int, default=10, help="segundos por execução")
    parser.add_argument("--ttl", type=int, default=20)
    parser.add_argument("--reset-every", type=int, nargs="+", default=[1, 100])
    parser.add_argument("--only", help="só topologias cujo nome contém este texto (ex.: ring_16)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=os.path.join("results", "all_results.csv"))
    args = parser.parse_args()

    names = [n for n in SUITE if not args.only or args.only in n]
    if not names:
        print("Nenhuma topologia corresponde ao filtro.")
        sys.exit(1)
    os.makedirs(OUT_DIR, exist_ok=True)

    total = len(names) * len(args.reset_every)
    done = 0
    produced = []
    for name in names:
        topology = os.path.join("topologies", f"{name}.json")
        if not os.path.exists(topology):
            print(f"Topologia não encontrada: {topology} (rode generate_topologies.py --all)")
            sys.exit(1)
        for reset in args.reset_every:
            done += 1
            out = os.path.join(OUT_DIR, f"{name}_ttl{args.ttl}_reset{reset}.csv")
            print(f"[{done}/{total}] {name} ttl={args.ttl} reset-every={reset} ...", flush=True)
            cmd = [
                sys.executable, "-m", "locust", "-f", "locustfile.py",
                "--headless", "-u", "1", "-r", "1", "-t", f"{args.duration}s",
                "--topology", topology, "--ttl", str(args.ttl),
                "--reset-every", str(reset), "--p2p-seed", str(args.seed),
                "--p2p-out", out,
            ]

            if os.path.exists(out):
                os.remove(out)

            proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            # O Locust sai com código 1 quando há "falhas" (aqui, buscas sem resultado): é esperado.
            # O que decide se a execução deu certo é o CSV ter sido gravado.
            if not os.path.exists(out):
                print(f"  AVISO: sem resultado para {out} (código de saída {proc.returncode})")
                continue
            produced.append(out)

    header = None
    rows = []
    for path in produced:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            h = next(reader)
            header = header or h
            rows.extend(reader)

    if not rows:
        print("Nenhum resultado produzido.")
        sys.exit(1)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"\nConsolidado: {args.out} ({len(rows)} linhas, {len(produced)} execuções)")


if __name__ == "__main__":
    main()