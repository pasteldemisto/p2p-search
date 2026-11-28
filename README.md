# Busca de recursos em redes P2P não estruturadas

Trabalho 7 — Computação Distribuída (Prof. Nabor C. Mendonça)

Programa em Python que carrega uma rede P2P não estruturada a partir de um arquivo JSON, valida a configuração e permite buscar recursos usando quatro algoritmos: `flooding`, `informed_flooding`, `random_walk` e `informed_random_walk`. Para cada busca, o programa informa o **número total de mensagens trocadas** e o **número total de nós envolvidos**. O repositório inclui também um gerador de topologias e um script de testes comparativos.

## Integrantes

- Jean de Souza Morais, 2323225
- Thiago Cavalcante da Silva, 2320488

## Funcionalidades

- Leitura de uma rede P2P a partir de um arquivo de configuração em **JSON**.
- **Validação** da configuração (rede conexa, limites de vizinhos, nós sem recursos e arestas para o próprio nó), com relatório de **todos** os erros encontrados de uma só vez.
- Quatro algoritmos de busca com **TTL**: inundação, inundação informada, passeio aleatório e passeio aleatório informado.
- **Cache local por nó** nas buscas informadas, que persiste entre buscas durante a execução.
- Relatório por busca: resultado (encontrado ou não, e em qual nó), **total de mensagens** e **total de nós envolvidos**.
- Dois modos de uso: **busca única** (por argumentos de linha de comando) e **modo interativo** (várias buscas na mesma sessão, preservando os caches).
- **Gerador de topologias** (anel, grade e aleatória) e **script de testes comparativos** que produz tabelas em CSV e Markdown.

## Requisitos

- Python 3.8 ou superior (desenvolvido e testado com Python 3.13).
- Nenhuma dependência externa: só a biblioteca padrão.

No Windows, use `py` no lugar de `python`. Nos exemplos abaixo usamos `py`.

## Estrutura do projeto

```
p2p-search/
├── configs/                 arquivos JSON de redes (exemplos e topologias geradas)
├── results/                 saída dos testes comparativos (resultados.csv e resultados.md)
├── main.py                  interface de linha de comando (busca única e modo interativo)
├── config_loader.py         leitura e validação do arquivo JSON
├── network.py               classes Node e Network
├── algorithms.py            os quatro algoritmos de busca
├── generate_topologies.py   gerador de topologias de teste
├── compare.py               testes comparativos entre algoritmos e topologias
└── README.md
```

## Formato do arquivo de configuração (JSON)

```json
{
  "num_nodes": 6,
  "min_neighbors": 2,
  "max_neighbors": 3,
  "resources": {
    "n1": ["r1", "r2"],
    "n2": ["r3"],
    "n3": ["r4", "r5"],
    "n4": ["r6"],
    "n5": ["r7", "r8"],
    "n6": ["r9"]
  },
  "edges": [
    ["n1", "n2"],
    ["n2", "n3"],
    ["n3", "n4"],
    ["n4", "n5"],
    ["n5", "n6"],
    ["n6", "n1"],
    ["n1", "n4"]
  ]
}
```

| Campo | Descrição |
|---|---|
| `num_nodes` | Número total de nós da rede |
| `min_neighbors` / `max_neighbors` | Limites de vizinhos de cada nó |
| `resources` | Para cada nó, a lista de recursos que ele mantém |
| `edges` | Lista de pares de nós. As arestas são **não direcionadas**: `["n1", "n2"]` vale nos dois sentidos, e arestas duplicadas são tratadas como uma só |

O conjunto de nós é formado pelos nós que aparecem em `resources` e em `edges`. Esse conjunto deve ter exatamente `num_nodes` elementos.

## Validações

Após ler o arquivo, o programa verifica:

1. A rede **não está particionada** (existe caminho entre quaisquer dois nós, verificado por busca em largura).
2. O número de vizinhos de cada nó respeita `min_neighbors` e `max_neighbors`.
3. **Não há nós sem recursos**.
4. **Não há arestas** de um nó para ele mesmo.

