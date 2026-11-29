# Busca de recursos em redes P2P não estruturadas

Trabalho 7 — Computação Distribuída (Prof. Nabor C. Mendonça)

Programa em Python que carrega uma rede P2P não estruturada a partir de um arquivo JSON, valida a configuração e permite buscar recursos usando quatro algoritmos: `flooding`, `informed_flooding`, `random_walk` e `informed_random_walk`. Para cada busca, o programa informa o **número total de mensagens trocadas** e o **número total de nós envolvidos**. O repositório inclui também a visualização da rede, a animação das buscas, um gerador de topologias, um script de testes comparativos e um script de gráficos.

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
- **Representação gráfica da rede** (`--draw`) e **animação em tempo real de cada busca** (`--animate`), com opção de salvar a animação em GIF (`--gif`).
- **Gerador de topologias** (anel, grade e aleatória), **gerador de configurações inválidas** (para testar a validação), **testes comparativos** (tabelas em CSV e Markdown) e **gráficos** dos resultados.

## Requisitos e instalação

- Python **3.9 ou superior** (desenvolvido e testado com Python 3.13).
- Bibliotecas externas, listadas em `requirements.txt`: `networkx` e `matplotlib`. Elas só são necessárias para `--draw`, `--animate`, `--gif` e `plot_results.py`. A leitura, a validação e as buscas usam apenas a biblioteca padrão do Python.

Instalação em um ambiente virtual (`venv`), a partir da pasta do projeto:

**Windows (PowerShell):**

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Observações:

- Se o PowerShell bloquear o `activate` por política de execução, rode antes `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` e tente de novo.
- Com o ambiente virtual ativo, o comando é `python`. Nos exemplos deste README usamos `python`. No Windows, fora do ambiente virtual, o equivalente é `py`.
- Para sair do ambiente virtual: `deactivate`.

## Estrutura do projeto

