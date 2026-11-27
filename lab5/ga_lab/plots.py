"""Графики: функция, динамика fitness, сравнение экспериментов, sweep."""

from __future__ import annotations

from pathlib import Path

from .algorithm import RunResult
from .functions import GENOME_COUNT, analyze_variant, decode, decimal_to_bits


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 150,
        }
    )
    return plt


def plot_function(variant: int, path: Path, samples: int = 1200) -> Path:
    """График целевой функции и всех 16 допустимых точек."""
    plt = _pyplot()
    analysis = analyze_variant(variant)
    target = analysis.variant
    xs = [index / (samples - 1) for index in range(samples)]
    ys = [target.func(x) for x in xs]

    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.plot(xs, ys, color="#1f4e79", linewidth=2, label="f(x)")
    grid_x = [decode(decimal_to_bits(value)) for value in range(GENOME_COUNT)]
    grid_y = [target.func(x) for x in grid_x]
    ax.scatter(
        grid_x,
        grid_y,
        s=26,
        color="#c0504d",
        zorder=3,
        label="допустимые хромосомы (L=4)",
    )
    ax.axvline(analysis.continuous_best_x, color="#7f7f7f", linestyle=":", linewidth=1)
    ax.annotate(
        f"max f = {analysis.continuous_best_fitness:.4f}\n"
        f"x = {analysis.continuous_best_x:.4f}",
        xy=(analysis.continuous_best_x, analysis.continuous_best_fitness),
        xytext=(analysis.continuous_best_x + 0.08, analysis.continuous_best_fitness - 0.12),
        arrowprops={"arrowstyle": "->", "color": "#7f7f7f"},
        fontsize=9,
    )
    ax.scatter(
        [analysis.discrete_best_x],
        [analysis.discrete_best_fitness],
        s=90,
        facecolors="none",
        edgecolors="#2e7d32",
        linewidths=1.8,
        zorder=4,
        label=f"лучшая хромосома: {''.join(map(str, analysis.discrete_best_bits))}",
    )
    ax.set_title(f"Вариант {target.number}: $f(x) = {target.latex}$")
    ax.set_xlabel("x")
    ax.set_ylabel("f(x)")
    ax.set_xlim(0, 1)
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_fitness(result: RunResult, path: Path) -> Path:
    """Максимальный, средний и минимальный fitness по поколениям."""
    plt = _pyplot()
    generations = [g.number for g in result.generations]
    maxima = [g.stats.maximum for g in result.generations]
    means = [g.stats.mean for g in result.generations]
    minima = [g.stats.minimum for g in result.generations]
    target = result.analysis.discrete_best_fitness

    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    ax.plot(generations, maxima, color="#1f4e79", linewidth=2.2, marker="o",
            markersize=3.5, label="max fitness")
    ax.plot(generations, means, color="#2e7d32", linewidth=1.6, marker="s",
            markersize=3, label="mean fitness")
    ax.plot(generations, minima, color="#c0504d", linewidth=1.2, linestyle="--",
            marker="^", markersize=3, label="min fitness")
    ax.axhline(target, color="#7f7f7f", linestyle=":", linewidth=1.2,
               label=f"дискретный максимум {target:.4f}")
    ax.set_title(
        "Динамика fitness: "
        f"pc={result.config.crossover_probability:.2f}, "
        f"pm={result.config.mutation_probability:.2f}, "
        f"N={result.config.population_size}"
    )
    ax.set_xlabel("Поколение")
    ax.set_ylabel("fitness")
    ax.set_xlim(1, result.config.generations)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_comparison(results: list[RunResult], path: Path) -> Path:
    """Сравнение максимального fitness в трёх экспериментах."""
    plt = _pyplot()
    colors = ["#1f4e79", "#2e7d32", "#c0504d", "#8064a2", "#4bacc6"]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    for index, result in enumerate(results):
        generations = [g.number for g in result.generations]
        maxima = [g.stats.maximum for g in result.generations]
        ax.plot(
            generations,
            maxima,
            color=colors[index % len(colors)],
            linewidth=2,
            marker="o",
            markersize=3,
            label=(
                f"№{index + 1}: pc={result.config.crossover_probability:.2f}, "
                f"pm={result.config.mutation_probability:.2f}"
            ),
        )
    target = results[0].analysis.discrete_best_fitness
    ax.axhline(target, color="#7f7f7f", linestyle=":", linewidth=1,
               label=f"дискретный максимум {target:.4f}")
    ax.set_title("Максимальный fitness по поколениям: сравнение экспериментов")
    ax.set_xlabel("Поколение")
    ax.set_ylabel("max fitness")
    ax.set_xlim(1, max(result.config.generations for result in results))
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_sweep_heatmap(
    pcs: list[float],
    pms: list[float],
    success: list[list[float]],
    path: Path,
    title: str = "Доля успешных запусков (достигнут дискретный максимум)",
) -> Path:
    """Тепловая карта success rate по сетке pc × pm."""
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    image = ax.imshow(
        success,
        cmap="viridis",
        aspect="auto",
        origin="lower",
        vmin=0.0,
        vmax=1.0,
    )
    ax.set_xticks(range(len(pcs)), [f"{value:.2f}" for value in pcs])
    ax.set_yticks(range(len(pms)), [f"{value:.3f}" for value in pms])
    ax.set_xlabel("pc — вероятность кроссовера")
    ax.set_ylabel("pm — вероятность мутации")
    ax.set_title(title)
    ax.grid(False)
    for row, values in enumerate(success):
        for column, value in enumerate(values):
            ax.text(
                column,
                row,
                f"{value * 100:.0f}%",
                ha="center",
                va="center",
                color="white" if value < 0.55 else "black",
                fontsize=7.5,
            )
    fig.colorbar(image, ax=ax, label="доля успеха")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_population_sweep(
    sizes: list[int],
    success: list[float],
    mean_hit: list[float | None],
    path: Path,
) -> Path:
    """Влияние размера популяции: успех и поколение первого попадания."""
    plt = _pyplot()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.9))

    ax1.bar([str(size) for size in sizes], [value * 100 for value in success],
            color="#1f4e79")
    ax1.set_ylim(0, 105)
    ax1.set_xlabel("N — размер популяции")
    ax1.set_ylabel("success rate, %")
    ax1.set_title("Достижение дискретного максимума")
    for index, value in enumerate(success):
        ax1.text(index, value * 100 + 2, f"{value * 100:.0f}%",
                 ha="center", fontsize=8)

    hit_values = [
        value if value is not None else float("nan") for value in mean_hit
    ]
    ax2.plot([str(size) for size in sizes], hit_values, color="#c0504d",
             marker="o", linewidth=2)
    ax2.set_xlabel("N — размер популяции")
    ax2.set_ylabel("поколение первого успеха")
    ax2.set_title("Среднее поколение первого успеха")
    ax2.set_ylim(bottom=0)

    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path