Além disso, é verificado se `num_nodes` bate com a quantidade de nós encontrados. Se houver qualquer erro, todos são listados e o programa encerra com código de saída 1.

## Algoritmos de busca

Parâmetros de cada busca: `node_id` (nó que inicia), `resource_id` (recurso buscado), `ttl` (número máximo de saltos) e `algo` (algoritmo).

| Algoritmo | Descrição |
|---|---|
| `flooding` | A requisição é enviada a todos os vizinhos, que a retransmitem a todos os seus vizinhos, salto a salto, até o TTL acabar ou o recurso ser encontrado |
| `random_walk` | A requisição segue um único caminho: a cada salto, o nó atual escolhe um vizinho aleatório (evitando devolver ao nó anterior, exceto quando é o único vizinho) |
| `informed_flooding` | Inundação com cache local nos nós (ver abaixo) |
| `informed_random_walk` | Passeio aleatório com cache local nos nós (ver abaixo) |

### Regras comuns

- **TTL** é o número máximo de saltos. Com `ttl=1`, apenas os vizinhos diretos da origem recebem a requisição.
- Se a **origem** já possui o recurso (ou, nas buscas informadas, o tem no cache), a busca termina com **0 mensagens**.
- Um nó que possui o recurso (ou o tem no cache, nas buscas informadas) **responde e não repassa** a requisição.
- A **resposta** com a localização do recurso volta ao nó de origem pelo caminho inverso da requisição.

### Busca informada (cache)

Cada nó mantém um cache `recurso → nó que o guarda`. Quando uma busca é bem-sucedida, todos os nós do caminho entre a origem e o nó que respondeu gravam a localização do recurso. Nas buscas seguintes, qualquer nó que tenha o recurso no cache responde no lugar do dono do recurso, o que encurta a busca. O cache persiste enquanto o programa está em execução (e pode ser esvaziado com o comando `clear` no modo interativo). Não há invalidação de entradas, pois a rede é estática.

### Contagem de mensagens e de nós

- Cada **requisição enviada** entre dois nós conta como 1 mensagem, **incluindo duplicatas** que o destino descarta por já ter visto a requisição (no flooding, um nó não devolve a requisição ao nó de quem a recebeu).
- A **resposta** conta 1 mensagem por salto no caminho de volta. É contada **uma** resposta por busca, a do primeiro acerto.
- No **flooding**, a busca termina ao fim do salto em que ocorre o primeiro acerto. Todas as mensagens daquele salto contam, pois seriam enviadas em paralelo.
- No **passeio aleatório**, o caminho de volta tem o mesmo número de saltos do caminho percorrido, inclusive saltos que repetem nós.
- **Nós envolvidos** = a origem mais todos os nós que receberam ao menos uma requisição.

## Como executar

Todos os comandos são executados na pasta do projeto.

### Busca única

```powershell
py main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 3 --algo flooding
```

Argumentos: `--node`, `--resource`, `--ttl` e `--algo` (`flooding`, `informed_flooding`, `random_walk` ou `informed_random_walk`), todos obrigatórios nesse modo. O argumento opcional `--seed` fixa o gerador aleatório, para resultados reproduzíveis nos passeios aleatórios.

Saída de exemplo:

```
Rede carregada: 6 nós.
flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=9 | nós envolvidos=6
```

### Modo interativo

```powershell
py main.py configs/rede_pequena.json
```

Comandos disponíveis no prompt:

```
search <node_id> <resource_id> <ttl> <algo>
clear
quit
```

O modo interativo mantém os caches entre as buscas, então é o modo indicado para observar o efeito da busca informada. Exemplo:

```
> search n1 r4 3 informed_flooding
informed_flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=9 | nós envolvidos=6
> search n6 r4 3 informed_flooding
informed_flooding | n6 busca r4 (ttl=3): encontrado em n3 | mensagens=3 | nós envolvidos=3
> search n1 r4 3 informed_flooding
informed_flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=0 | nós envolvidos=1
```

