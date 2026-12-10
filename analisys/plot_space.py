#!/usr/bin/env python
# -*- coding: utf-8 -*-
""" Gráficos do espaço EFBGame: ocupação (bar_occupancy) x capacidade (bar_capacity)

Uso:
    python analisys/plot_space.py              # usa a simulação mais recente com observer do espaço
    python analisys/plot_space.py 2026-12-10T09_55

Requer "has_observer": true no espaço em models/*.json.

Gera em results/:
    bar_ocupacao_capacidade.png  - ocupação por step (média entre runs + faixa mín–máx),
                                   com a capacidade e o limite de conforto como referência,
                                   e a utilização (ocupação / capacidade) no painel de baixo
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

APP_DIR = Path(__file__).resolve().parent.parent
RUNS = APP_DIR / "runs"
RESULTS = APP_DIR / "results"
SPACE = "EFBGame"

SERIES = "#257de0"
CAPACITY = "#191919"
REFERENCE = "#ec4647"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e5e5e5"

plt.rcParams.update({
    "font.size": 10,
    "text.color": TEXT,
    "axes.labelcolor": TEXT_2,
    "axes.edgecolor": GRID,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
})


def load(stamp=None):
    """ Lê o parquet do observer do espaço (o mais recente, se stamp for None) """
    files = sorted(RUNS.glob(f"*_{SPACE}_obs1_*.parquet"))
    if stamp is not None:
        files = [f for f in files if f.stem.endswith(stamp)]
    if not files:
        sys.exit(f"Nenhum parquet do espaço {SPACE} em runs/ "
                 "(ative \"has_observer\": true no espaço do model.json)")
    f = max(files, key=lambda f: f.stem.rsplit("_obs1_", 1)[-1])
    return pd.read_parquet(f), f.stem.rsplit("_obs1_", 1)[-1]


def band(ax, series, color):
    """ Linha da média entre runs + faixa mín–máx entre runs """
    stats = series.groupby("step").agg(["mean", "min", "max"])
    ax.fill_between(stats.index, stats["min"], stats["max"], color=color, alpha=0.18, linewidth=0)
    ax.plot(stats.index, stats["mean"], color=color, linewidth=2)
    return stats


def reference(ax, y, label, color, x, below=False):
    ax.axhline(y, color=color, linewidth=1.5, linestyle="--")
    ax.annotate(label, xy=(x, y), xytext=(0, -4 if below else 4), textcoords="offset points",
                ha="right", va="top" if below else "bottom", color=TEXT_2, fontsize=9)


def plot_occupancy_capacity(df, stamp):
    df = df.set_index(["run", "step"])
    capacity = df["bar_capacity"].iloc[0]
    comfort = df["comfort_limit"].iloc[0]
    last = df.index.get_level_values("step").max()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})

    # ocupação x capacidade
    stats = band(ax1, df["bar_occupancy"], SERIES)
    if df["bar_capacity"].nunique() == 1:
        reference(ax1, capacity, f"capacidade = {capacity:.0f}", CAPACITY, last)
    else:  # capacidade variável: plota a série
        band(ax1, df["bar_capacity"], CAPACITY)
    reference(ax1, comfort, f"limite de conforto = {comfort:.0f}", REFERENCE, last, below=True)
    ax1.annotate(f"ocupação média = {df['bar_occupancy'].mean():.1f}",
                 xy=(stats.index[0], stats["mean"].iloc[0]), xytext=(4, 8),
                 textcoords="offset points", color=SERIES, fontsize=9)
    ax1.set_ylim(0, df["bar_capacity"].max() * 1.08)
    ax1.set_ylabel("pessoas no bar")
    ax1.set_title("Ocupação do bar x capacidade — média entre runs (linha) e mín–máx (faixa)",
                  loc="left", fontsize=12)

    # utilização = ocupação / capacidade
    band(ax2, df["bar_utilization"], SERIES)
    reference(ax2, 1.0, "100% da capacidade", CAPACITY, last)
    reference(ax2, comfort / capacity, f"limite de conforto ({comfort / capacity:.0%})", REFERENCE, last, below=True)
    ax2.set_ylim(0, 1.12)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax2.set_ylabel("utilização")
    ax2.set_xlabel("step")

    fig.text(0.01, 0.005, f"Simulação {stamp} · {df.index.get_level_values('run').nunique()} runs",
             color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.015, 1, 1))
    out = RESULTS / "bar_ocupacao_capacidade.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main():
    df, stamp = load(sys.argv[1] if len(sys.argv) > 1 else None)
    RESULTS.mkdir(exist_ok=True)
    print(plot_occupancy_capacity(df, stamp))


if __name__ == "__main__":
    main()