```
p2p-search/
├── configs/                      arquivos JSON de redes
│   └── invalid/                  configurações inválidas (geradas), para testar a validação
├── results/                      saída dos testes (resultados.csv, resultados.md e gráficos .png)
├── main.py                       interface de linha de comando (busca única e modo interativo)
├── config_loader.py              leitura e validação do arquivo JSON
├── network.py                    classes Node e Network
├── algorithms.py                 os quatro algoritmos de busca (e o registro das mensagens)
├── visualize.py                  desenho da rede e animação das buscas
├── generate_topologies.py        gerador de topologias de teste
├── generate_invalid_configs.py   gerador de configurações inválidas
├── compare.py                    testes comparativos entre algoritmos e topologias
├── plot_results.py               gráficos a partir de results/resultados.csv
├── requirements.txt              dependências (networkx, matplotlib)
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

| Campo | Obrigatório | Descrição |
|---|---|---|
| `num_nodes` | sim | Número total de nós da rede |
| `min_neighbors` / `max_neighbors` | sim | Limites de vizinhos de cada nó |
| `resources` | sim | Para cada nó, a lista de recursos que ele mantém |
| `edges` | sim | Lista de pares de nós. As arestas são **não direcionadas**: `["n1", "n2"]` vale nos dois sentidos, e arestas duplicadas são tratadas como uma só |
| `positions` | não | Coordenadas `[x, y]` de cada nó, usadas só para desenhar a rede. Sem este campo, o desenho usa um layout automático. As validações e os algoritmos ignoram o campo |

O conjunto de nós é formado pelos nós que aparecem em `resources` e em `edges`. Esse conjunto deve ter exatamente `num_nodes` elementos.

## Validações

Após ler o arquivo, o programa verifica:

1. A rede **não está particionada** (existe caminho entre quaisquer dois nós, verificado por busca em largura).
2. O número de vizinhos de cada nó respeita `min_neighbors` e `max_neighbors`.
3. **Não há nós sem recursos**.
4. **Não há arestas** de um nó para ele mesmo.

Além disso, é verificado se todos os campos obrigatórios existem e se `num_nodes` bate com a quantidade de nós encontrados. Se houver qualquer erro, todos são listados e o programa encerra com código de saída 1. Arquivo inexistente e JSON malformado também encerram com código 1 e uma mensagem própria.

## Algoritmos de busca

Parâmetros de cada busca: `node_id` (nó que inicia), `resource_id` (recurso buscado), `ttl` (número máximo de saltos) e `algo` (algoritmo).

| Algoritmo | Descrição |
|---|---|
| `flooding` | A requisição é enviada a todos os vizinhos, que a retransmitem a todos os seus vizinhos, salto a salto, até o TTL acabar ou o recurso ser encontrado |
| `random_walk` | A requisição segue um único caminho: a cada salto, o nó atual escolhe um vizinho aleatório (evitando devolver ao nó anterior, exceto quando é o único vizinho) |
| `informed_flooding` | Inundação com cache local nos nós (ver abaixo) |
| `informed_random_walk` | Passeio aleatório com cache local nos nós (ver abaixo) |

### Regras comuns

- **TTL** é o número máximo de saltos. Com `ttl=1`, apenas os vizinhos diretos da origem recebem a requisição. Com `ttl=0`, nenhuma mensagem é enviada.
- Se a **origem** já possui o recurso (ou, nas buscas informadas, o tem no cache), a busca termina com **0 mensagens**.
- Um nó que possui o recurso (ou o tem no cache, nas buscas informadas) **responde e não repassa** a requisição.
- A **resposta** com a localização do recurso volta ao nó de origem pelo caminho inverso da requisição.

### Busca informada (cache)

Cada nó mantém um cache `recurso → nó que o guarda`. Quando uma busca é bem-sucedida, todos os nós do caminho entre a origem e o nó que respondeu gravam a localização do recurso. Nas buscas seguintes, qualquer nó que tenha o recurso no cache responde no lugar do dono do recurso, o que encurta a busca. O cache persiste enquanto o programa está em execução (e pode ser esvaziado com o comando `clear` no modo interativo). Não há invalidação de entradas, pois a rede é estática.

Como o cache vive apenas na memória do processo, uma **busca única** (por argumentos) sempre começa com os caches vazios. Para observar o efeito do cache, use o **modo interativo**.

### Contagem de mensagens e de nós

- Cada **requisição enviada** entre dois nós conta como 1 mensagem, **incluindo duplicatas** que o destino descarta por já ter visto a requisição (no flooding, um nó não devolve a requisição ao nó de quem a recebeu).
- A **resposta** conta 1 mensagem por salto no caminho de volta. É contada **uma** resposta por busca, a do primeiro acerto.
- No **flooding**, a busca termina ao fim do salto em que ocorre o primeiro acerto. Todas as mensagens daquele salto contam, pois seriam enviadas em paralelo.
- No **passeio aleatório**, o caminho de volta tem o mesmo número de saltos do caminho percorrido, inclusive saltos que repetem nós.
- **Nós envolvidos** = a origem mais todos os nós que receberam ao menos uma requisição.

## Referência dos argumentos

```
python main.py <config> [--node N --resource R --ttl T --algo A] [--seed S] [--draw] [--animate] [--gif ARQUIVO]
```

| Argumento | Obrigatório | Valores aceitos | Descrição |
|---|---|---|---|
| `config` (posicional) | sempre | caminho de um arquivo JSON | Arquivo de configuração da rede. É carregado e validado antes de qualquer outra ação |
| `--node NODE` | na busca única | id de um nó da rede (ex.: `n1`) | Nó que inicia a busca. Se o nó não existe, o programa informa o erro |
| `--resource RESOURCE` | na busca única | qualquer id de recurso (ex.: `r4`) | Recurso buscado. Pode ser um recurso que não existe na rede: a busca simplesmente termina sem encontrá-lo |
| `--ttl TTL` | na busca única | inteiro maior ou igual a 0 | Número máximo de saltos. `0` não envia nenhuma mensagem. Valores negativos ou não inteiros são rejeitados |
| `--algo ALGO` | na busca única | `flooding`, `informed_flooding`, `random_walk`, `informed_random_walk` | Algoritmo de busca |
| `--seed SEED` | não | inteiro | Fixa o gerador aleatório. Só afeta os passeios aleatórios (o flooding é determinístico). Com a mesma seed, a mesma sequência de escolhas é repetida. Sem a seed, cada execução pode seguir um caminho diferente |
| `--draw` | não | (sem valor) | Abre uma janela com o desenho da rede antes de continuar. O programa só prossegue depois que a janela é fechada |
| `--animate` | não | (sem valor) | Abre uma janela animada para **cada busca**, mostrando requisições, respostas e nós alcançados. O programa só prossegue depois que a janela é fechada |
| `--gif ARQUIVO` | não | caminho terminando em `.gif` | Salva a animação da busca no arquivo, **sem precisar abrir janela**. No modo interativo, o arquivo é sobrescrito a cada busca (guarda a última) |
| `-h`, `--help` | não | (sem valor) | Mostra a ajuda e encerra |

### Modos de execução

| O que você passa | Modo |
|---|---|
| Só `config` (e, opcionalmente, `--seed`, `--draw`, `--animate`, `--gif`) | **Modo interativo**: abre um prompt `>` para várias buscas, com os caches preservados |
| `config` + `--node` + `--resource` + `--ttl` + `--algo` | **Busca única**: executa uma busca e encerra |
| `config` + apenas alguns dos quatro parâmetros de busca | Erro: `Para uma busca única, informe --node, --resource, --ttl e --algo juntos.` |

### Comandos do modo interativo

| Comando | Descrição |
|---|---|
| `search <node_id> <resource_id> <ttl> <algo>` | Executa uma busca (os mesmos parâmetros da busca única, nesta ordem) |
| `clear` | Esvazia o cache de todos os nós |
| `quit` ou `exit` | Encerra o programa |

### Códigos de saída

| Código | Significado |
|---|---|
| `0` | Execução normal |
| `1` | Configuração inválida, arquivo inexistente ou JSON malformado, parâmetro de busca inválido (nó inexistente, TTL negativo) ou parâmetros de busca incompletos |
| `2` | Erro de uso detectado pela leitura dos argumentos (algoritmo desconhecido, TTL não inteiro, `config` ausente) |

### Outros scripts

| Script | Argumentos | O que faz |
|---|---|---|
| `generate_topologies.py` | nenhum | Gera 5 topologias em `configs/` (seed fixa 42) e valida cada uma |
| `generate_invalid_configs.py` | nenhum | Gera 7 arquivos inválidos em `configs/invalid/`, a partir de `configs/rede_pequena.json` |
| `compare.py` | nenhum | Roda os testes comparativos e grava `results/resultados.csv` e `results/resultados.md`. Os parâmetros ficam nas constantes do topo do arquivo: `TOPOLOGIES`, `TTLS`, `NUM_SEARCHES` e `SEED` |
| `plot_results.py` | nenhum | Lê `results/resultados.csv` e gera os 3 gráficos em `results/` (rode `compare.py` antes) |

As topologias geradas por `generate_topologies.py`:

| Arquivo | Nós | Estrutura | Grau (mín.–máx.) | Grau médio |
|---|---:|---|---|---:|
| `ring_50` | 50 | anel | 2–2 | 2,0 |
| `grid_5x10` | 50 | grade 5×10 | 2–4 | 3,4 |
| `random_50_deg4` | 50 | anel + arestas aleatórias | 2–4 | 3,0 |
| `random_50_deg8` | 50 | anel + arestas aleatórias | 2–8 | 6,0 |
| `random_100_deg4` | 100 | anel + arestas aleatórias | 2–4 | 3,0 |

As redes aleatórias partem de um anel (o que garante a conexidade) e recebem arestas aleatórias até atingir o grau médio alvo, respeitando o grau máximo. Em todas as topologias, cada nó guarda 2 recursos únicos (`n1` tem `r1` e `r2`, `n2` tem `r3` e `r4`, e assim por diante). As topologias `ring_50` e `grid_5x10` trazem o campo opcional `positions`, para o desenho ficar alinhado.

## Animações e GIFs

Cada busca pode ser **animada em uma janela** (`--animate`), **salva em um arquivo GIF** (`--gif`) ou as duas coisas ao mesmo tempo. Isso exige as bibliotecas do `requirements.txt` instaladas (`networkx` e `matplotlib`).

### O que a animação mostra

A animação tem um quadro inicial, um quadro por salto da busca e um quadro final com o resultado:

- **Azul**: o nó que iniciou a busca.
- **Amarelo**: nós que já receberam a requisição.
- **Verde**: o nó que respondeu (o dono do recurso ou, nas buscas informadas, um nó que o tinha no cache).
- **Seta laranja**: requisições enviadas no salto atual. No flooding, todas as mensagens de um mesmo salto aparecem juntas.
- **Seta verde**: a resposta voltando à origem, um salto por quadro.
- **Linhas laranja claras**: caminhos usados nos saltos anteriores.
- O **título** mostra o salto atual, as mensagens naquele passo e o total até o momento. O último quadro mostra o resultado da busca (por exemplo, `respondido pelo cache de n1`).

### Opções

| Parâmetros | O que acontece |
|---|---|
| (nenhum dos dois) | Só o resultado em texto |
| `--animate` | Abre uma janela com a animação de cada busca. O programa espera a janela ser fechada |
| `--gif ARQUIVO.gif` | Salva a animação no arquivo, **sem abrir janela** |
| `--animate --gif ARQUIVO.gif` | Salva o arquivo e abre a janela |

### Como salvar um GIF, passo a passo

1. Abra o terminal na pasta do projeto e ative o ambiente virtual.
2. Rode uma busca com `--gif` e o nome do arquivo:

   ```
   python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 3 --algo flooding --gif results/flooding_pequena.gif
   ```

3. O resultado da busca aparece primeiro:

   ```
   Rede carregada: 6 nós.
   flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=9 | nós envolvidos=6
   ```

   O arquivo só está pronto quando o terminal volta ao prompt, depois de alguns segundos (cada quadro é desenhado e gravado).
4. Abra `results/flooding_pequena.gif` no navegador ou em um visualizador de imagens.

### Mais exemplos

Passeio aleatório, reproduzível com `--seed` (a mesma seed gera sempre o mesmo GIF):

```
python main.py configs/grid_5x10.json --node n1 --resource r99 --ttl 8 --algo random_walk --seed 3 --gif results/passeio_grade.gif
```

Rede maior (o flooding precisa alcançar os 50 nós):

```
python main.py configs/grid_5x10.json --node n1 --resource r100 --ttl 25 --algo flooding --gif results/flooding_grade.gif
```

Salvar e também ver a animação na janela:

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 3 --algo flooding --animate --gif results/flooding_pequena.gif
```

