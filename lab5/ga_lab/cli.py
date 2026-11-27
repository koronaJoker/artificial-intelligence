"""Командный интерфейс лабораторной работы №5."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .algorithm import GAConfig, GeneticAlgorithm
from .experiments import DEFAULT_EXPERIMENTS, run_experiments, write_sweep_csv
from .export import save_run
from .render import render_run
from .sweep import run_sweep


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--variant", type=int, default=7, help="номер варианта (1–25)")
    parser.add_argument("--seed", type=int, default=233, help="начальное значение ГПСЧ")
    parser.add_argument(
        "--output", type=Path, default=Path("output"), help="каталог для результатов"
    )
    parser.add_argument(
        "--no-plots", action="store_true", help="не строить графики (нужен только matplotlib)"
    )


def _cmd_run(args: argparse.Namespace) -> int:
    config = GAConfig(
        population_size=args.population,
        crossover_probability=args.pc,
        mutation_probability=args.pm,
        generations=args.generations,
        seed=args.seed,
        variant=args.variant,
    )
    result = GeneticAlgorithm(config).run()
    save_run(result, args.output)
    print(render_run(result))
    print(f"\nФайлы сохранены в {args.output.resolve()}")
    return 0


def _cmd_experiments(args: argparse.Namespace) -> int:
    experiments = DEFAULT_EXPERIMENTS
    if args.only:
        selected = {int(value) for value in args.only.split(",")}
        experiments = tuple(
            experiment for experiment in experiments if experiment.number in selected
        )
        if not experiments:
            print("Не выбрано ни одного эксперимента.", file=sys.stderr)
            return 2

    results, cells, population_rows = run_experiments(
        variant=args.variant,
        seed=args.seed,
        output_dir=args.output,
        experiments=experiments,
        make_plots=not args.no_plots,
        sweep_runs=args.sweep_runs,
        sweep_seed=args.sweep_seed,
    )

    print("\nИТОГИ ЭКСПЕРИМЕНТОВ")
    print("-" * 78)
    for experiment, result in zip(experiments, results):
        print(
            f"№{experiment.number}: pc={experiment.pc:.2f}, pm={experiment.pm:.2f} → "
            f"{result.best.chromosome}, x*={result.best.x:.4f}, "
            f"f*={result.best.fitness:.4f}, поколение {result.best_generation}"
        )

    print("\nВЛИЯНИЕ pc × pm (success rate)")
    print("-" * 78)
    pms = sorted({cell.pm for cell in cells})
    pcs = sorted({cell.pc for cell in cells})
    header = "pm \\ pc  " + "  ".join(f"{pc:>6.2f}" for pc in pcs)
    print(header)
    for pm in pms:
        row = [cell for cell in cells if cell.pm == pm]
        print(
            f"{pm:>7.2f}  "
            + "  ".join(f"{cell.success_rate * 100:>5.1f}%" for cell in row)
        )

    print("\nВЛИЯНИЕ N (pc=0.80, pm=0.05)")
    print("-" * 78)
    for row in population_rows:
        hit = "—" if row.mean_hit_generation is None else f"{row.mean_hit_generation:.2f}"
        print(
            f"N={row.population:>2}: success={row.success_rate * 100:>5.1f}%, "
            f"mean best={row.mean_best:.4f}, среднее поколение успеха={hit}"
        )
    return 0


def _cmd_sweep(args: argparse.Namespace) -> int:
    pcs = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    pms = [0.0, 0.01, 0.05, 0.10, 0.20, 0.30]
    cells = run_sweep(
        variant=args.variant,
        pcs=pcs,
        pms=pms,
        runs=args.runs,
        population=args.population,
        generations=args.generations,
        seed_start=args.seed,
    )
    args.output.mkdir(parents=True, exist_ok=True)
    write_sweep_csv(args.output / "sweep_grid.csv", cells, pcs, pms)
    if not args.no_plots:
        from .plots import plot_sweep_heatmap

        plot_sweep_heatmap(
            pcs,
            pms,
            [
                [next(c for c in cells if c.pc == pc and c.pm == pm).success_rate
                 for pc in pcs]
                for pm in pms
            ],
            args.output / "sweep_heatmap.png",
        )
    for cell in cells:
        print(
            f"pc={cell.pc:.2f} pm={cell.pm:.2f}: "
            f"success={cell.success_rate * 100:.1f}%, mean best={cell.mean_best:.4f}"
        )
    print(f"Сохранено в {args.output.resolve()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Генетический алгоритм: лабораторная работа №5, вариант 7."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="один запуск с подробным логом")
    _add_common(run_parser)
    run_parser.add_argument("-N", "--population", type=int, default=4)
    run_parser.add_argument("--pc", type=float, default=0.8)
    run_parser.add_argument("--pm", type=float, default=0.05)
    run_parser.add_argument("-G", "--generations", type=int, default=30)
    run_parser.set_defaults(func=_cmd_run)

    exp_parser = subparsers.add_parser(
        "experiments", help="серия экспериментов, sweep и сводный отчёт"
    )
    _add_common(exp_parser)
    exp_parser.add_argument(
        "--sweep-runs", type=int, default=200, help="запусков на каждую точку sweep"
    )
    exp_parser.add_argument("--sweep-seed", type=int, default=10_000)
    exp_parser.add_argument(
        "--only", type=str, default="", help="номера экспериментов через запятую"
    )
    exp_parser.set_defaults(func=_cmd_experiments)

    sweep_parser = subparsers.add_parser("sweep", help="только сетка pc × pm")
    _add_common(sweep_parser)
    sweep_parser.add_argument("--runs", type=int, default=200)
    sweep_parser.add_argument("-N", "--population", type=int, default=4)
    sweep_parser.add_argument("-G", "--generations", type=int, default=30)
    sweep_parser.set_defaults(func=_cmd_sweep)
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "variant", 7) not in range(1, 26):
        parser.error("--variant должен быть от 1 до 25")
    if getattr(args, "generations", 30) < 30:
        parser.error("-G/--generations должно быть не менее 30")
    if args.command == "experiments" and args.sweep_runs < 1:
        parser.error("--sweep-runs должно быть не менее 1")
    if args.command == "sweep" and args.runs < 1:
        parser.error("--runs должно быть не менее 1")
    try:
        return args.func(args)
    except ValueError as error:
        parser.error(str(error))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