### Configuração inválida

Se o arquivo violar alguma validação, o programa lista os erros e encerra:

```
Configuração inválida:
Aresta de n6 para ele mesmo
n6 tem 1 vizinhos (permitido: 2 a 3)
```

### Gerar topologias de teste

```powershell
py generate_topologies.py
```

Gera cinco arquivos em `configs/` (seed fixa 42, então a saída é sempre a mesma) e valida cada um com as mesmas regras do programa:

| Arquivo | Nós | Estrutura | Grau (mín.–máx.) | Grau médio |
|---|---:|---|---|---:|
| `ring_50` | 50 | anel | 2–2 | 2,0 |
| `grid_5x10` | 50 | grade 5×10 | 2–4 | 3,4 |
| `random_50_deg4` | 50 | anel + arestas aleatórias | 2–4 | 3,0 |
| `random_50_deg8` | 50 | anel + arestas aleatórias | 2–8 | 6,0 |
| `random_100_deg4` | 100 | anel + arestas aleatórias | 2–4 | 3,0 |

As redes aleatórias partem de um anel (o que garante a conexidade) e recebem arestas aleatórias até atingir o grau médio alvo, respeitando o grau máximo. Em todas as topologias, cada nó guarda 2 recursos únicos (`n1` tem `r1` e `r2`, `n2` tem `r3` e `r4`, e assim por diante).

### Executar os testes comparativos

```powershell
py compare.py
```

Imprime a tabela de resultados e grava `results/resultados.csv` e `results/resultados.md`.

## Metodologia dos testes

- 5 topologias × 3 valores de TTL (**5**, **25** e **100**) × 4 algoritmos = **60 combinações**.
- Para cada combinação, são executadas **200 buscas** com nó de origem e recurso sorteados. Todos os recursos buscados existem na rede, então toda falha é causada pelo TTL.
- A **mesma sequência de 200 buscas** é usada nos quatro algoritmos de uma topologia, para a comparação ser justa.
- Cada combinação começa com os **caches vazios**. Nas buscas informadas, o cache é preenchido ao longo das 200 buscas, e a média já inclui esse aprendizado.
- Seed fixa (42): os resultados são reproduzíveis.
- Métricas: **taxa de sucesso** (% de buscas que encontraram o recurso), **média de mensagens por busca** e **média de nós envolvidos por busca**.

## Resultados

Tabelas completas (60 linhas). Os mesmos dados estão em `results/resultados.csv`.

#### ring_50 — anel, 50 nós

| TTL | Algoritmo | Sucesso (%) | Msgs (média) | Nós (média) |
|---:|---|---:|---:|---:|
| 5 | `flooding` | 19.5 | 9.8 | 10.2 |
| 5 | `informed_flooding` | 20.0 | 9.7 | 10.1 |
| 5 | `random_walk` | 11.0 | 5.1 | 5.8 |
| 5 | `informed_random_walk` | 12.5 | 5.1 | 5.8 |
| 25 | `flooding` | 100.0 | 39.6 | 27.4 |
| 25 | `informed_flooding` | 100.0 | 27.7 | 19.4 |
| 25 | `random_walk` | 48.5 | 25.6 | 20.2 |
| 25 | `informed_random_walk` | 60.5 | 22.2 | 17.1 |
| 100 | `flooding` | 100.0 | 39.6 | 27.4 |
| 100 | `informed_flooding` | 100.0 | 27.7 | 19.4 |
| 100 | `random_walk` | 100.0 | 49.2 | 25.6 |
| 100 | `informed_random_walk` | 100.0 | 28.6 | 15.3 |

#### grid_5x10 — grade 5×10, 50 nós

