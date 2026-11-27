"""Формирование подробных логов и markdown-таблиц."""

from __future__ import annotations

from .algorithm import (
    GAConfig,
    Generation,
    Individual,
    RunResult,
    StepRecord,
)


def _f(value: float) -> str:
    """Число с четырьмя знаками; минус ноль заменяется на ноль."""
    if abs(value) < 5e-13:
        value = 0.0
    return f"{value:.4f}"


def _individual(individual: Individual) -> str:
    return (
        f"{individual.chromosome} | десятичное: {individual.decimal:2d} | "
        f"x: {_f(individual.x)} | fitness: {_f(individual.fitness)}"
    )


def config_line(config: GAConfig) -> str:
    return (
        f"N={config.population_size}, L=4, pc={config.crossover_probability:.2f}, "
        f"pm={config.mutation_probability:.2f}, G={config.generations}, "
        f"seed={config.seed if config.seed is not None else '—'}, "
        f"турнир k={config.tournament_size}, элитизм={config.elitism}"
    )


def render_header(result: RunResult) -> str:
    variant = result.analysis.variant
    return (
        "=" * 78
        + "\n"
        + f"ГЕНЕТИЧЕСКИЙ АЛГОРИТМ — ВАРИАНТ {variant.number}\n"
        + f"f(x) = {variant.latex},  x ∈ [0, 1]\n"
        + f"Параметры: {config_line(result.config)}\n"
        + f"Кодирование: L=4, x = b / (2^4 - 1) = b / 15, b ∈ 0..15\n"
        + "=" * 78
        + "\n"
    )


def render_selection(step: StepRecord) -> list[str]:
    lines = ["Селекция (турнир):"]
    for pair in step.pairs:
        second = (
            f"родитель 2 — особь №{pair.parent2_index} ({_individual(pair.parent2)})"
            if pair.parent2 is not None and pair.parent2_index is not None
            else "родитель 2 — нет (нечётный размер популяции)"
        )
        lines.append(
            f"- Пара {pair.number}: родитель 1 — особь №{pair.parent1_index} "
            f"({_individual(pair.parent1)}); {second}"
        )
    return lines


def render_crossover(step: StepRecord) -> list[str]:
    lines = ["Кроссовер (одноточечный):"]
    for pair in step.pairs:
        if pair.parent2 is None:
            lines.append(
                f"- Пара {pair.number}: кроссовер не выполнялся — особь скопирована."
            )
            continue
        if pair.crossover and pair.point is not None:
            lines.append(
                f"- Пара {pair.number}: кроссовер выполнен: да; точка кроссовера: "
                f"{pair.point}; потомки после кроссовера: "
                f"{pair.children[0].crossover_chromosome} "
                f"и {pair.children[1].crossover_chromosome}."
            )
        else:
            lines.append(
                f"- Пара {pair.number}: кроссовер выполнен: нет (pc не сработала); "
                f"потомки — копии родителей: "
                f"{pair.children[0].crossover_chromosome} и "
                f"{pair.children[1].crossover_chromosome}."
            )
    return lines


def render_mutations(step: StepRecord) -> list[str]:
    lines = ["Мутация (побитовая, pm на каждый ген):"]
    any_event = False
    for pair in step.pairs:
        for child in pair.children:
            for event in child.mutations:
                any_event = True
                lines.append(
                    f"- Мутация в особи №{event.individual_index}, бит "
                    f"{event.bit_number} изменён с {event.old} на {event.new}."
                )
    if not any_event:
        lines.append("- Мутации не сработали.")
    return lines


def render_elitism(step: StepRecord) -> list[str]:
    record = step.elitism
    if record is None or not record.enabled:
        return ["Элитизм: отключён."]
    if not record.applied:
        return [
            "Элитизм: замена не требуется — лучший потомок не хуже лучшего родителя."
        ]
    lines = [
        f"Элитизм: лучшая особь №{record.best_parent_index} "
        f"({_individual(record.best_parent)}) скопирована вместо худшего потомка "
        f"№{record.target_index} ({_individual(record.discarded)})."
    ]
    if record.discarded_mutations:
        lines.append(
            "  Мутации, попавшие в заменённую особь, отброшены вместе с ней."
        )
    return lines


