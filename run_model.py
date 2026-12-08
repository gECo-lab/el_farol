#!/usr/bin/env python
# -*- coding: utf-8 -*-
""" Executa o modelo El Farol Bar com o EcoSimpy

Uso:
    python run_model.py                 # executa e apaga os resultados anteriores em runs/
    python run_model.py --keep-runs     # executa mantendo os resultados anteriores
    python run_model.py --model model.json --scenarios scenarios.json

Os resultados são gravados em runs/ (um .parquet por observer), como definido em config.json.
"""

import argparse
import sys
import time
from pathlib import Path

import pandas as pd
import EcoSimpy

APP_DIR = Path(__file__).resolve().parent


def parse_args():
    parser = argparse.ArgumentParser(description="Executa o modelo El Farol Bar")
    parser.add_argument("--config", default="config.json",
                        help="arquivo de configuração (padrão: config.json)")
    parser.add_argument("--model", default="model.json",
                        help="arquivo do modelo em models/ (padrão: model.json)")
    parser.add_argument("--scenarios", default="scenarios.json",
                        help="arquivo de cenários em scenarios/ (padrão: scenarios.json)")
    parser.add_argument("--keep-runs", action="store_true",
                        help="não apaga os resultados anteriores da pasta runs/")
    parser.add_argument("--quiet", action="store_true",
                        help="não mostra o resumo dos resultados")
    return parser.parse_args()


def summarize(files):
    """ Mostra um resumo das jogadas de cada tipo de agente """
    for f in files:
        df = pd.read_parquet(f)
        print(f"\n== {f.name}  ({len(df)} linhas)")
        if "my_play" in df.columns:
            going = (df["my_play"] == "GOING").mean()
            print(f"   fração GOING: {going:.1%}")
        if "selected_predictor" in df.columns:
            counts = df["selected_predictor"].value_counts(normalize=True)
            print("   preditores selecionados:")
            for name, share in counts.items():
                print(f"     {name:<20} {share:.1%}")


def main():
    args = parse_args()

    sim = EcoSimpy.Simulation(str(APP_DIR),
                              config_file=args.config,
                              model_file=args.model,
                              scenarios_file=args.scenarios,
                              clean_run=not args.keep_runs)

    runs_dir = Path(sim.simulation_config["paths"]["runs"])
    before = set(runs_dir.glob("*.parquet"))

    start = time.perf_counter()
    sim.execute_simulation()
    elapsed = time.perf_counter() - start

    new_files = sorted(set(runs_dir.glob("*.parquet")) - before)
    print(f"\nSimulação concluída em {elapsed:.1f}s")
    print(f"Arquivos gerados em {runs_dir}:")
    for f in new_files:
        print(f"  {f.name}")

    if not args.quiet:
        summarize(new_files)

    return 0


if __name__ == "__main__":
    sys.exit(main())
