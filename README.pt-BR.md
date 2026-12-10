# El Farol Bar — modelo baseado em agentes

> O problema do bar El Farol (Arthur, 1994) simulado com o [EcoSimpy](https://pypi.org/project/EcoSimpy/)

[English](README.md) | **Português**

[![EcoSimpy no PyPI](https://img.shields.io/pypi/v/EcoSimpy?label=EcoSimpy&color=blue)](https://pypi.org/project/EcoSimpy/)
[![EcoSimpy testado](https://img.shields.io/badge/EcoSimpy%20testado-0.1.1-blue)](https://pypi.org/project/EcoSimpy/0.1.1/)
[![Python](https://img.shields.io/pypi/pyversions/EcoSimpy?label=python)](https://pypi.org/project/EcoSimpy/)
[![Licença](https://img.shields.io/github/license/gECo-lab/el_farol)](LICENSE)
[![Último commit](https://img.shields.io/github/last-commit/gECo-lab/el_farol)](https://github.com/gECo-lab/el_farol/commits/main)
![Status](https://img.shields.io/badge/status-alpha-orange)
![Modelo](https://img.shields.io/badge/modelo-ABM-8a2be2)
[![Jupyter](https://img.shields.io/badge/Jupyter-notebook-F37626?logo=jupyter&logoColor=white)](el_farol_bar.ipynb)

Toda quinta-feira, uma população de agentes decide se vai ou não ao bar El Farol.
O bar só é agradável se não estiver cheio demais, mas ninguém sabe quantos vão
aparecer: cada agente precisa **prever** a frequência a partir do que observou
nas semanas anteriores. Se todos usassem a mesma previsão, todos errariam
juntos. Por isso não existe uma previsão "racional" comum, e os agentes
precisam raciocinar de forma **indutiva**, com racionalidade limitada
(Arthur, 1994).

Este repositório implementa o problema como um modelo baseado em agentes (ABM)
no simulador **EcoSimpy**. Ele combina os preditores do artigo original com
oito tipos de jogadores de comportamento diferente: gostar do bar cheio, seguir
tendência, apostar na reversão, guardar rancor, ter medo de ficar de fora,
entre outros.

---

## Conteúdo

- [O modelo](#o-modelo)
- [Agentes: jogadores e estratégias](#agentes-jogadores-e-estratégias)
- [Instalação](#instalação)
- [Como executar](#como-executar)
- [Configuração](#configuração)
- [Resultados e análise](#resultados-e-análise)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como citar](#como-citar)
- [Referências](#referências)
- [Licença](#licença)

---

## O modelo

A simulação tem um **espaço**, o jogo `EFBGame` ([spaces/game.py](spaces/game.py)),
e vários tipos de **agentes** (`Player`, em [agents/agents.py](agents/agents.py)).
A cada *step* (uma "semana"):

1. cada agente avalia a jogada da semana anterior (*payoff* de +1 ou −1),
   atualiza o *fitness* dos seus preditores e escolhe a nova jogada,
   `GOING` ou `NOT GOING`;
2. o espaço recolhe as jogadas e conta quantos agentes foram ao bar
   (`bar_occupancy`) e a fração da capacidade ocupada (`bar_utilization`);
3. o espaço informa a frequência a todos os agentes, que a guardam na memória.

Parâmetros do espaço, definidos por cenário:

| Parâmetro | Significado |
| --- | --- |
| `bar_capacity` | capacidade do bar (número máximo de pessoas) |
| `comfort_limit` | frequência máxima com que o bar ainda é agradável |

### Preditores e fitness

Os preditores vêm do artigo de Arthur (1994) e estão em
[agents/el_farol_bar_prediction_model.py](agents/el_farol_bar_prediction_model.py):

| Preditor | Previsão da frequência da próxima semana |
| --- | --- |
| `st_same_lw` | a mesma da semana passada |
| `st_round_avg_4w` | média (arredondada) das últimas 4 semanas |
| `st_trend_8w` | "tendência" das últimas semanas (no código atual, média das últimas 7 observações) |
| `st_same_2w` | a mesma de 2 semanas atrás (detector de ciclo de 2 períodos) |
| `st_same_5w` | a mesma de 5 semanas atrás (detector de ciclo de 5 períodos) |
| `st_mirror_50_lw` | espelho da semana passada (implementado, mas desativado) |

O fitness de cada preditor segue Rand e Stonedahl (2007). Ele mede o erro
absoluto acumulado das previsões numa janela móvel das últimas *L* = 10 semanas
(`memory_recall`):

$$
f(S,t) = \frac{1}{1 + \sum_{i=t-L}^{t-1} \left| p(S,i) - a(i) \right|}
$$

Aqui, *p(S,i)* é a previsão do preditor *S* na semana *i*, e *a(i)* é a
frequência observada nessa semana. Erro zero dá fitness máximo (1). A cada
semana, o agente usa a previsão do preditor de **maior fitness**.

---

## Agentes: jogadores e estratégias

Cada jogador é uma subclasse de `Player` ([agents/agents.py](agents/agents.py))
associada a uma estratégia ([agents/el_farol_bar_action_set.py](agents/el_farol_bar_action_set.py)).
A estratégia define **quais preditores** o agente usa, **a regra de decisão**
(ir ou não ir, dada a previsão) e **o payoff**, isto é, quando a decisão é
considerada um acerto (+1) ou um erro (−1).

| Jogador | Estratégia | Preditor(es) | Vai ao bar quando… | Acerta (+1) quando… |
| --- | --- | --- | --- | --- |
| `RandomPlayer` | `RandomPlay` | nenhum | probabilidade de 50% | — (referência aleatória) |
| `LikeCrowdedPlayer` | `LikeCrowded` | preditores de Arthur (o de maior fitness) | previsão ≥ 60% da capacidade | vai e o bar está cheio (≥ 60%), ou fica e o bar está vazio |
| `LikeSixtyPercentPlayer` | `LikeSixtyPercent` | preditores de Arthur (o de maior fitness) | previsão ≤ 60% da capacidade | vai e o bar está até 60%, ou fica e o bar passa de 60% |
| `MeanPlayer` | `MeanStrategy` | média de toda a memória | previsão ≤ `comfort_limit` | vai e o bar está confortável, ou fica e está lotado |
| `TrendPlayer` | `TrendStrategy` | f(t−1) + [f(t−1) − f(t−2)], limitada a [0, capacidade] | previsão ≥ última frequência (tendência não é de queda) | vai e a frequência não cai, ou fica e ela cai |
| `ContrarianPlayer` | `ContrarianStrategy` | reversão: f(t−1) − 20 se f(t−1) > `comfort_limit`, senão f(t−1) + 20 | previsão ≤ `comfort_limit` | vai e o bar está confortável, ou fica e está lotado |
| `GrudgerPlayer` | `GrudgerStrategy` | média de toda a memória | previsão ≤ `comfort_limit`, exceto durante o "castigo" | vai e o bar está confortável, ou fica e está lotado |
| `FOMOPlayer` | `FOMOStrategy` | média de toda a memória | previsão ≤ `comfort_limit`, ou sempre, depois de se arrepender | vai e o bar está confortável, ou fica e está lotado |
| `ReactivePlayer` | `ReactiveStrategy` | não usa a previsão (`st_reactive_lw` é só registrado) | repete a jogada se acertou, troca se errou | vai e o bar está confortável, ou fica e está lotado |

Em resumo, por comportamento:

- **Aleatório** (`RandomPlayer`): joga uma moeda. Serve de linha de base.
- **Gosta de bar cheio** (`LikeCrowdedPlayer`): o inverso do problema
  clássico. Prefere ir quando espera o bar com pelo menos 60% da capacidade.
- **Clássico de Arthur** (`LikeSixtyPercentPlayer`): o agente do artigo
  original. Vai se espera o bar com até 60% da capacidade, escolhendo entre os
  preditores pelo desempenho recente.
- **Média** (`MeanPlayer`): prevê pela média de tudo o que já observou.
- **Seguidor de tendência** (`TrendPlayer`): extrapola a variação das duas
  últimas semanas e vai enquanto a frequência não estiver caindo.
- **Anti-manada** (`ContrarianPlayer`): acredita que a frequência reverte
  (cai depois de uma semana lotada e sobe depois de uma vazia) e decide com
  base nessa reversão.
- **Rancoroso** (`GrudgerPlayer`): usa a média, mas depois de **3 semanas
  lotadas seguidas** perde a paciência e fica **3 semanas** sem ir.
- **FOMO** (*fear of missing out*, `FOMOPlayer`): usa a média, mas se ficou em
  casa e o bar estava confortável, vai **por impulso** na semana seguinte, sem
  olhar a previsão.
- **Reativo** (`ReactivePlayer`): *win-stay, lose-shift*. Repete o que deu
  certo e troca o que deu errado. A primeira jogada é aleatória.

A cada novo *run* (com `reset_each_run: true`), os agentes e o espaço voltam ao
estado inicial: memória com uma frequência aleatória, preditores com histórico
novo e fitness inicial aleatório.

---

## Instalação

Requer **Python ≥ 3.13**.

```bash
git clone https://github.com/gECo-lab/el_farol.git
cd el_farol

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install EcoSimpy jupyter
```

O EcoSimpy já instala `numpy`, `pandas`, `matplotlib`, `seaborn` e `pyarrow`,
usados na simulação e na análise.

Depois, **ajuste os caminhos em [config.json](config.json)** para a pasta onde
você clonou o repositório. Os caminhos são absolutos e devem terminar em `/`:

```json
{
  "paths": {
    "app":       "/caminho/para/el_farol",
    "runs":      "/caminho/para/el_farol/runs/",
    "results":   "/caminho/para/el_farol/results/",
    "analisys":  "/caminho/para/el_farol/analisys/",
    "models":    "/caminho/para/el_farol/models/",
    "scenarios": "/caminho/para/el_farol/scenarios/"
  }
}
```

---

## Como executar

### Pela linha de comando

```bash
# modelo e cenário padrão (models/model.json + scenarios/scenarios.json)
python run_model.py

# todos os tipos de jogador
python run_model.py --model model_all.json --scenarios scenarios_all.json

# todos, exceto o aleatório
python run_model.py --model model_no_random.json --scenarios scenarios_no_random.json

# mantém os resultados anteriores em runs/ (por padrão eles são apagados)
python run_model.py --keep-runs
```

Ao final, `run_model.py` lista os arquivos gerados e mostra, para cada tipo de
agente, a fração de decisões `GOING` e a distribuição dos preditores escolhidos.

### Pelo notebook

Abra [el_farol_bar.ipynb](el_farol_bar.ipynb) para executar a simulação e
explorar os resultados: leitura dos dados, análise exploratória, evolução dos
payoffs e das previsões e frequência por tipo de agente.

```bash
jupyter lab el_farol_bar.ipynb
```

---

## Configuração

Um experimento é a combinação de um **modelo** (quais agentes e quantos) com um
**cenário** (parâmetros do espaço, número de runs e de steps). Os dois são
arquivos JSON lidos pelo EcoSimpy.

| Modelo (`models/`) | Agentes | Cenário (`scenarios/`) | `comfort_limit` / `bar_capacity` |
| --- | --- | --- | --- |
| `model.json` | 100 × `LikeCrowded`, `LikeSixtyPercent`, `Mean` (300) | `scenarios.json` | 50 / 180 |
| `model_all.json` | 30 × cada um dos 9 tipos (270) | `scenarios_all.json` | 100 / 180 |
| `model_no_random.json` | 30 × cada tipo, exceto `Random` (240) | `scenarios_no_random.json` | 100 / 180 |

Todos os cenários têm **5 runs de 100 steps**, com reinício do estado a cada
run. Para mudar o experimento, edite `no_of_agents` no modelo, ou
`no_of_runs`, `no_of_steps`, `comfort_limit` e `bar_capacity` no cenário.

---

## Resultados e análise

O EcoSimpy grava um arquivo **parquet** por *observer* em `runs/`:

```text
runs/<simulação>_<observer>_obs1_<AAAA-MM-DDTHH_MM>.parquet
```

| Observer | Variáveis observadas |
| --- | --- |
| cada tipo de jogador | `strategy_name`, `my_play`, `selected_predictor`, `predictor_fitness`, `predictor_prediction` |
| `EFBGame` (espaço)¹ | `bar_capacity`, `comfort_limit`, `bar_occupancy`, `bar_utilization`, `payoffs` |

¹ Requer `"has_observer": true` no espaço, como em `model_all.json` e
`model_no_random.json`.

Os scripts em [analisys/](analisys/) geram os gráficos em `results/` a partir
da simulação mais recente:

```bash
python analisys/plot_frequency_by_agent.py   # frequência no bar por tipo de agente
python analisys/plot_space.py                # ocupação x capacidade do bar
```

| Arquivo | Conteúdo |
| --- | --- |
| `freq_por_tipo_por_step.png` | agentes de cada tipo indo ao bar, por step (média entre runs e faixa mín–máx) |
| `freq_total_por_step.png` | frequência total no bar, com o limite de conforto |
| `freq_media_por_tipo.png` | fração média de decisões `GOING` por tipo de agente |
| `bar_ocupacao_capacidade.png` | ocupação e utilização do bar, com a capacidade e o limite de conforto |

Os arquivos de `runs/` e `results/` não são versionados (veja o
[.gitignore](.gitignore)). Rode a simulação para gerá-los.

---

## Estrutura do repositório

```text
el_farol/
├── agents/
│   ├── agents.py                        # jogadores (Player e subclasses)
│   ├── el_farol_bar_action_set.py       # estratégias: decisão e payoff
│   └── el_farol_bar_prediction_model.py # preditores de Arthur e função de fitness
├── spaces/
│   └── game.py                          # espaço EFBGame: frequência, ocupação e utilização
├── models/                              # definições do modelo (agentes e quantidades)
├── scenarios/                           # cenários (runs, steps, capacidade, conforto)
├── analisys/                            # scripts de gráficos
├── runs/                                # saída da simulação (.parquet)
├── results/                             # gráficos gerados (.png)
├── config.json                          # caminhos usados pelo EcoSimpy
├── run_model.py                         # execução pela linha de comando
└── el_farol_bar.ipynb                   # execução e análise no Jupyter
```

---

## Como citar

Se usar este modelo, cite o artigo original do problema e o simulador:

```bibtex
@article{Arthur1994,
  author  = {Arthur, W. Brian},
  title   = {Inductive Reasoning and Bounded Rationality (The El Farol Bar Problem)},
  journal = {The American Economic Review},
  volume  = {84},
  number  = {2},
  pages   = {406--411},
  year    = {1994}
}

@software{EcoSimpy,
  author  = {Rivero, Sergio},
  title   = {{EcoSimpy}: ABM engine for economic simulation in Python},
  version = {0.1.1},
  year    = {2026},
  url     = {https://github.com/sergiolmrivero/EcoSimpy}
}
```

---

## Referências

- Arthur, W. B. (1994). Inductive Reasoning and Bounded Rationality (The El
  Farol Bar Problem). *The American Economic Review*, 84(2), 406–411.
- Rand, W., & Stonedahl, F. (2007). *The El Farol Bar Problem and
  Computational Effort: Why People Fail to Use Bars Efficiently*.
  Northwestern University, Evanston, IL.
- EcoSimpy: [github.com/sergiolmrivero/EcoSimpy](https://github.com/sergiolmrivero/EcoSimpy)
  · [pypi.org/project/EcoSimpy](https://pypi.org/project/EcoSimpy/)

---

## Licença

Distribuído sob a **GNU Affero General Public License v3.0**. Veja o arquivo
[LICENSE](LICENSE).
