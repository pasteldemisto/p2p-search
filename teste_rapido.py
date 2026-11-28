import random
from config_loader import load_config
from network import Network
from main import run_search

net = Network.from_config(load_config("configs/rede_pequena.json"))

r = run_search(net, "flooding", "n1", "r4", 3, random.Random(42))
print(r)
print("responder:", r.responder)
for e in r.events:
    print(e)

print("--- random_walk")
r = run_search(net, "random_walk", "n1", "r4", 10, random.Random(42))
print(r)
print("responder:", r.responder)
print(r.events)