def render_generation(generation: Generation, with_operations: bool = True) -> str:
    lines = [f"Поколение: {generation.number}", "", "Популяция:"]
    for index, individual in enumerate(generation.population, start=1):
        marker = "  ← лучшая" if index == generation.stats.best_index else ""
        lines.append(f"{index}. Хромосома: {individual.chromosome} | "
                     f"Десятичное значение: {individual.decimal} | "
                     f"x: {_f(individual.x)} | fitness: {_f(individual.fitness)}"
                     f"{marker}")

    stats = generation.stats
    lines += [
        "",
        "Статистика поколения:",
        f"- Максимальный fitness: {_f(stats.maximum)}",
        f"- Минимальный fitness: {_f(stats.minimum)}",
        f"- Средний fitness:    {_f(stats.mean)}",
        f"- Стандартное отклонение: {_f(stats.std)}",
        f"- Уникальных хромосом: {stats.unique} из "
        f"{len(generation.population)}",
    ]

    if with_operations and generation.step is not None:
        step = generation.step
        lines.append("")
        lines += render_selection(step)
        lines.append("")
        lines += render_crossover(step)
        lines.append("")
        lines += render_mutations(step)
        lines.append("")
        lines += render_elitism(step)

    return "\n".join(lines)


def render_summary(result: RunResult) -> str:
    analysis = result.analysis
    best = result.best
    lines = [
        "",
        "=" * 78,
        "ИТОГОВЫЙ РЕЗУЛЬТАТ",
        "=" * 78,
        f"Лучшая хромосома: {best.chromosome}",
        f"Десятичное значение: {best.decimal}",
        f"x* = {_f(best.x)}",
        f"f(x*) = {_f(best.fitness)}",
        f"Лучшее поколение: {result.best_generation}",
        f"Непрерывный максимум функции: f({_f(analysis.continuous_best_x)}) = "
        f"{_f(analysis.continuous_best_fitness)}",
        f"Максимум на сетке L=4: {analysis.discrete_best_bits} "
        f"(x={_f(analysis.discrete_best_x)}, f={_f(analysis.discrete_best_fitness)})",
    ]
    if best.fitness + 1e-12 >= analysis.discrete_best_fitness:
        lines.append("Глобальный максимум на сетке хромосом достигнут.")
    else:
        lines.append("Глобальный максимум на сетке хромосом НЕ достигнут.")
    if analysis.continuous_best_fitness - analysis.discrete_best_fitness > 1e-12:
        lines.append(
            "Разница с непрерывным максимумом объясняется квантованием: "
            "x = b/15 не совпадает с точкой оптимума."
        )
    return "\n".join(lines)


def render_run(result: RunResult, include_operations: bool = True) -> str:
    parts = [render_header(result)]
    for generation in result.generations:
        parts.append(render_generation(generation, include_operations))
        parts.append("")
    parts.append(render_summary(result))
    return "\n".join(parts)


def stats_table(result: RunResult) -> str:
    lines = [
        "| Поколение | min fitness | mean fitness | max fitness | std | "
        "уникальных | лучшая хромосома | x | f(x) |",
        "|---:|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for generation in result.generations:
        stats = generation.stats
        best = generation.population[stats.best_index - 1]
        lines.append(
            f"| {generation.number} | {_f(stats.minimum)} | {_f(stats.mean)} | "
            f"{_f(stats.maximum)} | {_f(stats.std)} | {stats.unique} | "
            f"`{best.chromosome}` | {_f(best.x)} | {_f(best.fitness)} |"
        )
    return "\n".join(lines)


def evolution_table(
    result: RunResult, generations: list[int] | None = None
) -> str:
    lines = [
        "| Поколение | № особи | Хромосома | b | x | f(x) |",
        "|---:|---:|---|---:|---:|---:|",
    ]
    selected = (
        result.generations
        if generations is None
        else [g for g in result.generations if g.number in generations]
    )
    for generation in selected:
        for index, individual in enumerate(generation.population, start=1):
            lines.append(
                f"| {generation.number} | {index} | `{individual.chromosome}` | "
                f"{individual.decimal} | {_f(individual.x)} | "
                f"{_f(individual.fitness)} |"
            )
    return "\n".join(lines)
