# El Farol Bar — an agent-based model

> The El Farol bar problem (Arthur, 1994) simulated with [EcoSimpy](https://pypi.org/project/EcoSimpy/)

**English** | [Português](README.pt-BR.md)

[![EcoSimpy on PyPI](https://img.shields.io/pypi/v/EcoSimpy?label=EcoSimpy&color=blue)](https://pypi.org/project/EcoSimpy/)
[![EcoSimpy tested](https://img.shields.io/badge/EcoSimpy%20tested-0.1.1-blue)](https://pypi.org/project/EcoSimpy/0.1.1/)
[![Python](https://img.shields.io/pypi/pyversions/EcoSimpy?label=python)](https://pypi.org/project/EcoSimpy/)
[![License](https://img.shields.io/github/license/gECo-lab/el_farol)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/gECo-lab/el_farol)](https://github.com/gECo-lab/el_farol/commits/main)
![Status](https://img.shields.io/badge/status-alpha-orange)
![Model](https://img.shields.io/badge/model-ABM-8a2be2)
[![Jupyter](https://img.shields.io/badge/Jupyter-notebook-F37626?logo=jupyter&logoColor=white)](el_farol_bar.ipynb)

Every Thursday, a population of agents decides whether to go to the El Farol
bar. The bar is only enjoyable if it is not too crowded, but nobody knows how
many people will show up: each agent has to **predict** attendance from what it
observed in previous weeks. If everyone used the same forecast, everyone would
be wrong together. There is therefore no common "rational" forecast, and agents
must reason **inductively**, under bounded rationality (Arthur, 1994).

This repository implements the problem as an agent-based model (ABM) on the
**EcoSimpy** simulator. It combines the predictors from the original paper with
eight player types that behave differently: liking a crowded bar, following
trends, betting on reversals, holding grudges, fearing missing out, and more.

---

## Contents

- [The model](#the-model)
- [Agents: players and strategies](#agents-players-and-strategies)
- [Installation](#installation)
- [Running](#running)
- [Configuration](#configuration)
- [Results and analysis](#results-and-analysis)
- [Repository structure](#repository-structure)
- [How to cite](#how-to-cite)
- [References](#references)
- [License](#license)

---

## The model

The simulation has one **space**, the `EFBGame` game
([spaces/game.py](spaces/game.py)), and several **agent** types (`Player`, in
[agents/agents.py](agents/agents.py)). At each *step* (one "week"):

1. each agent scores its previous move (a *payoff* of +1 or −1), updates the
   *fitness* of its predictors and chooses its new move, `GOING` or
   `NOT GOING`;
2. the space collects the moves and counts how many agents went to the bar
   (`bar_occupancy`) and the share of capacity used (`bar_utilization`);
3. the space reports the attendance to every agent, which stores it in memory.

Space parameters, set per scenario:

| Parameter | Meaning |
| --- | --- |
| `bar_capacity` | bar capacity (maximum number of people) |
| `comfort_limit` | highest attendance at which the bar is still enjoyable |

### Predictors and fitness

The predictors come from Arthur's (1994) paper and live in
[agents/el_farol_bar_prediction_model.py](agents/el_farol_bar_prediction_model.py):

| Predictor | Forecast of next week's attendance |
| --- | --- |
| `st_same_lw` | same as last week |
| `st_round_avg_4w` | (rounded) average of the last 4 weeks |
| `st_trend_8w` | "trend" over recent weeks (in the current code, the mean of the last 7 observations) |
| `st_same_2w` | same as 2 weeks ago (2-period cycle detector) |
| `st_same_5w` | same as 5 weeks ago (5-period cycle detector) |
| `st_mirror_50_lw` | mirror image of last week (implemented, but disabled) |

Predictor fitness follows Rand and Stonedahl (2007). It measures the
accumulated absolute forecast error over a moving window of the last *L* = 10
weeks (`memory_recall`):

$$
f(S,t) = \frac{1}{1 + \sum_{i=t-L}^{t-1} \left| p(S,i) - a(i) \right|}
$$

Here *p(S,i)* is predictor *S*'s forecast for week *i*, and *a(i)* is the
attendance observed that week. Zero error gives the maximum fitness (1). Each
week, the agent uses the forecast of its **fittest** predictor.

---

## Agents: players and strategies

Each player is a subclass of `Player` ([agents/agents.py](agents/agents.py))
paired with a strategy
([agents/el_farol_bar_action_set.py](agents/el_farol_bar_action_set.py)). The
strategy sets **which predictors** the agent uses, **the decision rule** (go or
stay, given the forecast) and **the payoff**, that is, when a decision counts as
a hit (+1) or a miss (−1).

| Player | Strategy | Predictor(s) | Goes to the bar when… | Scores +1 when… |
| --- | --- | --- | --- | --- |
| `RandomPlayer` | `RandomPlay` | none | 50% probability | — (random baseline) |
| `LikeCrowdedPlayer` | `LikeCrowded` | Arthur's predictors (the fittest one) | forecast ≥ 60% of capacity | it goes and the bar is full (≥ 60%), or stays and the bar is empty |
| `LikeSixtyPercentPlayer` | `LikeSixtyPercent` | Arthur's predictors (the fittest one) | forecast ≤ 60% of capacity | it goes and the bar is at most 60% full, or stays and the bar is above 60% |
| `MeanPlayer` | `MeanStrategy` | mean of the whole memory | forecast ≤ `comfort_limit` | it goes and the bar is comfortable, or stays and the bar is crowded |
| `TrendPlayer` | `TrendStrategy` | f(t−1) + [f(t−1) − f(t−2)], bounded to [0, capacity] | forecast ≥ last attendance (trend is not falling) | it goes and attendance does not fall, or stays and attendance falls |
| `ContrarianPlayer` | `ContrarianStrategy` | reversal: f(t−1) − 20 if f(t−1) > `comfort_limit`, else f(t−1) + 20 | forecast ≤ `comfort_limit` | it goes and the bar is comfortable, or stays and the bar is crowded |
| `GrudgerPlayer` | `GrudgerStrategy` | mean of the whole memory | forecast ≤ `comfort_limit`, except while "sulking" | it goes and the bar is comfortable, or stays and the bar is crowded |
| `FOMOPlayer` | `FOMOStrategy` | mean of the whole memory | forecast ≤ `comfort_limit`, or always right after a regret | it goes and the bar is comfortable, or stays and the bar is crowded |
| `ReactivePlayer` | `ReactiveStrategy` | does not use the forecast (`st_reactive_lw` is only recorded) | repeats its move after a hit, switches after a miss | it goes and the bar is comfortable, or stays and the bar is crowded |

In short, by behavior:

- **Random** (`RandomPlayer`): flips a coin. It serves as a baseline.
- **Likes it crowded** (`LikeCrowdedPlayer`): the reverse of the classic
  problem. It prefers to go when it expects the bar to be at least 60% full.
- **Arthur's classic** (`LikeSixtyPercentPlayer`): the agent of the original
  paper. It goes if it expects the bar to be at most 60% full, picking among
  its predictors by recent performance.
- **Mean** (`MeanPlayer`): forecasts with the mean of everything it has seen.
- **Trend follower** (`TrendPlayer`): extrapolates the change over the last two
  weeks and goes as long as attendance is not falling.
- **Contrarian** (`ContrarianPlayer`): believes attendance reverts (it drops
  after a crowded week and rises after an empty one) and decides on that
  reversal.
- **Grudger** (`GrudgerPlayer`): uses the mean, but after **3 crowded weeks in
  a row** it loses patience and stays home for **3 weeks**.
- **FOMO** (*fear of missing out*, `FOMOPlayer`): uses the mean, but if it
  stayed home and the bar was comfortable, it goes **on impulse** the next
  week, ignoring the forecast.
- **Reactive** (`ReactivePlayer`): *win-stay, lose-shift*. It repeats what
  worked and switches what did not. Its first move is random.

At the start of each new *run* (with `reset_each_run: true`), agents and the
space return to their initial state: memory holding one random attendance,
predictors with a fresh history and a random initial fitness.

---

## Installation

Requires **Python ≥ 3.13**.

```bash
git clone https://github.com/gECo-lab/el_farol.git
cd el_farol

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install EcoSimpy jupyter
```

EcoSimpy already installs `numpy`, `pandas`, `matplotlib`, `seaborn` and
`pyarrow`, which the simulation and the analysis use.

Then **set the paths in [config.json](config.json)** to the folder where you
cloned the repository. Paths are absolute and must end with `/`:

```json
{
  "paths": {
    "app":       "/path/to/el_farol",
    "runs":      "/path/to/el_farol/runs/",
    "results":   "/path/to/el_farol/results/",
    "analisys":  "/path/to/el_farol/analisys/",
    "models":    "/path/to/el_farol/models/",
    "scenarios": "/path/to/el_farol/scenarios/"
  }
}
```

---

## Running

### From the command line

```bash
# default model and scenario (models/model.json + scenarios/scenarios.json)
python run_model.py

# every player type
python run_model.py --model model_all.json --scenarios scenarios_all.json

# every player type except the random one
python run_model.py --model model_no_random.json --scenarios scenarios_no_random.json

# keep previous results in runs/ (by default they are deleted)
python run_model.py --keep-runs
```

When it finishes, `run_model.py` lists the files it wrote and shows, for each
agent type, the share of `GOING` decisions and the distribution of the chosen
predictors.

### From the notebook

Open [el_farol_bar.ipynb](el_farol_bar.ipynb) to run the simulation and
explore the results: data loading, exploratory analysis, payoff and forecast
dynamics, and attendance by agent type.

```bash
jupyter lab el_farol_bar.ipynb
```

---

## Configuration

An experiment pairs a **model** (which agents, and how many) with a
**scenario** (space parameters, number of runs and steps). Both are JSON files
read by EcoSimpy.

| Model (`models/`) | Agents | Scenario (`scenarios/`) | `comfort_limit` / `bar_capacity` |
| --- | --- | --- | --- |
| `model.json` | 100 × `LikeCrowded`, `LikeSixtyPercent`, `Mean` (300) | `scenarios.json` | 50 / 180 |
| `model_all.json` | 30 × each of the 9 types (270) | `scenarios_all.json` | 100 / 180 |
| `model_no_random.json` | 30 × each type except `Random` (240) | `scenarios_no_random.json` | 100 / 180 |

Every scenario has **5 runs of 100 steps**, with state reset at each run. To
change the experiment, edit `no_of_agents` in the model, or `no_of_runs`,
`no_of_steps`, `comfort_limit` and `bar_capacity` in the scenario.

---

## Results and analysis

EcoSimpy writes one **parquet** file per *observer* to `runs/`:

```text
runs/<simulation>_<observer>_obs1_<YYYY-MM-DDTHH_MM>.parquet
```

| Observer | Observed variables |
| --- | --- |
| each player type | `strategy_name`, `my_play`, `selected_predictor`, `predictor_fitness`, `predictor_prediction` |
| `EFBGame` (space)¹ | `bar_capacity`, `comfort_limit`, `bar_occupancy`, `bar_utilization`, `payoffs` |

¹ Requires `"has_observer": true` on the space, as in `model_all.json` and
`model_no_random.json`.

The scripts in [analisys/](analisys/) draw the charts into `results/` from the
most recent simulation:

```bash
python analisys/plot_frequency_by_agent.py   # bar attendance by agent type
python analisys/plot_space.py                # bar occupancy vs. capacity
```

| File | Content |
| --- | --- |
| `freq_por_tipo_por_step.png` | agents of each type going to the bar, per step (mean across runs and min–max band) |
| `freq_total_por_step.png` | total bar attendance, with the comfort limit |
| `freq_media_por_tipo.png` | average share of `GOING` decisions by agent type |
| `bar_ocupacao_capacidade.png` | bar occupancy and utilization, with capacity and comfort limit |

Files in `runs/` and `results/` are not under version control (see
[.gitignore](.gitignore)). Run the simulation to generate them.

---

## Repository structure

```text
el_farol/
├── agents/
│   ├── agents.py                        # players (Player and subclasses)
│   ├── el_farol_bar_action_set.py       # strategies: decision rule and payoff
│   └── el_farol_bar_prediction_model.py # Arthur's predictors and fitness function
├── spaces/
│   └── game.py                          # EFBGame space: attendance, occupancy, utilization
├── models/                              # model definitions (agents and counts)
├── scenarios/                           # scenarios (runs, steps, capacity, comfort)
├── analisys/                            # charting scripts
├── runs/                                # simulation output (.parquet)
├── results/                             # generated charts (.png)
├── config.json                          # paths used by EcoSimpy
├── run_model.py                         # command-line runner
└── el_farol_bar.ipynb                   # run and analyze in Jupyter
```

---

## How to cite

If you use this model, please cite the original paper and the simulator:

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

## References

- Arthur, W. B. (1994). Inductive Reasoning and Bounded Rationality (The El
  Farol Bar Problem). *The American Economic Review*, 84(2), 406–411.
- Rand, W., & Stonedahl, F. (2007). *The El Farol Bar Problem and
  Computational Effort: Why People Fail to Use Bars Efficiently*.
  Northwestern University, Evanston, IL.
- EcoSimpy: [github.com/sergiolmrivero/EcoSimpy](https://github.com/sergiolmrivero/EcoSimpy)
  · [pypi.org/project/EcoSimpy](https://pypi.org/project/EcoSimpy/)

---

## License

Distributed under the **GNU Affero General Public License v3.0**. See
[LICENSE](LICENSE).
