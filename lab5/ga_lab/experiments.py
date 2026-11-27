"""Сценарии экспериментов и сводные отчёты."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from .algorithm import GAConfig, GeneticAlgorithm, RunResult
from .export import save_run
from .plots import (
    plot_comparison,
    plot_fitness,
    plot_function,
    plot_population_sweep,
    plot_sweep_heatmap,
)
from .render import stats_table
from .sweep import (
    PopulationSweepRow,
    SweepCell,
    run_population_sweep,
    run_sweep,
)


@dataclass(frozen=True)
class Experiment:
    number: int
    title: str
    pc: float
    pm: float
    population: int = 4
    generations: int = 30
    note: str = ""


DEFAULT_EXPERIMENTS: tuple[Experiment, ...] = (
    Experiment(
        1,
        "Базовый режим",
        0.80,
        0.05,
        note="Значения по умолчанию из задания.",
    ),
    Experiment(
        2,
        "Слабое варьирование",
        0.40,
        0.01,
        note="Низкие pc и pm: меньше обмена генами и почти нет мутаций.",
    ),
    Experiment(
        3,
        "Сильное варьирование",
        0.90,
        0.15,
        note="Высокие pc и pm: активный поиск, но риск разрушения хороших решений.",
    ),
    Experiment(
        4,
        "Без кроссовера",
        0.00,
        0.05,
        note="Контрольный опыт: популяция меняется только мутацией и элитизмом.",
    ),
    Experiment(
        5,
        "Без мутации",
        0.80,
        0.00,
        note="Контрольный опыт: новые гены появляются только при кроссовере.",
    ),
)


def _first_hit(result: RunResult) -> int | None:
    target = result.analysis.discrete_best_fitness
    for generation in result.generations:
        if generation.stats.maximum + 1e-12 >= target:
            return generation.number
    return None


def run_one(
    experiment: Experiment,
    variant: int,
    seed: int | None,
    output_dir: Path,
    make_plots: bool = True,
) -> RunResult:
    config = GAConfig(
        population_size=experiment.population,
        crossover_probability=experiment.pc,
        mutation_probability=experiment.pm,
        generations=experiment.generations,
        seed=seed,
        variant=variant,
    )
    started = time.perf_counter()
    result = GeneticAlgorithm(config).run()
    elapsed = time.perf_counter() - started

    directory = output_dir / f"experiment_{experiment.number}"
    save_run(result, directory)
    (directory / "experiment.txt").write_text(
        f"Эксперимент {experiment.number}: {experiment.title}\n"
        f"{experiment.note}\n"
        f"Время выполнения: {elapsed:.3f} с\n",
        encoding="utf-8",
    )
    if make_plots:
        plot_fitness(result, directory / "fitness.png")
    return result


def _summary_markdown(
    experiments: list[Experiment],
    results: list[RunResult],
    output_dir: Path,
    make_plots: bool = True,
) -> str:
    lines = [
        "# Сводка экспериментов",
        "",
        "| № | Режим | N | pc | pm | Лучшая хромосома | x* | f(x*) | "
        "Поколение лучшего | Первое достижение max | mean fitness в G |",
        "|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for experiment, result in zip(experiments, results):
        first_hit = _first_hit(result)
        lines.append(
            f"| {experiment.number} | {experiment.title} | "
            f"{result.config.population_size} | "
            f"{result.config.crossover_probability:.2f} | "
            f"{result.config.mutation_probability:.2f} | "
            f"`{result.best.chromosome}` | {result.best.x:.4f} | "
            f"{result.best.fitness:.4f} | {result.best_generation} | "
            f"{first_hit if first_hit is not None else '—'} | "
            f"{result.generations[-1].stats.mean:.4f} |"
        )

    for experiment, result in zip(experiments, results):
        lines += [
            "",
            f"## Эксперимент {experiment.number}: {experiment.title}",
            "",
            f"Параметры: N={result.config.population_size}, L=4, "
            f"pc={result.config.crossover_probability:.2f}, "
            f"pm={result.config.mutation_probability:.2f}, "
            f"G={result.config.generations}, seed={result.config.seed}.",
            "",
            f"Лучшая хромосома `{result.best.chromosome}` (b={result.best.decimal}), "
            f"x*={result.best.x:.4f}, f(x*)={result.best.fitness:.4f}. "
            f"Максимум достигнут в поколении {result.best_generation}.",
            "",
        ]
        if make_plots:
            lines += [
                f"![Динамика fitness {experiment.number}]"
                f"(experiment_{experiment.number}/fitness.png)",
                "",
            ]
        lines += [
            stats_table(result),
            "",
            f"Полный лог: [`experiment_{experiment.number}/log.txt`]"
            f"(experiment_{experiment.number}/log.txt). "
            f"Таблица эволюции: [`experiment_{experiment.number}/evolution.csv`]"
            f"(experiment_{experiment.number}/evolution.csv).",
        ]

    if make_plots:
        lines += [
            "",
            "## Сводные графики",
            "",
            "![Целевая функция](function.png)",
            "",
            "![Сравнение экспериментов](comparison.png)",
            "",
            "## Влияние pc и pm",
            "",
            "![Тепловая карта pc × pm](sweep_heatmap.png)",
            "",
            "## Влияние размера популяции",
            "",
            "![Влияние N](sweep_population.png)",
            "",
        ]
    return "\n".join(lines)


def run_experiments(
    variant: int = 7,
    seed: int | None = 233,
    output_dir: Path = Path("output"),
    experiments: tuple[Experiment, ...] = DEFAULT_EXPERIMENTS,
    make_plots: bool = True,
    sweep_runs: int = 200,
    sweep_seed: int = 10_000,
) -> tuple[list[RunResult], list[SweepCell], list[PopulationSweepRow]]:
    """Выполнить все эксперименты, sweep и сохранить артефакты."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[RunResult] = []
    for experiment in experiments:
        print(
            f"[{experiment.number}/{len(experiments)}] {experiment.title}: "
            f"N={experiment.population}, pc={experiment.pc}, pm={experiment.pm}"
        )
        results.append(
            run_one(experiment, variant, seed, output_dir, make_plots=make_plots)
        )
        result = results[-1]
        print(
            f"    best: {result.best.chromosome} x={result.best.x:.4f} "
            f"f={result.best.fitness:.4f} (поколение {result.best_generation})"
        )

    if make_plots:
        plot_function(variant, output_dir / "function.png")
        plot_comparison(results, output_dir / "comparison.png")

    print(f"[sweep] сетка pc × pm, по {sweep_runs} запусков на точку...")
    pcs = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    pms = [0.0, 0.01, 0.05, 0.10, 0.20, 0.30]
    cells = run_sweep(
        variant=variant,
        pcs=pcs,
        pms=pms,
        runs=sweep_runs,
        population=4,
        generations=30,
        seed_start=sweep_seed,
    )
    write_sweep_csv(output_dir / "sweep_grid.csv", cells, pcs, pms)
    if make_plots:
        plot_sweep_heatmap(
            pcs,
            pms,
            [
                [next(cell for cell in cells if cell.pc == pc and cell.pm == pm).success_rate
                 for pc in pcs]
                for pm in pms
            ],
            output_dir / "sweep_heatmap.png",
        )

    print(f"[sweep] влияние N, по {sweep_runs} запусков на точку...")
    population_rows = run_population_sweep(
        variant=variant,
        sizes=[2, 4, 6, 8, 12, 20],
        runs=sweep_runs,
        pc=0.8,
        pm=0.05,
        generations=30,
        seed_start=sweep_seed,
    )
    write_population_csv(output_dir / "sweep_population.csv", population_rows)
    if make_plots:
        plot_population_sweep(
            [row.population for row in population_rows],
            [row.success_rate for row in population_rows],
            [row.mean_hit_generation for row in population_rows],
            output_dir / "sweep_population.png",
        )

    summary_path = output_dir / "summary.md"
    summary_path.write_text(
        _summary_markdown(list(experiments), results, output_dir, make_plots),
        encoding="utf-8",
    )
    print(f"Сводка: {summary_path}")
    return results, cells, population_rows