**Efeito do cache num GIF.** Uma busca única sempre começa com os caches vazios, então para animar uma busca respondida pelo cache é preciso o modo interativo:

```
python main.py configs/rede_pequena.json --gif results/cache.gif
```

```
search n1 r4 3 informed_flooding
search n6 r4 3 informed_flooding
quit
```

No modo interativo o arquivo é **sobrescrito a cada busca**, então depois do `quit` o `cache.gif` guarda a **última** busca: a de `n6`, de 4 quadros, que termina com `respondido pelo cache de n1`. Para guardar várias buscas, renomeie o arquivo antes de fazer a próxima, ou rode buscas únicas com nomes de arquivo diferentes.

### Detalhes do arquivo gerado

- Cada quadro dura 0,9 segundo, e o GIF repete em loop.
- Tamanho e tempo dependem da busca. Em uma máquina de teste: a busca da rede pequena (6 quadros) gerou cerca de 0,3 MB em 3 segundos, e a do flooding na grade de 50 nós (28 quadros) cerca de 1,8 MB em 10 segundos. Na sua máquina os tempos podem variar.
- A pasta do arquivo é criada automaticamente se não existir.
- O nome deve terminar em `.gif`. Caso contrário o programa avisa `O arquivo de --gif deve terminar em .gif (ex.: busca.gif)` e encerra.
- Um arquivo que já existe é sobrescrito sem aviso.
- O desenho estático da rede (`--draw`) não tem opção de salvar por linha de comando. Para guardá-lo, use o ícone de salvar da barra de ferramentas da janela.

