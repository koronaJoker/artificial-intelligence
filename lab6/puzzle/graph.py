"""Визуализация графа переходов и последовательности состояний."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .search import SearchResult
from .state import GOAL, State, neighbors


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.grid": False,
            "figure.dpi": 150,
        }
    )
    return plt


def explore_graph(
    start: State,
    max_depth: int = 3,
    max_nodes: int = 400,
) -> tuple[list[State], set[tuple[int, int]], dict[State, int]]:
    """Обойти граф в ширину и вернуть вершины, рёбра и глубины."""
    nodes: list[State] = [start]
    index: dict[State, int] = {start: 0}
    depth: dict[State, int] = {start: 0}
    edges: set[tuple[int, int]] = set()
    frontier = [start]

    for current_depth in range(max_depth):
        next_frontier: list[State] = []
        for state in frontier:
            for _, nxt in neighbors(state):
                if nxt not in index:
                    if len(nodes) >= max_nodes:
                        continue
                    index[nxt] = len(nodes)
                    nodes.append(nxt)
                    depth[nxt] = current_depth + 1
                    next_frontier.append(nxt)
                a, b = index[state], index[nxt]
                edges.add((min(a, b), max(a, b)))
        frontier = next_frontier
        if not frontier:
            break
    return nodes, edges, depth


def _draw_board(
    ax,
    state: State,
    center: tuple[float, float],
    cell: float = 0.22,
    highlight: str | None = None,
) -> None:
    from matplotlib.patches import Rectangle

    for index, tile in enumerate(state):
        row, column = divmod(index, 3)
        x0 = center[0] + (column - 1.5) * cell
        y0 = center[1] + (1.5 - row) * cell
        face = "#dbe5f1" if tile == 0 else "#ffffff"
        edge = highlight or "#33475b"
        ax.add_patch(
            Rectangle(
                (x0, y0),
                cell,
                cell,
                facecolor=face,
                edgecolor=edge,
                linewidth=1.2 if highlight else 0.6,
                zorder=3,
            )
        )
        if tile:
            ax.text(
                x0 + cell / 2,
                y0 + cell / 2,
                str(tile),
                ha="center",
                va="center",
                fontsize=7,
                color="#1f2d3d",
                zorder=4,
            )


def plot_state_graph(
    start: State,
    path: Path,
    max_depth: int = 3,
    title: str | None = None,
) -> Path:
    """Слоистый граф переходов: вершины — состояния-доски."""
    plt = _pyplot()
    nodes, edges, depth = explore_graph(start, max_depth=max_depth)
    layers: dict[int, list[int]] = defaultdict(list)
    for node_index, state in enumerate(nodes):
        layers[depth[state]].append(node_index)

    positions: dict[int, tuple[float, float]] = {}
    for level, indices in layers.items():
        count = len(indices)
        for order, node_index in enumerate(indices):
            positions[node_index] = (
                level * 2.9,
                (count - 1) / 2 - order,
            )

    figure_width = max(10.0, 3.2 * (max_depth + 1))
    figure_height = max(5.5, 1.05 * max(len(indices) for indices in layers.values()) + 2)
    fig, ax = plt.subplots(figsize=(figure_width, figure_height))

    for a, b in edges:
        x1, y1 = positions[a]
        x2, y2 = positions[b]
        ax.plot([x1, x2], [y1, y2], color="#9aa7b4", linewidth=0.7,
                alpha=0.55, zorder=1)

    for node_index, state in enumerate(nodes):
        x, y = positions[node_index]
        highlight = None
        if node_index == 0:
            highlight = "#2e7d32"
        elif state == GOAL:
            highlight = "#c0504d"
        _draw_board(ax, state, (x, y), cell=0.2, highlight=highlight)

    for level in sorted(layers):
        ax.text(level * 2.9, -max(len(indices) for indices in layers.values()) / 2 - 0.55,
                f"глубина {level}", ha="center", va="top", fontsize=9,
                color="#5b6770")

    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title or f"Фрагмент графа переходов (глубина {max_depth})")
    max_count = max(len(indices) for indices in layers.values())
    ax.set_xlim(-1.2, max_depth * 2.9 + 1.2)
    ax.set_ylim(-max_count / 2 - 1.2, max_count / 2 + 1.2)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_solution_path(
    result: SearchResult,
    path: Path,
    title: str = "Последовательность состояний",
    columns: int = 6,
) -> Path:
    """Доски вдоль найденного пути с номерами шагов и действиями."""
    plt = _pyplot()
    if not result.found:
        raise ValueError("Нельзя нарисовать путь: решение не найдено.")

    count = len(result.path)
    rows = (count + columns - 1) // columns
    fig, ax = plt.subplots(figsize=(2.6 * columns, 2.2 * rows + 0.8))

    for number, state in enumerate(result.path):
        row, column = divmod(number, columns)
        x = column * 2.6
        y = -row * 2.2
        _draw_board(ax, state, (x, y), cell=0.26)
        action = "старт" if number == 0 else f"{number}. {result.actions[number - 1]}"
        ax.text(x, y + 0.62, action, ha="center", va="bottom", fontsize=9,
                color="#1f4e79" if number else "#2e7d32", fontweight="bold")

    for number in range(count - 1):
        row, column = divmod(number, columns)
        if column == columns - 1:
            continue
        x = column * 2.6
        y = -row * 2.2
        ax.annotate(
            "",
            xy=(x + 1.65, y),
            xytext=(x + 1.0, y),
            arrowprops={"arrowstyle": "->", "color": "#7f8c8d", "lw": 1.2},
        )

    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(
        f"{title} — стоимость {result.cost}"
        if title
        else f"{result.algorithm} — стоимость {result.cost}"
    )
    ax.set_xlim(-1.0, (columns - 1) * 2.6 + 1.0)
    ax.set_ylim(-(rows - 1) * 2.2 - 1.0, 1.2)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


_SHORT_LABELS = {
    "A* (manhattan)": "A* Manhattan",
    "A* (misplaced)": "A* misplaced",
    "A* (linear_conflict)": "A* linear",
    "Обратный BFS": "Обратный BFS",
    "Двунаправленный BFS": "Двунаправл. BFS",
    "Гибридный A*": "Гибрид A*",
}


def _short_label(name: str) -> str:
    return _SHORT_LABELS.get(name, name)


def plot_comparison(results: list[SearchResult], path: Path) -> Path:
    """Сравнение стратегий по раскрытым узлам и времени."""
    plt = _pyplot()
    labels = [_short_label(result.algorithm) for result in results]
    expanded = [max(result.expanded, 1) for result in results]
    times = [max(result.time_ms, 0.01) for result in results]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    y = list(range(len(results)))[::-1]

    ax1.barh(y, expanded, color="#1f4e79")
    ax1.set_yticks(y, labels, fontsize=8)
    ax1.set_xscale("log")
    ax1.set_xlabel("раскрыто узлов (логарифмическая шкала)")
    ax1.set_title("Количество раскрытых состояний")
    for position, value in zip(y, expanded):
        ax1.text(value * 1.08, position, str(value), va="center", fontsize=7)

    ax2.barh(y, times, color="#c0504d")
    ax2.set_yticks(y, [""] * len(results))
    ax2.set_xscale("log")
    ax2.set_xlabel("время, мс (логарифмическая шкала)")
    ax2.set_title("Время выполнения")
    for position, value in zip(y, times):
        ax2.text(value * 1.08, position, f"{value:.2f}", va="center", fontsize=7)

    fig.suptitle("Сравнение стратегий поиска", fontsize=12)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_heuristics(results: list[SearchResult], path: Path) -> Path:
    """Сравнение A* с разными эвристиками и гибрида."""
    plt = _pyplot()
    labels = [_short_label(result.algorithm) for result in results]
    expanded = [max(result.expanded, 1) for result in results]
    times = [max(result.time_ms, 0.01) for result in results]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1))
    x = list(range(len(results)))

    bars = ax1.bar(x, expanded, color=["#c0504d", "#1f4e79", "#2e7d32", "#8064a2"][: len(results)])
    ax1.set_xticks(x, labels, fontsize=8)
    ax1.set_yscale("log")
    ax1.set_ylabel("раскрыто узлов (log)")
    ax1.set_title("Влияние эвристики на число узлов")
    for bar, value in zip(bars, expanded):
        ax1.text(bar.get_x() + bar.get_width() / 2, value * 1.08,
                 str(value), ha="center", fontsize=8)

    bars = ax2.bar(x, times, color=["#c0504d", "#1f4e79", "#2e7d32", "#8064a2"][: len(results)])
    ax2.set_xticks(x, labels, fontsize=8)
    ax2.set_yscale("log")
    ax2.set_ylabel("время, мс (log)")
    ax2.set_title("Время выполнения")
    for bar, value in zip(bars, times):
        ax2.text(bar.get_x() + bar.get_width() / 2, value * 1.08,
                 f"{value:.2f}", ha="center", fontsize=8)

    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path
