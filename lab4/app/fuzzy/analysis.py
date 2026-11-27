"""Дополнительная аналитика: поверхность отклика и сценарный анализ."""

from __future__ import annotations

import random

from .engine import crisp
from .model import DELAY, ERRORS, LOAD, STATE

HIST_BINS = tuple(range(0, 101, 10))


def surface(errors: float, steps: int = 24) -> dict:
    """Поверхность «загрузка × задержка → оценка состояния».

    Доля ошибок фиксируется, по двум другим входам строится сетка.
    """
    loads = [
        LOAD.low + i * (LOAD.high - LOAD.low) / steps for i in range(steps + 1)
    ]
    delays = [
        DELAY.low + j * (DELAY.high - DELAY.low) / steps for j in range(steps + 1)
    ]

    grid = []
    for delay in delays:
        row = []
        for load in loads:
            _, value = crisp(load, delay, errors)
            row.append(value)
        grid.append(row)

    return {"errors": errors, "steps": steps, "x": loads, "y": delays, "z": grid}


def scenario(runs: int = 1000, seed: int | None = None) -> dict:
    """Случайные испытания модели: распределение состояний и гистограмма."""
    rng = random.Random(seed)

    counts = {term.name: 0 for term in STATE.terms}
    centroids: list[float] = []
    worst: dict | None = None

    for _ in range(runs):
        load = rng.uniform(LOAD.low, LOAD.high)
        delay = rng.uniform(DELAY.low, DELAY.high)
        errors = rng.uniform(ERRORS.low, ERRORS.high)

        label, value = crisp(load, delay, errors)
        counts[label] = counts.get(label, 0) + 1
        centroids.append(value)

        if worst is None or value > worst["centroid"]:
            worst = {
                "load": round(load, 1),
                "delay": round(delay, 1),
                "errors": round(errors, 2),
                "label": label,
                "centroid": value,
            }

    centroids.sort()
    middle = len(centroids) // 2
    median = (
        centroids[middle]
        if len(centroids) % 2
        else round((centroids[middle - 1] + centroids[middle]) / 2, 1)
    )

    histogram = [
        {"from": start, "to": start + 10, "count": 0} for start in HIST_BINS[:-1]
    ]
    for value in centroids:
        index = min(int(value // 10), len(histogram) - 1)
        histogram[index]["count"] += 1

    distribution = [
        {
            "label": label,
            "count": count,
            "share": round(count / runs * 100, 1),
        }
        for label, count in counts.items()
    ]

    return {
        "runs": runs,
        "seed": seed,
        "distribution": distribution,
        "mean": round(sum(centroids) / len(centroids), 1),
        "median": median,
        "min": centroids[0],
        "max": centroids[-1],
        "histogram": histogram,
        "worst": worst,
    }