| TTL | Algoritmo | Sucesso (%) | Msgs (média) | Nós (média) |
|---:|---|---:|---:|---:|
| 5 | `flooding` | 58.0 | 44.9 | 23.1 |
| 5 | `informed_flooding` | 69.0 | 37.7 | 19.8 |
| 5 | `random_walk` | 10.0 | 5.0 | 5.6 |
| 5 | `informed_random_walk` | 11.0 | 4.9 | 5.5 |
| 25 | `flooding` | 100.0 | 63.0 | 28.5 |
| 25 | `informed_flooding` | 100.0 | 38.6 | 18.8 |
| 25 | `random_walk` | 39.0 | 23.6 | 15.1 |
| 25 | `informed_random_walk` | 50.5 | 19.7 | 12.4 |
| 100 | `flooding` | 100.0 | 63.0 | 28.5 |
| 100 | `informed_flooding` | 100.0 | 38.6 | 18.8 |
| 100 | `random_walk` | 79.0 | 78.8 | 25.0 |
| 100 | `informed_random_walk` | 92.5 | 40.5 | 13.4 |

#### random_50_deg4 — aleatória, 50 nós, grau máx. 4

| TTL | Algoritmo | Sucesso (%) | Msgs (média) | Nós (média) |
|---:|---|---:|---:|---:|
| 5 | `flooding` | 90.5 | 47.2 | 31.8 |
| 5 | `informed_flooding` | 96.5 | 32.3 | 23.0 |
| 5 | `random_walk` | 11.0 | 4.9 | 5.6 |
| 5 | `informed_random_walk` | 12.0 | 4.9 | 5.6 |
| 25 | `flooding` | 100.0 | 50.1 | 32.3 |
| 25 | `informed_flooding` | 100.0 | 31.4 | 22.2 |
| 25 | `random_walk` | 41.5 | 24.2 | 17.0 |
| 25 | `informed_random_walk` | 64.0 | 19.4 | 13.1 |
| 100 | `flooding` | 100.0 | 50.1 | 32.3 |
| 100 | `informed_flooding` | 100.0 | 31.4 | 22.2 |
| 100 | `random_walk` | 90.0 | 68.3 | 25.0 |
| 100 | `informed_random_walk` | 94.5 | 38.1 | 14.1 |

#### random_50_deg8 — aleatória, 50 nós, grau máx. 8

| TTL | Algoritmo | Sucesso (%) | Msgs (média) | Nós (média) |
|---:|---|---:|---:|---:|
| 5 | `flooding` | 100.0 | 86.1 | 35.0 |
| 5 | `informed_flooding` | 100.0 | 54.6 | 27.3 |
| 5 | `random_walk` | 7.5 | 4.9 | 5.7 |
| 5 | `informed_random_walk` | 10.5 | 5.0 | 5.6 |
| 25 | `flooding` | 100.0 | 86.1 | 35.0 |
| 25 | `informed_flooding` | 100.0 | 54.6 | 27.3 |
| 25 | `random_walk` | 43.5 | 25.2 | 17.0 |
| 25 | `informed_random_walk` | 59.5 | 19.8 | 13.3 |
| 100 | `flooding` | 100.0 | 86.1 | 35.0 |
| 100 | `informed_flooding` | 100.0 | 54.6 | 27.3 |
| 100 | `random_walk` | 85.5 | 66.3 | 24.0 |
| 100 | `informed_random_walk` | 90.0 | 38.0 | 14.4 |

#### random_100_deg4 — aleatória, 100 nós, grau máx. 4

| TTL | Algoritmo | Sucesso (%) | Msgs (média) | Nós (média) |
|---:|---|---:|---:|---:|
| 5 | `flooding` | 70.0 | 71.1 | 52.7 |
| 5 | `informed_flooding` | 79.0 | 61.5 | 46.2 |
| 5 | `random_walk` | 9.0 | 5.1 | 5.8 |
| 5 | `informed_random_walk` | 9.0 | 5.1 | 5.8 |
| 25 | `flooding` | 100.0 | 94.9 | 61.4 |
| 25 | `informed_flooding` | 100.0 | 72.5 | 48.9 |
| 25 | `random_walk` | 21.0 | 25.2 | 21.3 |
| 25 | `informed_random_walk` | 27.0 | 24.6 | 20.3 |
| 100 | `flooding` | 100.0 | 94.9 | 61.4 |
| 100 | `informed_flooding` | 100.0 | 72.5 | 48.9 |
| 100 | `random_walk` | 64.5 | 86.4 | 42.7 |
| 100 | `informed_random_walk` | 69.5 | 68.8 | 34.8 |

