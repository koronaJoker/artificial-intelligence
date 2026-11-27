"""Эксперименты: запуск стратегий, сохранение таблиц и визуализаций."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .graph import (
    explore_graph,
    plot_comparison,
    plot_heuristics,
    plot_solution_path,
    plot_state_graph,
)
from .search import (
    SearchResult,
    a_star,
    bfs,
    bidirectional_bfs,
    dfs,
    greedy,
    hybrid_a_star,
    path_as_text,
    reverse_bfs,
)
from .state import (
    DEFAULT_START,
    GOAL,
    State,
    apply_action,
    format_state,
    is_solvable,
)


def _run_repeated(factory, repeats: int) -> SearchResult:
    """Несколько запусков; возвращается медианный по времени результат."""
    runs = [factory() for _ in range(repeats)]
    runs.sort(key=lambda result: result.elapsed)
    return runs[len(runs) // 2]


def validate_result(result: SearchResult, start: State, goal: State = GOAL) -> bool:
    """Проверить, что путь действительно ведёт из start в goal и без циклов."""
    if not result.found:
        return False
    if result.path[0] != start or result.path[-1] != goal:
        raise AssertionError(f"{result.algorithm}: неверные начало или конец пути.")
    if len(result.path) != len(result.actions) + 1:
        raise AssertionError(f"{result.algorithm}: длина пути и действий не согласована.")
    if len(set(result.path)) != len(result.path):
        raise AssertionError(f"{result.algorithm}: в пути есть повторяющиеся состояния.")
    state = start
    for action in result.actions:
        state = apply_action(state, action)
    if state != goal:
        raise AssertionError(f"{result.algorithm}: действия не приводят к цели.")
    return True


def run_experiments(
    start: State = DEFAULT_START,
    repeats: int = 3,
) -> list[SearchResult]:
    """Запустить все стратегии на одном начальном состоянии."""
    if not is_solvable(start):
        raise ValueError("Начальное состояние неразрешимо.")
    if repeats < 1:
        raise ValueError("Число повторов должно быть не меньше 1.")

    specs = [
        ("BFS", lambda: bfs(start)),
        ("DFS", lambda: dfs(start, max_depth=100)),
        ("Greedy", lambda: greedy(start, heuristic="manhattan")),
        ("A* (manhattan)", lambda: a_star(start, heuristic="manhattan")),
        ("A* (misplaced)", lambda: a_star(start, heuristic="misplaced")),
        ("A* (linear_conflict)", lambda: a_star(start, heuristic="linear_conflict")),
        ("Обратный BFS", lambda: reverse_bfs(start)),
        ("Двунаправленный BFS", lambda: bidirectional_bfs(start)),
        ("Гибридный A*", lambda: hybrid_a_star(start, reverse_depth=8)),
    ]

    results = [
        _run_repeated(factory, repeats) for _, factory in specs
    ]
    for result in results:
        validate_result(result, start)

    optimal = next(
        result for result in results if result.algorithm == "A* (manhattan)"
    )
    if not optimal.found:
        raise AssertionError("A* не нашёл решение — проверьте состояние.")
    for result in results:
        if result.guarantees_optimal and result.found and result.cost != optimal.cost:
            raise AssertionError(
                f"{result.algorithm}: стоимость {result.cost} отличается от "
                f"оптимальной {optimal.cost}."
            )
    return results


def summary_table(results: list[SearchResult]) -> str:
    lines = [
        "| Стратегия | Найдено | Стоимость | Раскрыто | Сгенерировано | "
        "Макс. фронт | Время, мс | Оптимальность |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for result in results:
        lines.append(
            f"| {result.algorithm} | {'да' if result.found else 'нет'} | "
            f"{result.cost if result.cost is not None else '—'} | "
            f"{result.expanded} | {result.generated} | {result.frontier_peak} | "
            f"{result.time_ms:.2f} | "
            f"{'гарантируется' if result.guarantees_optimal else 'не гарантируется'} |"
        )
    return "\n".join(lines)


def _write_dot(start: State, path: Path, max_depth: int = 3) -> None:
    nodes, edges, _ = explore_graph(start, max_depth=max_depth)
    lines = ["graph StateGraph {", "  rankdir=LR;", '  node [shape=box, fontsize=8];']
    for index, state in enumerate(nodes):
        label = " / ".join(
            " ".join("." if tile == 0 else str(tile) for tile in state[i : i + 3])
            for i in range(0, 9, 3)
        )
        shape = "doublecircle" if state == GOAL else "box"
        lines.append(f'  n{index} [label="{label}", shape={shape}];')
    for a, b in sorted(edges):
        lines.append(f"  n{a} -- n{b};")
    lines.append("}")
    path.write_text("\n".join(lines), encoding="utf-8")


def save_results(
    results: list[SearchResult],
    start: State = DEFAULT_START,
    output_dir: Path = Path("output"),
    repeats: int = 3,
    make_plots: bool = True,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    optimal = next(result for result in results if result.algorithm == "A* (manhattan)")

    table_path = output_dir / "results.csv"
    with table_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            [
                "algorithm", "found", "cost", "expanded", "generated",
                "frontier_peak", "visited", "time_ms", "optimal",
            ]
        )
        for result in results:
            writer.writerow(
                [
                    result.algorithm,
                    int(result.found),
                    "" if result.cost is None else result.cost,
                    result.expanded,
                    result.generated,
                    result.frontier_peak,
                    result.visited,
                    f"{result.time_ms:.3f}",
                    int(result.guarantees_optimal),
                ]
            )

    paths_text = "\n\n".join(path_as_text(result) for result in results)
    (output_dir / "paths.txt").write_text(paths_text, encoding="utf-8")

    summary = {
        "start": list(start),
        "goal": list(GOAL),
        "start_pretty": format_state(start),
        "goal_pretty": format_state(GOAL),
        "optimal_cost": optimal.cost,
        "repeats": repeats,
        "results": [
            {
                "algorithm": result.algorithm,
                "found": result.found,
                "cost": result.cost,
                "expanded": result.expanded,
                "generated": result.generated,
                "frontier_peak": result.frontier_peak,
                "visited": result.visited,
                "time_ms": result.time_ms,
                "guarantees_optimal": result.guarantees_optimal,
                "meeting": None if result.meeting is None else list(result.meeting),
                "actions": "".join(result.actions),
                "extra": result.extra,
            }
            for result in results
        ],
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if make_plots:
        plot_state_graph(
            start,
            output_dir / "graph_start.png",
            max_depth=3,
            title="Фрагмент прямого графа переходов (3 уровня от старта)",
        )
        plot_state_graph(
            GOAL,
            output_dir / "graph_goal.png",
            max_depth=3,
            title="Фрагмент обратного графа переходов (3 уровня от цели)",
        )
        plot_solution_path(
            optimal,
            output_dir / "solution_path.png",
            title="Оптимальный путь A* (Manhattan)",
        )
        plot_comparison(results, output_dir / "comparison.png")
        heuristic_results = [
            next(result for result in results if result.algorithm == "A* (misplaced)"),
            next(result for result in results if result.algorithm == "A* (manhattan)"),
            next(
                result
                for result in results
                if result.algorithm == "A* (linear_conflict)"
            ),
            next(result for result in results if result.algorithm == "Гибридный A*"),
        ]
        plot_heuristics(heuristic_results, output_dir / "heuristics.png")
    _write_dot(start, output_dir / "state_graph.dot")

    summary_md = [
        "# Результаты экспериментов",
        "",
        "## Начальное и целевое состояния",
        "",
        "```text",
        "Старт:",
        format_state(start),
        "",
        "Цель:",
        format_state(GOAL),
        "```",
        "",
        f"Оптимальная стоимость (A*): **{optimal.cost}** ходов.",
        f"Время — медиана из {repeats} запусков.",
        "",
        "## Сравнение стратегий",
        "",
        summary_table(results),
        "",
        f"Действия A*: `{' '.join(optimal.actions)}`.",
        "",
    ]
    if make_plots:
        summary_md += [
            "## Граф переходов",
            "",
            "![Граф от старта](graph_start.png)",
            "",
            "![Граф от цели](graph_goal.png)",
            "",
            "## Оптимальный путь",
            "",
            "![Путь](solution_path.png)",
            "",
            "## Сравнение по узлам и времени",
            "",
            "![Сравнение](comparison.png)",
            "",
            "## Влияние эвристики",
            "",
            "![Эвристики](heuristics.png)",
            "",
        ]
    summary_md += [
        "## Полные последовательности",
        "",
        "Все пути находятся в `paths.txt`.",
        "",
    ]
    (output_dir / "summary.md").write_text("\n".join(summary_md), encoding="utf-8")


def run_and_save(
    start: State = DEFAULT_START,
    output_dir: Path = Path("output"),
    repeats: int = 3,
    make_plots: bool = True,
) -> list[SearchResult]:
    results = run_experiments(start, repeats)
    save_results(results, start, output_dir, repeats, make_plots)
    return results