def write_sweep_csv(path: Path, cells: list[SweepCell], pcs: list[float], pms: list[float]) -> None:
    import csv

    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            [
                "pc",
                "pm",
                "runs",
                "success_rate",
                "mean_best",
                "std_best",
                "mean_hit_generation",
                "mean_final_mean",
                "mean_final_unique",
            ]
        )
        for cell in cells:
            writer.writerow(
                [
                    f"{cell.pc:.2f}",
                    f"{cell.pm:.2f}",
                    cell.runs,
                    f"{cell.success_rate:.4f}",
                    f"{cell.mean_best:.6f}",
                    f"{cell.std_best:.6f}",
                    "" if cell.mean_hit_generation is None else f"{cell.mean_hit_generation:.3f}",
                    f"{cell.mean_final_mean:.6f}",
                    f"{cell.mean_final_unique:.3f}",
                ]
            )


def write_population_csv(path: Path, rows: list[PopulationSweepRow]) -> None:
    import csv

    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            [
                "population",
                "runs",
                "success_rate",
                "mean_best",
                "std_best",
                "mean_hit_generation",
                "mean_final_mean",
                "mean_final_unique",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.population,
                    row.runs,
                    f"{row.success_rate:.4f}",
                    f"{row.mean_best:.6f}",
                    f"{row.std_best:.6f}",
                    "" if row.mean_hit_generation is None else f"{row.mean_hit_generation:.3f}",
                    f"{row.mean_final_mean:.6f}",
                    f"{row.mean_final_unique:.3f}",
                ]
            )
