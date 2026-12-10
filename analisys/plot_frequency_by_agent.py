#!/usr/bin/env python
# -*- coding: utf-8 -*-
""" Gráficos da frequência no bar por tipo de agente

Uso:
    python analisys/plot_frequency_by_agent.py              # usa a simulação mais recente em runs/
    python analisys/plot_frequency_by_agent.py 2026-12-10T09_42

Gera em results/:
    freq_por_tipo_por_step.png   - nº de agentes de cada tipo indo ao bar, por step (small multiples)
    freq_total_por_step.png      - frequência total no bar, por step, com o limite de conforto
    freq_media_por_tipo.png      - fração média de GOING por tipo de agente
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

APP_DIR = Path(__file__).resolve().parent.parent
RUNS = APP_DIR / "runs"
RESULTS = APP_DIR / "results"

# paleta de referência (modo claro)
SERIES = "#257de0"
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
    """ Lê os parquets de uma simulação (a mais recente, se stamp for None) """
    files = sorted(f for f in RUNS.glob("*.parquet") if "_EFBGame_obs1_" not in f.name)
    if not files:
        sys.exit("Nenhum arquivo .parquet em runs/")
    if stamp is None:
        stamp = max(f.stem.rsplit("_obs1_", 1)[-1] for f in files)
    files = [f for f in files if f.stem.endswith(stamp)]
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df["going"] = df["my_play"] == "GOING"
    # tipo de agente: nome da classe sem o sufixo "Player" (ex.: TrendPlayer -> Trend)
    df["tipo"] = df["strategy_name"].str.replace(r"Player$", "", regex=True)
    return df, stamp


def comfort_limit():
    """ Limite de conforto do cenário (para a linha de referência) """
    for name in ("scenarios_all.json", "scenarios.json"):
        path = APP_DIR / "scenarios" / name
        if path.exists():
            sc = json.load(open(path))["scenarios"]
            first = next(iter(sc.values()))
            return first["spaces_init"]["EFBGame"]["comfort_limit"]["var_value"]
    return None


def band(ax, per_step, color):
    """ Linha da média entre runs + faixa mín–máx entre runs """
    stats = per_step.groupby("step").agg(["mean", "min", "max"])
    ax.fill_between(stats.index, stats["min"], stats["max"], color=color, alpha=0.18, linewidth=0)
    ax.plot(stats.index, stats["mean"], color=color, linewidth=2)
    return stats


def plot_small_multiples(df, stamp):
    counts = df.groupby(["tipo", "run", "step"])["going"].sum()
    n_agents = df.groupby("tipo")["agent_name"].nunique()
    order = df.groupby("tipo")["going"].mean().sort_values(ascending=False).index

    ncols = 3
    nrows = -(-len(order) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 3 * nrows), sharex=True, sharey=True)
    ymax = n_agents.max()
    for ax, tipo in zip(axes.flat, order):
        band(ax, counts.loc[tipo].rename("going"), SERIES)
        ax.set_title(f"{tipo}  ({df.loc[df.tipo == tipo, 'going'].mean():.0%} GOING)",
                     loc="left", fontsize=11, color=TEXT)
        ax.set_ylim(0, ymax * 1.05)
    for ax in axes.flat[len(order):]:
        ax.set_visible(False)
    for ax in axes[-1]:
        ax.set_xlabel("step")
    for ax in axes[:, 0]:
        ax.set_ylabel(f"agentes indo (de {ymax})")
    fig.suptitle("Frequência no bar por tipo de agente — média entre runs (linha) e mín–máx (faixa)",
                 x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.005, f"Simulação {stamp} · {df.run.nunique()} runs", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.01, 1, 0.97))
    out = RESULTS / "freq_por_tipo_por_step.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_total(df, stamp):
    total = df.groupby(["run", "step"])["going"].sum().rename("going")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    band(ax, total.droplevel("run").to_frame()["going"], SERIES)
    limit = comfort_limit()
    if limit is not None:
        ax.axhline(limit, color=REFERENCE, linewidth=1.5, linestyle="--")
        ax.annotate(f"limite de conforto = {limit}", xy=(df.step.max(), limit),
                    xytext=(0, 4), textcoords="offset points", ha="right", va="bottom",
                    color=TEXT_2, fontsize=9)
    ax.set_ylim(0, None)
    ax.set_xlabel("step")
    ax.set_ylabel("frequência total no bar")
    ax.set_title(f"Frequência total no bar ({df.agent_name.nunique()} agentes) — média entre runs e mín–máx",
                 loc="left", fontsize=12)
    fig.text(0.01, 0.01, f"Simulação {stamp} · {df.run.nunique()} runs", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    out = RESULTS / "freq_total_por_step.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_mean_by_type(df, stamp):
    share = df.groupby("tipo")["going"].mean().sort_values()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.barh(share.index, share.values, color=SERIES, height=0.6)
    for bar, value in zip(bars, share.values):
        ax.text(value + 0.01, bar.get_y() + bar.get_height() / 2, f"{value:.1%}",
                va="center", color=TEXT, fontsize=9)
    ax.set_xlim(0, 1.08)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("fração das decisões = GOING")
    ax.set_title("Fração média de idas ao bar por tipo de agente", loc="left", fontsize=12)
    fig.text(0.01, 0.01, f"Simulação {stamp} · {df.run.nunique()} runs", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    out = RESULTS / "freq_media_por_tipo.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main():
    df, stamp = load(sys.argv[1] if len(sys.argv) > 1 else None)
    RESULTS.mkdir(exist_ok=True)
    for out in (plot_small_multiples(df, stamp), plot_total(df, stamp), plot_mean_by_type(df, stamp)):
        print(out)


if __name__ == "__main__":
    main()
