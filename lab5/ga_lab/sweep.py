"""Массовые эксперименты: влияние pc, pm и размера популяции."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .algorithm import GAConfig, GeneticAlgorithm
from .functions import analyze_variant


@dataclass(frozen=True)
class SweepCell:
    pc: float
    pm: float
    runs: int
    success_rate: float
    mean_best: float
    std_best: float
    mean_hit_generation: float | None
    mean_final_mean: float
    mean_final_unique: float


@dataclass(frozen=True)
class PopulationSweepRow:
    population: int
    runs: int
    success_rate: float
    mean_best: float
    std_best: float
    mean_hit_generation: float | None
    mean_final_mean: float
    mean_final_unique: float


def _aggregate(
    runs: int,
    best_values: list[float],
    hit_generations: list[int | None],
    final_means: list[float],
    final_unique: list[int],
    target: float,
) -> dict:
    successes = [value + 1e-12 >= target for value in best_values]
    success_rate = sum(successes) / runs
    mean_best = sum(best_values) / runs
    variance = sum((value - mean_best) ** 2 for value in best_values) / runs
    hits = [hit for hit in hit_generations if hit is not None]
    return {
        "success_rate": success_rate,
        "mean_best": mean_best,
        "std_best": math.sqrt(variance),
        "mean_hit_generation": (sum(hits) / len(hits)) if hits else None,
        "mean_final_mean": sum(final_means) / runs,
        "mean_final_unique": sum(final_unique) / runs,
    }


def run_sweep(
    variant: int,
    pcs: list[float],
    pms: list[float],
    runs: int,
    population: int,
    generations: int,
    seed_start: int,
) -> list[SweepCell]:
    """Полный перебор сетки pc × pm. Для каждой точки — runs запусков."""
    target = analyze_variant(variant).discrete_best_fitness
    cells: list[SweepCell] = []

    for pc in pcs:
        for pm in pms:
            best_values: list[float] = []
            hit_generations: list[int | None] = []
            final_means: list[float] = []
            final_unique: list[int] = []

            for index in range(runs):
                config = GAConfig(
                    population_size=population,
                    crossover_probability=pc,
                    mutation_probability=pm,
                    generations=generations,
                    seed=seed_start + index,
                    variant=variant,
                    collect_history=False,
                )
                result = GeneticAlgorithm(config).run()
                best_values.append(result.best.fitness)
                hit = next(
                    (
                        generation.number
                        for generation in result.generations
                        if generation.stats.maximum + 1e-12 >= target
                    ),
                    None,
                )
                hit_generations.append(hit)
                final_means.append(result.generations[-1].stats.mean)
                final_unique.append(result.generations[-1].stats.unique)

            metrics = _aggregate(
                runs, best_values, hit_generations, final_means, final_unique, target
            )
            cells.append(
                SweepCell(
                    pc=pc,
                    pm=pm,
                    runs=runs,
                    success_rate=metrics["success_rate"],
                    mean_best=metrics["mean_best"],
                    std_best=metrics["std_best"],
                    mean_hit_generation=metrics["mean_hit_generation"],
                    mean_final_mean=metrics["mean_final_mean"],
                    mean_final_unique=metrics["mean_final_unique"],
                )
            )
    return cells


def run_population_sweep(
    variant: int,
    sizes: list[int],
    runs: int,
    pc: float,
    pm: float,
    generations: int,
    seed_start: int,
) -> list[PopulationSweepRow]:
    """Влияние N при фиксированных pc и pm."""
    target = analyze_variant(variant).discrete_best_fitness
    rows: list[PopulationSweepRow] = []

    for population in sizes:
        best_values: list[float] = []
        hit_generations: list[int | None] = []
        final_means: list[float] = []
        final_unique: list[int] = []

        for index in range(runs):
            config = GAConfig(
                population_size=population,
                crossover_probability=pc,
                mutation_probability=pm,
                generations=generations,
                seed=seed_start + index,
                variant=variant,
                collect_history=False,
            )
            result = GeneticAlgorithm(config).run()
            best_values.append(result.best.fitness)
            hit = next(
                (
                    generation.number
                    for generation in result.generations
                    if generation.stats.maximum + 1e-12 >= target
                ),
                None,
            )
            hit_generations.append(hit)
            final_means.append(result.generations[-1].stats.mean)
            final_unique.append(result.generations[-1].stats.unique)

        metrics = _aggregate(
            runs, best_values, hit_generations, final_means, final_unique, target
        )
        rows.append(
            PopulationSweepRow(
                population=population,
                runs=runs,
                success_rate=metrics["success_rate"],
                mean_best=metrics["mean_best"],
                std_best=metrics["std_best"],
                mean_hit_generation=metrics["mean_hit_generation"],
                mean_final_mean=metrics["mean_final_mean"],
                mean_final_unique=metrics["mean_final_unique"],
            )
        )
    return rows