## Roteiro de testes

Todos os comandos abaixo partem da pasta do projeto, com o ambiente virtual ativo. As saídas mostradas são as esperadas (as buscas com passeio aleatório usam `--seed` para serem reproduzíveis).

### 0. Preparação

```
python generate_topologies.py
python generate_invalid_configs.py
```

Isso cria as 5 topologias e os 7 arquivos inválidos em `configs/`. O arquivo `configs/rede_pequena.json` (6 nós) é o exemplo básico usado na maior parte dos testes.

### 1. Validação do arquivo de configuração

Cada comando abaixo deve falhar com código de saída 1 e a mensagem indicada.

| Arquivo | O que há de errado | Saída esperada |
|---|---|---|
| `self_loop.json` | aresta `n6 → n6` | `Aresta de n6 para ele mesmo` e `n6 tem 1 vizinhos (permitido: 2 a 3)` |
| `partitioned.json` | dois triângulos desconectados | `A rede está particionada` |
| `too_many_neighbors.json` | `n1` com 5 vizinhos (máximo 3) | `n1 tem 5 vizinhos (permitido: 2 a 3)` |
| `no_resources.json` | `n3` com lista de recursos vazia | `n3 não tem recursos` |
| `wrong_num_nodes.json` | `num_nodes` é 7, mas há 6 nós | `num_nodes é 7, mas foram encontrados 6 nós` |
| `missing_field.json` | campo `edges` ausente | `Campo obrigatório ausente: 'edges'` |
| `malformed.json` | JSON truncado | `Arquivo JSON malformado: ...` (o texto depois dos dois pontos vem do leitor de JSON do Python, e a posição exata depende do arquivo) |