### Análise

- **Flooding** encontra o recurso em 100% das buscas assim que o TTL é suficiente (TTL 25 em todas as topologias testadas), mas o custo cresce com a densidade da rede: nas redes de 50 nós com TTL 25, são 50,1 mensagens por busca com grau médio 3 (`random_50_deg4`) contra 86,1 com grau médio 6 (`random_50_deg8`). Com TTL 5, a taxa de sucesso depende da topologia: 19,5% no anel, que tem poucos vizinhos por nó e portanto alcança poucos nós em 5 saltos, e 100% na rede de grau médio 6.
- **Busca informada reduz o tráfego.** No flooding com TTL 25, a redução de mensagens por busca foi de 30,2% no anel, 38,7% na grade, 37,3% em `random_50_deg4`, 36,6% em `random_50_deg8` e 23,7% em `random_100_deg4`. A taxa de sucesso não piorou em nenhum caso.
- **Passeio aleatório** gera pouco tráfego por busca, mas com TTL curto quase nunca encontra o recurso: com TTL 5, a taxa de sucesso ficou entre 7,5% e 12,5% em todas as topologias. A média baixa de mensagens nesse caso (cerca de 5) reflete a desistência da busca ao esgotar o TTL, e não eficiência. Só com TTL 100 o passeio aleatório se torna viável, e mesmo assim não garante o resultado: 100% no anel, 79% na grade, 90% e 85,5% nas redes aleatórias de 50 nós e 64,5% na rede de 100 nós.
- **Passeio aleatório informado** foi o que mais se beneficiou do cache. Com TTL 100, a média de mensagens caiu 41,8% no anel, 48,5% na grade, 44,3% em `random_50_deg4`, 42,7% em `random_50_deg8` e 20,4% em `random_100_deg4`, e a taxa de sucesso subiu em todas as topologias em que não era 100% (por exemplo, de 79% para 92,5% na grade); no anel ela já era 100% nos dois casos.
- **Flooding versus passeio aleatório.** O flooding custa mais mensagens por busca nas redes densas e grandes (94,9 em `random_100_deg4` com TTL 25), mas tem sucesso garantido dentro do alcance do TTL. O passeio aleatório informado com TTL 100 chega a custar menos (38,1 contra 50,1 em `random_50_deg4`), porém com sucesso menor (94,5% contra 100%). A escolha é um compromisso entre tráfego e garantia de localização.
- **Ganho menor na rede de 100 nós.** A redução de mensagens da busca informada foi a menor em `random_100_deg4`. Uma explicação provável (não verificada com testes adicionais) é que essa rede tem 200 recursos para 200 buscas, então há menos repetição de recursos e o cache tem menos oportunidade de ser reaproveitado, enquanto nas redes de 50 nós os 100 recursos são buscados em média duas vezes cada.
- **Leitura das tabelas.** A média de mensagens mistura buscas com sucesso e sem sucesso, e por isso deve ser lida junto com a taxa de sucesso.

## Decisões de implementação e limitações

- A rede é **estática**: não há entrada ou saída de nós durante a execução, então o cache nunca precisa ser invalidado.
- Na busca informada, o cache só é atualizado quando uma busca tem sucesso.
- Se mais de um nó responder no mesmo salto do flooding, apenas a resposta do primeiro é contada (simplificação).
- As mensagens são **simuladas** em memória: não há comunicação real por rede entre processos.
- Não foram implementadas as funcionalidades opcionais do enunciado (representação gráfica da rede e animação das buscas).