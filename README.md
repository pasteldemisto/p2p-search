# p2p-search

Simulador de busca de recursos em redes P2P não estruturadas (Trabalho 7 de Computação Distribuída). O programa lê uma topologia em JSON, valida a rede e executa buscas com quatro algoritmos (`flooding`, `informed_flooding`, `random_walk`, `informed_random_walk`), informando quantas mensagens foram trocadas e quantos nós participaram. Os algoritmos são comparados com testes de carga feitos com o Locust.

## Sumário

1. [Funcionalidades](#funcionalidades)
2. [Estrutura do projeto](#estrutura-do-projeto)
3. [Instalação (Windows)](#instalação-windows)
4. [Formato do arquivo de configuração](#formato-do-arquivo-de-configuração)
5. [Como o simulador funciona](#como-o-simulador-funciona)
6. [Uso: `main.py`](#uso-mainpy)
7. [Visualização: desenho e animação](#visualização-desenho-e-animação)
8. [Geração de topologias](#geração-de-topologias)
9. [Testes comparativos com o Locust](#testes-comparativos-com-o-locust)
10. [Resultados](#resultados)
11. [Limitações](#limitações)

## Funcionalidades

- Leitura da rede a partir de um arquivo JSON e **validação** (rede conectada, limites de vizinhos, nós sem recursos, arestas de um nó para ele mesmo, arestas duplicadas ou com nós inexistentes). Todos os erros encontrados são listados de uma vez.
- Quatro algoritmos de busca: inundação, passeio aleatório e as versões informadas (com cache) de cada um.
- Saída de cada busca: se o recurso foi encontrado, em qual nó, o caminho percorrido, o total de mensagens (separado em requisições e respostas), o número de nós envolvidos e o comportamento do TTL a cada salto.
- Modo interativo, em que a rede é carregada uma vez e várias buscas são feitas em sequência (os caches persistem entre elas).
- Random walk com **backtracking** (opção `--backtracking`) e flooding que **continua após o acerto** (opção `--flood-continue`).
- Desenho da rede e animação da busca, mensagem por mensagem, e **salvamento de um GIF por busca** no modo interativo (`--gif-dir`).
- Gerador de topologias (anel, grade e aleatória) para os testes.
- Testes comparativos com o Locust, com cache frio e cache morno, e geração de tabelas e gráficos.

## Estrutura do projeto

```
p2p-search/
├── main.py                 # CLI: executa buscas, desenha e anima
├── config_loader.py        # leitura e validação do JSON
├── network.py              # classes Node e Network
├── algorithms.py           # os quatro algoritmos de busca e o SearchResult
├── visualize.py            # desenho da rede e animação (networkx + matplotlib)
├── generate_topologies.py  # gerador de topologias (ring, grid, random)
├── locustfile.py           # teste de carga/comparação com o Locust
├── run_matrix.py           # roda a matriz de testes e consolida os CSVs
├── plot_results.py         # gera tabelas (Markdown) e gráficos (PNG)
├── requirements.txt
├── examples/
│   └── example.json        # rede pequena de exemplo (6 nós)
├── topologies/             # topologias geradas (generate_topologies.py)
└── results/                # CSVs, tabelas e figuras dos testes
```

## Instalação (Windows)

Requer Python 3 (testado com 3.13). Na raiz do projeto:

```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

No PowerShell, se a ativação for bloqueada, use `venv\Scripts\Activate.ps1` e, se necessário, rode antes `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Dependências (`requirements.txt`): `locust`, `networkx`, `matplotlib`.

## Formato do arquivo de configuração

Exemplo (`examples/example.json`):

```json
{
  "num_nodes": 6,
  "min_neighbors": 2,
  "max_neighbors": 3,
  "resources": {
    "n1": ["r1", "r2"],
    "n2": ["r3"],
    "n3": ["r4"],
    "n4": ["r5", "r6"],
    "n5": ["r7"],
    "n6": ["r8"]
  },
  "edges": [
    ["n1", "n2"], ["n2", "n3"], ["n3", "n4"],
    ["n4", "n5"], ["n5", "n6"], ["n6", "n1"], ["n1", "n4"]
  ]
}
```

| Campo | Significado |
|---|---|
| `num_nodes` | Número de nós. Os nós são sempre `n1` até `nN`. |
| `min_neighbors`, `max_neighbors` | Limites de vizinhos que todo nó deve respeitar. |
| `resources` | Recursos de cada nó. Nenhum nó pode ficar sem recursos. |
| `edges` | Conexões. São **bidirecionais**: `["n1","n2"]` faz n1 e n2 serem vizinhos um do outro, e a aresta inversa `["n2","n1"]` é tratada como duplicata. |

## Como o simulador funciona

A simulação é síncrona e em memória: não há sockets nem threads. Cada "mensagem" é um envio simulado de um nó para um vizinho, registrado por um contador e por uma lista de eventos.

### Contagem de mensagens

- Cada envio de **requisição** conta como 1 mensagem, inclusive quando o destino já havia recebido a busca (a duplicata é descartada, mas a mensagem trafegou).
- Quando a localização é encontrada, a **resposta** volta à origem pelo mesmo caminho da ida, e cada salto dessa volta conta como 1 mensagem.
- `total de mensagens = requisições + respostas`. A origem aparece no total de **nós envolvidos**, junto com todos os nós que receberam a requisição.
- Se o recurso está no próprio nó de origem, a busca custa 0 mensagens.

### Algoritmos

- **`flooding`**: em rodadas (saltos). Em cada salto, todos os nós da fronteira enviam a requisição a todos os vizinhos, exceto àquele de quem a receberam. Cada nó processa a busca uma única vez. O TTL diminui 1 por salto. Um nó que possui o recurso responde e não reenvia. A busca termina no fim do salto em que apareceu o primeiro acerto (as mensagens desse salto inteiro são contadas). Havendo mais de um acerto no mesmo salto, vale o primeiro em ordem alfabética, para o resultado ser reproduzível. Esse é o comportamento padrão; com `--flood-continue` a busca não para no acerto (veja "Opções de comportamento").
- **`random_walk`**: um único "caminhante". A cada salto, a requisição vai para um vizinho escolhido ao acaso, e o TTL diminui 1. Evita voltar imediatamente ao nó anterior, a menos que ele seja o único vizinho. Pode revisitar nós mais adiante. O algoritmo é não determinístico; o argumento `--seed` o torna reproduzível. Com `--backtracking`, o comportamento muda (veja "Opções de comportamento").
- **`informed_flooding`** e **`informed_random_walk`**: as mesmas buscas, mas cada nó mantém um **cache local** (`resource_id -> nó que possui o recurso`).
  - Quando uma resposta volta, todos os nós do caminho (a origem e os intermediários) gravam a localização do recurso.
  - Um nó que recebe a requisição e já conhece a localização não repassa a busca: ele responde, e a resposta volta à origem. Se a origem já conhece o recurso, a busca custa 0 mensagens.
  - Os caches persistem entre buscas até serem limpos (comando `clear` no modo interativo).

### Opções de comportamento

Duas opções, **desligadas por padrão**, aproximam a simulação do funcionamento de uma rede real. Elas valem no modo normal e no interativo. As tabelas de resultados deste README foram geradas **sem** elas.

**`--backtracking`** (só para `random_walk` e `informed_random_walk`; ignorada nos algoritmos de flooding):

- O caminhante nunca visita o mesmo nó duas vezes. A cada passo, sorteia entre os vizinhos **ainda não visitados**.
- Se o nó atual não tem nenhum vizinho novo (beco sem saída), ele **retrocede ao nó anterior** do caminho atual e tenta outro vizinho de lá.
- Cada retrocesso é 1 mensagem e gasta 1 de TTL, como qualquer salto. Os retrocessos entram na contagem de requisições, e o resultado mostra quantos foram.
- A busca termina ao achar o recurso, ao esgotar o TTL ou quando a origem não tem mais caminhos a tentar. A resposta volta pelo caminho atual (da origem até o nó do acerto, sem os trechos desfeitos por retrocesso).
- Rodar a mesma busca de novo, sem fixar a semente, sorteia outros caminhos.

**`--flood-continue`** (só para `flooding` e `informed_flooding`; ignorada nos random walks):

- A busca só termina quando o TTL acaba ou não há mais nós a alcançar. Os demais nós continuam repassando a requisição, porque não sabem que outro nó achou o recurso.
- Um nó que possui o recurso (ou, na busca informada, o conhece pelo cache) responde e não repassa. Cada nó que responde usa o seu próprio caminho de volta, e todas as mensagens de resposta entram na contagem.
- A origem considera o recurso encontrado na primeira resposta que chega (empate: ordem alfabética dos nós).
- Na busca informada, os nós de todos os caminhos de resposta aprendem a localização, mas só ao **final** da busca (simplificação: durante a inundação, os caches não mudam).
- O total de mensagens é maior que no modo padrão. Na rede de exemplo, a busca `n1 r4 3 flooding` passa de 9 para 10 mensagens.

## Uso: `main.py`

Busca única (os quatro parâmetros do enunciado):

```
python main.py examples\example.json --node n1 --resource r4 --ttl 3 --algo flooding
```

| Argumento | Descrição |
|---|---|
| `config` (posicional) | Caminho do arquivo JSON. |
| `--node` | `node_id`: nó que inicia a busca. |
| `--resource` | `resource_id`: recurso buscado. Se ninguém o possui, o programa avisa, e a busca termina sem encontrá-lo. |
| `--ttl` | Limite de saltos da busca (inteiro, >= 0). |
| `--algo` | `flooding`, `informed_flooding`, `random_walk` ou `informed_random_walk`. |
| `--seed` | Semente do random walk, para repetir exatamente o mesmo caminho. |
| `--repeat N` | Repete a busca N vezes na mesma rede, sem limpar os caches. Útil para ver o efeito da busca informada. |
| `--interactive` | Modo interativo (veja abaixo). |
| `--draw` | Desenha a rede. Veja [Visualização](#visualização-desenho-e-animação). |
| `--save ARQUIVO` | Com `--draw`: salva a imagem em vez de abrir a janela. |
| `--animate` | Anima a busca (a última, se houver `--repeat`). |
| `--save-anim ARQUIVO.gif` | Com `--animate`: salva um GIF em vez de abrir a janela. |
| `--gif-dir PASTA` | No modo interativo: salva o GIF de **cada** busca nesta pasta (criada se não existir), sem abrir janela. Nome: `NNN_algoritmo_origem_recurso_ttlT.gif`. Com `--animate` também, a janela abre depois de salvar. |
| `--backtracking` | Random walk com backtracking (veja "Opções de comportamento"). |
| `--flood-continue` | Flooding que continua após o acerto (veja "Opções de comportamento"). |

Exemplo de saída:

```
Configuração válida: 6 nós, 7 arestas.
Algoritmo: flooding | origem: n1 | recurso: r4 | ttl: 3
Encontrado: sim
Nó com o recurso: n3
Caminho: n1 -> n2 -> n3
Mensagens: 9 (requisições: 7, respostas: 2)
Nós envolvidos: 6 (n1, n2, n3, n4, n5, n6)
  salto 1: ttl restante = 2, mensagens = 3
  salto 2: ttl restante = 1, mensagens = 4
```

Efeito do cache em uma única execução:

```
python main.py examples\example.json --node n1 --resource r4 --ttl 3 --algo informed_flooding --repeat 2
```

A execução 1 gasta 9 mensagens; a 2 gasta 0, porque `n1` já conhece o recurso.

### Modo interativo

```
python main.py examples\example.json --interactive
```

Comandos:

- `<node_id> <resource_id> <ttl> <algo>`: executa uma busca. Ex.: `n6 r4 3 informed_flooding`
- `clear`: limpa os caches de todos os nós.
- `quit`: sai.

Sequência de demonstração: `n1 r4 3 informed_flooding` (9 mensagens), `n6 r4 3 informed_flooding` (3 mensagens, respondido pelo cache de `n1`), `clear`, `n6 r4 3 informed_flooding` (11 mensagens).

Todas as buscas de uma sessão usam **a mesma rede**: os caches são compartilhados entre `informed_flooding` e `informed_random_walk`, e a sequência de sorteios do random walk (`--seed`) avança a cada busca, então a ordem das buscas influencia os caminhos sorteados.

### Roteiro de demonstração

```
python main.py examples\example.json --interactive --backtracking --seed 0 --gif-dir gifs --flood-continue
```

Com todas as opções ligadas, uma única sessão permite executar os quatro algoritmos, um após o outro, e guardar o GIF de cada busca em `gifs\`:

| Digite | Resultado esperado |
|---|---|
| `n1 r4 3 flooding` | 10 mensagens (flooding continua após o acerto) |
| `n1 r4 6 random_walk` | 8 mensagens, com 2 retrocessos (backtracking), na primeira busca aleatória da sessão |
| `n1 r4 3 informed_flooding` | 10 mensagens (e preenche os caches) |
| `n1 r4 3 informed_flooding` | 0 mensagens (cache na origem) |
| `n6 r4 3 informed_random_walk` | busca aleatória que pode usar o cache dos nós que já aprenderam |
| `clear` | limpa os caches |
| `quit` | sai |

Cada busca gera um GIF numerado em `gifs\`.

## Visualização: desenho e animação

```
python main.py examples\example.json --draw
python main.py examples\example.json --draw --save rede.png
python main.py examples\example.json --node n1 --resource r4 --ttl 3 --algo flooding --animate
python main.py examples\example.json --node n1 --resource r4 --ttl 3 --algo flooding --animate --save-anim flooding.gif
```

- O **desenho** mostra os nós, as conexões e os recursos de cada nó. O layout é fixo (mesma posição em toda execução).
- A **animação** reproduz a lista de eventos registrada pela busca, sem executá-la de novo. Há um quadro por salto, com as mensagens do salto como setas: **vermelhas** para requisições, **laranjas** para retrocessos (`--backtracking`) e **verdes** para respostas. Com `--flood-continue`, um mesmo quadro pode misturar requisições e respostas, porque as respostas viajam enquanto a inundação ainda se espalha. Os nós aparecem em **vermelho claro** (origem), **amarelo** (alcançados), **verde** (nó que respondeu) e **azul** (ainda não alcançados). O título de cada quadro mostra o salto, as mensagens enviadas até ali (`n/total`) e o TTL restante. No último quadro aparece o resultado.
- Na busca informada, o nó verde é quem **respondeu**, que pode ser um nó intermediário respondendo pelo cache, e não o dono do recurso.
- No modo interativo, `--animate` anima cada busca digitada e `--gif-dir PASTA` salva o GIF de cada busca.
- Se a janela não abrir no seu ambiente, use `--save` e `--save-anim` para gerar arquivos.

## Geração de topologias

```
python generate_topologies.py --type ring --nodes 8 --out topologies\ring_8.json
python generate_topologies.py --all
```

| Argumento | Descrição |
|---|---|
| `--type` | `ring` (todo nó com 2 vizinhos), `grid` (grade com 2 a 4 vizinhos; o número de nós precisa ter divisor >= 2) ou `random` (conectada, com `--min` a `--max` vizinhos). |
| `--nodes` | Número de nós. |
| `--out` | Arquivo JSON de saída. |
| `--resources-per-node` | Recursos únicos por nó (padrão 2). Cada recurso existe em um único nó. |
| `--min`, `--max` | Limites de vizinhos (só `random`; padrão 2 e 4). |
| `--extra` | Arestas extras (só `random`; padrão: nós/2). |
| `--seed` | Semente (padrão 42). A mesma semente gera a mesma topologia. |
| `--all` | Gera a suíte de testes: ring, grid e random com 16, 36 e 100 nós, na pasta `topologies/` (`--outdir` muda a pasta). |

Toda configuração gerada passa pela mesma validação do `config_loader` antes de ser gravada.

## Testes comparativos com o Locust

O `locustfile.py` define um `User` customizado que chama diretamente o simulador (sem HTTP). Em cada iteração, ele sorteia **um** par (nó de origem, recurso) e executa os **quatro algoritmos nesse mesmo par**, para que as diferenças venham do algoritmo, e não do sorteio. Cada algoritmo usa a sua própria cópia da rede, então o cache de um não contamina os outros.

Para cada algoritmo, são medidos o número de buscas, a **média de mensagens por busca** (que inclui as respostas) e a **porcentagem de buscas sem resultado**. No Locust, uma busca sem resultado é registrada como "falha", e por isso o Locust sai com código 1 ao final. Isso é esperado.

Uma execução avulsa:

```
locust -f locustfile.py --headless -u 1 -r 1 -t 10s --topology topologies\ring_36.json --ttl 20 --reset-every 20 --p2p-out results\ring_36.csv
```

Use sempre `-u 1` (um usuário), porque o contador de iterações é compartilhado.

Os testes do Locust usam sempre o comportamento padrão (sem `--backtracking` e sem `--flood-continue`): essas opções existem só no `main.py`.

| Argumento | Descrição |
|---|---|
| `--topology` | Arquivo JSON da topologia. |
| `--ttl` | TTL de todas as buscas (padrão 10). |
| `--p2p-seed` | Semente do sorteio das buscas (padrão 42). |
| `--reset-every N` | Limpa os caches a cada N iterações. `1` (padrão) é **cache frio**: toda busca começa com os caches vazios. `N > 1` deixa o cache esquentar durante N buscas (**cache morno**). `0` nunca limpa. |
| `--p2p-out` | CSV onde gravar o resumo (`topology, ttl, reset_every, algo, searches, avg_messages, not_found_pct`). |

Com cache frio, os algoritmos informados se comportam como os comuns, porque o cache só ajuda em buscas **seguintes**. A vantagem da busca informada só aparece com o cache aquecido. Com `--reset-every 0` o cache satura (todos os pares acabam conhecidos) e a média cai quase a zero, então esse valor serve só para demonstrar o limite.

### Matriz completa

```
python run_matrix.py
python plot_results.py
```

`run_matrix.py` roda as 9 topologias da suíte com `reset_every` 1 e 100 (18 execuções de 10 s, cerca de 4 minutos), grava um CSV por execução em `results\matrix\` e consolida tudo em `results\all_results.csv`. Opções: `--duration` (segundos por execução), `--ttl` (padrão 20), `--reset-every` (lista, padrão `1 100`), `--only` (filtra topologias pelo nome, ex.: `--only ring_16`) e `--seed`.

`plot_results.py` lê o `all_results.csv` e gera `results\tables.md` (tabelas em Markdown) e 4 gráficos PNG em `results\figures\`: mensagens com cache frio, mensagens com cache morno, porcentagem de buscas sem resultado e redução de mensagens pelo cache.

## Resultados

Parâmetros: TTL 20, 10 s por execução, semente 42, 2 recursos por nó. Cada célula mostra a média de mensagens por busca e, entre parênteses, a porcentagem de buscas sem resultado.

### Cache frio (`reset_every = 1`)

| Topologia | Nós | flooding | informed_flooding | random_walk | informed_random_walk |
|---|---|---|---|---|---|
| ring | 16 | 11,99 (0,0%) | 11,99 (0,0%) | 15,00 (0,0%) | 15,04 (0,0%) |
| ring | 36 | 26,99 (0,0%) | 26,99 (0,0%) | 19,98 (41,8%) | 19,97 (41,5%) |
| ring | 100 | 36,17 (59,1%) | 36,17 (59,1%) | 19,97 (79,1%) | 19,99 (79,8%) |
| grid | 16 | 16,92 (0,0%) | 16,92 (0,0%) | 15,87 (20,4%) | 15,97 (20,8%) |
| grid | 36 | 42,93 (0,0%) | 42,93 (0,0%) | 18,96 (56,6%) | 18,91 (56,9%) |
| grid | 100 | 130,10 (0,0%) | 130,10 (0,0%) | 19,70 (82,8%) | 19,70 (83,6%) |
| random | 16 | 17,99 (0,0%) | 17,99 (0,0%) | 16,05 (21,6%) | 16,05 (21,9%) |
| random | 36 | 40,85 (0,0%) | 40,85 (0,0%) | 19,11 (52,2%) | 19,08 (52,7%) |
| random | 100 | 108,00 (0,0%) | 108,00 (0,0%) | 19,83 (80,8%) | 19,97 (80,7%) |

### Cache morno (`reset_every = 100`)

| Topologia | Nós | flooding | informed_flooding | random_walk | informed_random_walk |
|---|---|---|---|---|---|
| ring | 16 | 12,03 (0,0%) | 7,09 (0,0%) | 15,06 (0,0%) | 6,80 (0,0%) |
| ring | 36 | 26,93 (0,0%) | 20,74 (0,0%) | 19,99 (41,6%) | 17,60 (32,7%) |
| ring | 100 | 36,04 (58,8%) | 35,59 (57,9%) | 19,98 (79,1%) | 19,82 (79,0%) |
| grid | 16 | 17,03 (0,0%) | 9,39 (0,0%) | 16,04 (20,6%) | 8,22 (9,0%) |
| grid | 36 | 42,79 (0,0%) | 31,05 (0,0%) | 18,87 (56,3%) | 16,91 (47,1%) |
| grid | 100 | 130,40 (0,0%) | 114,99 (0,0%) | 19,67 (82,7%) | 19,66 (82,1%) |
| random | 16 | 18,04 (0,0%) | 10,60 (0,0%) | 16,12 (22,1%) | 8,29 (9,4%) |
| random | 36 | 40,66 (0,0%) | 30,27 (0,0%) | 19,04 (52,7%) | 16,23 (41,2%) |
| random | 100 | 107,03 (0,0%) | 94,86 (0,0%) | 19,80 (80,7%) | 19,69 (78,5%) |

### Observações

- **Flooding contra random walk.** O random walk gasta bem menos mensagens, mas **falha com muito mais frequência**: nas redes de 100 nós, cerca de 80% das buscas terminam sem encontrar o recurso, contra 0% do flooding nas grades e nas redes aleatórias. A média de mensagens sozinha não é uma comparação justa, e por isso as duas métricas são reportadas juntas. O custo do flooding cresce rapidamente com o tamanho e a conectividade da rede (grade de 100 nós: cerca de 130 mensagens por busca).
- **Efeito da topologia.** O anel tem poucas conexões, então o flooding custa pouco (36 mensagens com 100 nós), mas o diâmetro é grande (50 saltos com 100 nós) e o TTL 20 deixa 59% das buscas sem resultado. Na grade e na rede aleatória, o diâmetro é pequeno e o TTL 20 alcança toda a rede, mas cada salto envia mais mensagens.
- **Busca informada.** Com cache frio, ela empata com a busca comum. Com cache morno (100 buscas entre limpezas), o `informed_flooding` reduziu as mensagens em cerca de 41% a 45% nas redes de 16 nós, 23% a 27% nas de 36 nós e 1% a 12% nas de 100 nós. O ganho encolhe com o tamanho da rede porque, numa janela fixa de 100 buscas, é cada vez mais raro repetir um par (origem, recurso). A busca informada também reduz a porcentagem de buscas sem resultado do random walk (por exemplo, de 41,6% para 32,7% no anel de 36 nós), porque um nó com o cache preenchido responde mesmo que o dono do recurso esteja além do alcance do TTL.
- **Variação entre execuções.** As execuções são limitadas por tempo, então o número de buscas muda de uma para outra e as médias variam um pouco. Diferenças de cerca de 0,3 mensagem ou menos entre linhas comparáveis não são significativas.

## Limitações

- Cada recurso existe em um único nó, e as topologias são estáticas. Entrada e saída de nós durante a execução (e, portanto, invalidação de cache) não foram implementadas.
- Por padrão, o random walk não tem backtracking (ele só volta ao nó anterior se este for o único vizinho) e o flooding para no salto do primeiro acerto. Os comportamentos mais próximos de uma rede real estão nas opções `--backtracking` e `--flood-continue`, que não foram usadas nos testes comparativos com o Locust.
- Com `--flood-continue` na busca informada, os caches só são atualizados ao final da busca, e não durante a inundação.
- A simulação é em memória e sequencial: o tempo de resposta medido pelo Locust não representa latência de rede, e por isso a comparação usa o número de mensagens.
- O cache nunca expira. Como a rede é estática, não há entradas desatualizadas.