Exemplo:

```
python main.py configs/invalid/self_loop.json
```

```
Configuração inválida:
Aresta de n6 para ele mesmo
n6 tem 1 vizinhos (permitido: 2 a 3)
```

Arquivo que não existe:

```
python main.py configs/nao_existe.json
```

```
Arquivo não encontrado: configs/nao_existe.json
```

### 2. Busca única com cada algoritmo

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 3 --algo flooding
```

```
Rede carregada: 6 nós.
flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=9 | nós envolvidos=6
```

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 3 --algo informed_flooding
```

```
Rede carregada: 6 nós.
informed_flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=9 | nós envolvidos=6
```

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 10 --algo random_walk --seed 42
```

```
Rede carregada: 6 nós.
random_walk | n1 busca r4 (ttl=10): encontrado em n3 | mensagens=8 | nós envolvidos=5
```

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 10 --algo informed_random_walk --seed 42
```

```
Rede carregada: 6 nós.
informed_random_walk | n1 busca r4 (ttl=10): encontrado em n3 | mensagens=8 | nós envolvidos=5
```

Numa busca única o cache começa vazio, então a versão informada se comporta como a versão sem cache. A diferença aparece no modo interativo (seção 5).

### 3. Casos de borda

| Comando (após `python main.py configs/rede_pequena.json`) | Situação | Saída esperada |
|---|---|---|
| `--node n1 --resource r4 --ttl 1 --algo flooding` | TTL curto demais para chegar a `r4` | `flooding \| n1 busca r4 (ttl=1): NÃO encontrado \| mensagens=3 \| nós envolvidos=4` |
| `--node n1 --resource r4 --ttl 0 --algo flooding` | TTL zero | `flooding \| n1 busca r4 (ttl=0): NÃO encontrado \| mensagens=0 \| nós envolvidos=1` |
| `--node n1 --resource r99 --ttl 5 --algo flooding` | recurso que não existe | `flooding \| n1 busca r99 (ttl=5): NÃO encontrado \| mensagens=9 \| nós envolvidos=6` |
| `--node n1 --resource r1 --ttl 3 --algo flooding` | a origem já tem o recurso | `flooding \| n1 busca r1 (ttl=3): encontrado em n1 \| mensagens=0 \| nós envolvidos=1` |

