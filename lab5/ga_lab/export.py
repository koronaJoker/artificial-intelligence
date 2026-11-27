"""Сохранение результатов: CSV, JSON и текстовые логи."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .algorithm import RunResult
from .render import render_run


def _number(value: float) -> str:
    return f"{value:.6f}"


def save_run(result: RunResult, directory: Path) -> dict[str, Path]:
    """Сохранить полный лог, таблицы и сводку одного запуска."""
    directory.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    log_path = directory / "log.txt"
    log_path.write_text(render_run(result), encoding="utf-8")
    paths["log"] = log_path

    stats_path = directory / "stats.csv"
    with stats_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            [
                "generation",
                "min_fitness",
                "mean_fitness",
                "max_fitness",
                "std",
                "unique",
                "best_chromosome",
                "best_decimal",
                "best_x",
                "best_fitness",
            ]
        )
        for generation in result.generations:
            stats = generation.stats
            best = generation.population[stats.best_index - 1]
            writer.writerow(
                [
                    generation.number,
                    _number(stats.minimum),
                    _number(stats.mean),
                    _number(stats.maximum),
                    _number(stats.std),
                    stats.unique,
                    best.chromosome,
                    best.decimal,
                    _number(best.x),
                    _number(best.fitness),
                ]
            )
    paths["stats"] = stats_path

    evolution_path = directory / "evolution.csv"
    with evolution_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            ["generation", "individual", "chromosome", "decimal", "x", "fitness", "is_best"]
        )
        for generation in result.generations:
            for index, individual in enumerate(generation.population, start=1):
                writer.writerow(
                    [
                        generation.number,
                        index,
                        individual.chromosome,
                        individual.decimal,
                        _number(individual.x),
                        _number(individual.fitness),
                        int(index == generation.stats.best_index),
                    ]
                )
    paths["evolution"] = evolution_path

    analysis = result.analysis
    first_hit = next(
        (
            generation.number
            for generation in result.generations
            if generation.stats.maximum + 1e-12 >= analysis.discrete_best_fitness
        ),
        None,
    )
    summary = {
        "variant": analysis.variant.number,
        "variant_title": analysis.variant.title,
        "formula": analysis.variant.latex,
        "config": {
            "population_size": result.config.population_size,
            "chromosome_length": 4,
            "crossover_probability": result.config.crossover_probability,
            "mutation_probability": result.config.mutation_probability,
            "generations": result.config.generations,
            "tournament_size": result.config.tournament_size,
            "elitism": result.config.elitism,
            "seed": result.config.seed,
        },
        "best": {
            "chromosome": result.best.chromosome,
            "decimal": result.best.decimal,
            "x": result.best.x,
            "fitness": result.best.fitness,
            "generation": result.best_generation,
        },
        "final_stats": {
            "min": result.generations[-1].stats.minimum,
            "mean": result.generations[-1].stats.mean,
            "max": result.generations[-1].stats.maximum,
            "std": result.generations[-1].stats.std,
            "unique": result.generations[-1].stats.unique,
        },
        "first_hit_generation": first_hit,
        "analysis": {
            "discrete_best_chromosome": "".join(
                str(bit) for bit in analysis.discrete_best_bits
            ),
            "discrete_best_decimal": analysis.discrete_best_decimal,
            "discrete_best_x": analysis.discrete_best_x,
            "discrete_best_fitness": analysis.discrete_best_fitness,
            "continuous_best_x": analysis.continuous_best_x,
            "continuous_best_fitness": analysis.continuous_best_fitness,
        },
    }
    summary_path = directory / "summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    paths["summary"] = summary_path
    return paths


def load_summary(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
