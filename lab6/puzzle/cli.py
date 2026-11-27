"""Командный интерфейс лабораторной работы «Поиск в пространстве состояний»."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .experiments import run_and_save, summary_table
from .search import (
    a_star,
    bfs,
    bidirectional_bfs,
    dfs,
    greedy,
    hybrid_a_star,
    path_as_text,
    reverse_bfs,
)
from .state import format_state, parse_state


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def _algorithm(name: str, start, heuristic: str):
    if name == "bfs":
        return bfs(start)
    if name == "dfs":
        return dfs(start, max_depth=100)
    if name == "greedy":
        return greedy(start, heuristic=heuristic)
    if name == "astar":
        return a_star(start, heuristic=heuristic)
    if name == "reverse":
        return reverse_bfs(start)
    if name == "bidirectional":
        return bidirectional_bfs(start)
    if name == "hybrid":
        return hybrid_a_star(start, reverse_depth=8)
    raise ValueError(f"Неизвестная стратегия {name!r}.")


def _cmd_compare(args: argparse.Namespace) -> int:
    start = parse_state(args.start)
    results = run_and_save(
        start=start,
        output_dir=args.output,
        repeats=args.repeats,
        make_plots=not args.no_plots,
    )
    print("Начальное состояние:")
    print(format_state(start))
    print()
    print(summary_table(results))
    optimal = next(result for result in results if result.algorithm == "A* (manhattan)")
    print(f"\nОптимальная стоимость: {optimal.cost}")
    print(f"Действия A*: {' '.join(optimal.actions)}")
    print(f"Результаты: {args.output.resolve()}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    start = parse_state(args.start)
    result = _algorithm(args.algorithm, start, args.heuristic)
    print(path_as_text(result))
    return 0


def build_parser() -> argparse.ArgumentParser:
    default_start = "5 1 6 / 4 0 3 / 7 8 2"
    parser = argparse.ArgumentParser(
        description="Пятнашки 3×3: пространство состояний, BFS, DFS, A*, обратный поиск."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    compare = subparsers.add_parser(
        "compare", help="запустить все стратегии и сохранить отчёт"
    )
    compare.add_argument("--start", default=default_start, help="начальное состояние")
    compare.add_argument(
        "--output", type=Path, default=Path("output"), help="каталог результатов"
    )
    compare.add_argument(
        "--repeats", type=int, default=3, help="повторов для замера времени"
    )
    compare.add_argument("--no-plots", action="store_true", help="без графиков")
    compare.set_defaults(func=_cmd_compare)

    run = subparsers.add_parser("run", help="одна стратегия с выводом пути")
    run.add_argument(
        "--algorithm",
        choices=["bfs", "dfs", "greedy", "astar", "reverse", "bidirectional", "hybrid"],
        default="astar",
    )
    run.add_argument(
        "--heuristic",
        choices=["manhattan", "misplaced", "linear_conflict"],
        default="manhattan",
    )
    run.add_argument("--start", default=default_start)
    run.set_defaults(func=_cmd_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "repeats", 1) < 1:
        parser.error("--repeats должно быть не меньше 1")
    try:
        return args.func(args)
    except ValueError as error:
        parser.error(str(error))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