### 4. Reprodutibilidade (`--seed`)

Com a mesma seed, o passeio aleatório repete exatamente o mesmo caminho. Rode o comando abaixo duas vezes:

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 10 --algo random_walk --seed 7
```

```
Rede carregada: 6 nós.
random_walk | n1 busca r4 (ttl=10): encontrado em n3 | mensagens=4 | nós envolvidos=3
```

Sem `--seed`, o resultado pode mudar de uma execução para outra. O flooding não depende da seed.

### 5. Busca informada no modo interativo

Abra o modo interativo (só o arquivo, sem parâmetros de busca):

```
python main.py configs/rede_pequena.json
```

Digite, uma linha por vez:

```
search n1 r4 3 informed_flooding
search n6 r4 3 informed_flooding
search n1 r4 3 informed_flooding
clear
search n6 r4 3 informed_flooding
quit
```

Saída esperada:

```
informed_flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=9 | nós envolvidos=6
informed_flooding | n6 busca r4 (ttl=3): encontrado em n3 | mensagens=3 | nós envolvidos=3
informed_flooding | n1 busca r4 (ttl=3): encontrado em n3 | mensagens=0 | nós envolvidos=1
Caches esvaziados.
informed_flooding | n6 busca r4 (ttl=3): encontrado em n3 | mensagens=11 | nós envolvidos=6
```

A primeira busca percorre a rede e ensina o cache dos nós do caminho. A segunda, partindo de outro nó, é respondida por um nó que já conhece `r4` (3 mensagens). A terceira é respondida pela própria origem (0 mensagens). Depois do `clear`, a mesma busca de `n6` volta a custar 11 mensagens.

O mesmo vale para o passeio aleatório informado (use `--seed 42` para reproduzir):

```
python main.py configs/rede_pequena.json --seed 42
```

```
search n1 r4 10 informed_random_walk
search n6 r4 10 informed_random_walk
search n1 r4 10 informed_random_walk
clear
search n6 r4 10 informed_random_walk
quit
```

```
informed_random_walk | n1 busca r4 (ttl=10): encontrado em n3 | mensagens=8 | nós envolvidos=5
informed_random_walk | n6 busca r4 (ttl=10): encontrado em n3 | mensagens=0 | nós envolvidos=1
informed_random_walk | n1 busca r4 (ttl=10): encontrado em n3 | mensagens=0 | nós envolvidos=1
Caches esvaziados.
informed_random_walk | n6 busca r4 (ttl=10): encontrado em n3 | mensagens=6 | nós envolvidos=4
```

Aqui a segunda busca custa 0 mensagens porque `n6` estava no caminho percorrido pela primeira.

### 6. Entradas inválidas

Parâmetros inválidos na linha de comando (todos contra `configs/rede_pequena.json`):

| Parâmetros | Saída esperada | Código |
|---|---|---|
| `--node n99 --resource r4 --ttl 3 --algo flooding` | `Erro: Nó inexistente: 'n99'` | 1 |
| `--node n1 --resource r4 --ttl -1 --algo flooding` | `Erro: O TTL não pode ser negativo` | 1 |
| `--node n1 --resource r4 --ttl abc --algo flooding` | `main.py: error: argument --ttl: invalid int value: 'abc'` | 2 |
| `--node n1 --resource r4 --ttl 3 --algo xyz` | `main.py: error: argument --algo: invalid choice: 'xyz' (choose from ...)` | 2 |
| `--node n1 --resource r4` | `Para uma busca única, informe --node, --resource, --ttl e --algo juntos.` | 1 |
| (sem nenhum argumento) | `main.py: error: the following arguments are required: config` | 2 |

No modo interativo, erros não encerram o programa:

```
> search n99 r4 3 flooding
Erro: Nó inexistente: 'n99'
> search n1 r4 x flooding
Erro: o TTL deve ser um número inteiro
> search n1 r4 -2 flooding
Erro: O TTL não pode ser negativo
> search n1 r4
Comando inválido. Uso: search <node_id> <resource_id> <ttl> <algo>
```

### 7. Visualização e animação

Estes comandos abrem janelas gráficas. **Feche a janela** para o programa continuar.

Desenho da rede (a rede pequena mostra os recursos dentro de cada nó):

```
python main.py configs/rede_pequena.json --draw
python main.py configs/grid_5x10.json --draw
python main.py configs/ring_50.json --draw
```

Animação de uma busca por flooding:

```
python main.py configs/rede_pequena.json --node n1 --resource r4 --ttl 3 --algo flooding --animate
```

A animação tem um quadro por salto: a origem em azul, os nós que já receberam a requisição em amarelo, as requisições do passo atual como setas laranja, a resposta voltando como seta verde e o nó que respondeu em verde. O título mostra o salto atual e o total de mensagens até o momento, e o último quadro mostra o resultado da busca.

Animação no modo interativo, com cache (uma janela por busca):

```
python main.py configs/rede_pequena.json --animate
```

```
search n1 r4 3 informed_flooding
search n6 r4 3 informed_flooding
quit
```

A segunda animação é curta e termina com a indicação `respondido pelo cache de n1`.

Salvar a animação em GIF, sem abrir janela:

```
python main.py configs/grid_5x10.json --node n1 --resource r99 --ttl 8 --algo random_walk --seed 3 --gif busca.gif
```

```
Rede carregada: 50 nós.
random_walk | n1 busca r99 (ttl=8): NÃO encontrado | mensagens=8 | nós envolvidos=9
```

O arquivo `busca.gif` mostra o caminho percorrido pelo passeio aleatório.

### 8. Redes maiores

```
python main.py configs/grid_5x10.json --node n1 --resource r100 --ttl 25 --algo flooding
```

```
Rede carregada: 50 nós.
flooding | n1 busca r100 (ttl=25): encontrado em n50 | mensagens=133 | nós envolvidos=50
```

Aqui o recurso está no canto oposto da grade, e o flooding precisa alcançar todos os 50 nós. Com um TTL curto a busca falha:

```
python main.py configs/grid_5x10.json --node n1 --resource r100 --ttl 5 --algo flooding
```

```
Rede carregada: 50 nós.
flooding | n1 busca r100 (ttl=5): NÃO encontrado | mensagens=35 | nós envolvidos=20
```

Efeito do cache numa rede maior (modo interativo):

```
python main.py configs/grid_5x10.json
```

```
search n1 r100 25 informed_flooding
search n10 r100 25 informed_flooding
search n1 r100 25 informed_flooding
quit
```

```
informed_flooding | n1 busca r100 (ttl=25): encontrado em n50 | mensagens=133 | nós envolvidos=50
informed_flooding | n10 busca r100 (ttl=25): encontrado em n50 | mensagens=3 | nós envolvidos=3
informed_flooding | n1 busca r100 (ttl=25): encontrado em n50 | mensagens=0 | nós envolvidos=1
```

### 9. Testes comparativos e gráficos

```
python compare.py
python plot_results.py
```

O primeiro comando imprime a tabela de 60 linhas e grava `results/resultados.csv` e `results/resultados.md`. O segundo gera os três gráficos em `results/` (`grafico_mensagens.png`, `grafico_sucesso.png` e `grafico_custo_por_sucesso.png`). Para testar outras configurações, edite as constantes do topo do `compare.py` (`TOPOLOGIES`, `TTLS`, `NUM_SEARCHES`, `SEED`) e rode os dois comandos de novo.

## Metodologia dos testes comparativos

- 5 topologias × 3 valores de TTL (**5**, **25** e **100**) × 4 algoritmos = **60 combinações**.
- Para cada combinação, são executadas **200 buscas** com nó de origem e recurso sorteados. Todos os recursos buscados existem na rede, então toda falha é causada pelo TTL.
- A **mesma sequência de 200 buscas** é usada nos quatro algoritmos de uma topologia, para a comparação ser justa.
- Cada combinação começa com os **caches vazios**. Nas buscas informadas, o cache é preenchido ao longo das 200 buscas, e a média já inclui esse aprendizado.
- Seed fixa (42): os resultados são reproduzíveis.
- Métricas: **taxa de sucesso** (% de buscas que encontraram o recurso), **média de mensagens por busca** e **média de nós envolvidos por busca**. Nos gráficos há ainda o **custo por busca bem-sucedida**, que é a média de mensagens dividida pela taxa de sucesso.

## Resultados

### Gráficos

Cada gráfico tem um painel por valor de TTL. No eixo horizontal estão as topologias, e há uma barra por algoritmo (azul: inundação; laranja: passeio aleatório; tons claros: versões informadas).

**Média de mensagens por busca**

![Média de mensagens por busca](results/grafico_mensagens.png)

**Taxa de sucesso das buscas**

![Taxa de sucesso](results/grafico_sucesso.png)

**Custo por busca bem-sucedida** (média de mensagens ÷ taxa de sucesso). Esta métrica corrige uma distorção do primeiro gráfico: um algoritmo que desiste cedo gasta poucas mensagens por busca, mas isso não significa que seja eficiente.

![Custo por busca bem-sucedida](results/grafico_custo_por_sucesso.png)

### Tabelas completas

As 60 linhas abaixo estão também em `results/resultados.csv`.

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
- **Custo por busca bem-sucedida.** Com TTL 100, o `informed_flooding` é o mais barato em 4 das 5 topologias (27,7 mensagens no anel, 38,6 na grade, 31,4 em `random_50_deg4` e 72,5 em `random_100_deg4`). Na rede densa `random_50_deg8`, o `informed_random_walk` é o mais barato (42,2 contra 54,6 do `informed_flooding`).
- **Passeio aleatório puro raramente compensa.** Descontadas as buscas que falham, ele só custa menos que o flooding na rede densa `random_50_deg8` (57,9 contra 86,1 com TTL 25 e 77,5 contra 86,1 com TTL 100) e, por pouco, na grade com TTL 25 (60,6 contra 63,0). Nas demais, custa mais: com TTL 100, 49,2 contra 39,6 no anel e 134,0 contra 94,9 em `random_100_deg4`. Ou seja, parte da economia aparente do passeio aleatório no primeiro gráfico vem das buscas que ele abandona sem achar o recurso.
- **Flooding versus passeio aleatório informado.** O flooding custa mais mensagens por busca nas redes densas e grandes (94,9 em `random_100_deg4` com TTL 25), mas tem sucesso garantido dentro do alcance do TTL. O passeio aleatório informado com TTL 100 chega a custar menos (38,1 contra 50,1 em `random_50_deg4`, ou 40,3 contra 50,1 por busca bem-sucedida), porém com sucesso menor (94,5% contra 100%). A escolha é um compromisso entre tráfego e garantia de localização.
- **Ganho menor na rede de 100 nós.** A redução de mensagens da busca informada foi a menor em `random_100_deg4`. Uma explicação provável (não verificada com testes adicionais) é que essa rede tem 200 recursos para 200 buscas, então há menos repetição de recursos e o cache tem menos oportunidade de ser reaproveitado, enquanto nas redes de 50 nós os 100 recursos são buscados em média duas vezes cada.
- **Leitura das tabelas.** A média de mensagens mistura buscas com sucesso e sem sucesso, e por isso deve ser lida junto com a taxa de sucesso ou com o gráfico de custo por busca bem-sucedida.

## Decisões de implementação e limitações

- A rede é **estática**: não há entrada ou saída de nós durante a execução, então o cache nunca precisa ser invalidado.
- Na busca informada, o cache só é atualizado quando uma busca tem sucesso.
- Se mais de um nó responder no mesmo salto do flooding, apenas a resposta do primeiro é contada (simplificação).
- As mensagens são **simuladas** em memória: não há comunicação real por rede entre processos.
- O campo `positions` do JSON é opcional e serve só para o desenho. Redes sem ele são desenhadas com um layout automático (`spring_layout`, seed fixa), que pode não refletir a estrutura da rede (por exemplo, uma grade fica deformada).