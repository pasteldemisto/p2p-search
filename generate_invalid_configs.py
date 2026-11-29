import copy
import json
from pathlib import Path

BASE = Path("configs/rede_pequena.json")
OUT_DIR = Path("configs/invalid")


def save(name, config):
    with open(OUT_DIR / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print(f"Gerado: configs/invalid/{name}.json")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base = json.loads(BASE.read_text(encoding="utf-8"))

    # 1. Aresta de um nó para ele mesmo (troca n6-n1 por n6-n6)
    cfg = copy.deepcopy(base)
    cfg["edges"][cfg["edges"].index(["n6", "n1"])] = ["n6", "n6"]
    save("self_loop", cfg)

    # 2. Rede particionada: dois triângulos separados (n1-n2-n3 e n4-n5-n6)
    cfg = copy.deepcopy(base)
    cfg["edges"] = [["n1", "n2"], ["n2", "n3"], ["n3", "n1"],
                    ["n4", "n5"], ["n5", "n6"], ["n6", "n4"]]
    save("partitioned", cfg)

    # 3. n1 com mais vizinhos que max_neighbors (5 > 3)
    cfg = copy.deepcopy(base)
    cfg["edges"] += [["n1", "n3"], ["n1", "n5"]]
    save("too_many_neighbors", cfg)

    # 4. Nó sem recursos (n3 com lista vazia)
    cfg = copy.deepcopy(base)
    cfg["resources"]["n3"] = []
    save("no_resources", cfg)

    # 5. num_nodes diferente da quantidade real de nós
    cfg = copy.deepcopy(base)
    cfg["num_nodes"] = 7
    save("wrong_num_nodes", cfg)

    # 6. Campo obrigatório ausente (sem "edges")
    cfg = copy.deepcopy(base)
    del cfg["edges"]
    save("missing_field", cfg)

    # 7. JSON malformado (arquivo truncado)
    text = BASE.read_text(encoding="utf-8")
    (OUT_DIR / "malformed.json").write_text(text[: len(text) // 2], encoding="utf-8")
    print("Gerado: configs/invalid/malformed.json")


if __name__ == "__main__":
    main()