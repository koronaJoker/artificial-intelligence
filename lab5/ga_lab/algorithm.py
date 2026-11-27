"""Ядро генетического алгоритма.

Реализация намеренно не использует сторонние библиотеки: все операторы
(селекция, кроссовер, мутация, элитизм) видны в коде и воспроизводимы
по seed. Длина хромосомы L = 4 зафиксирована заданием.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .functions import (
    CHROMOSOME_LENGTH,
    GENOME_COUNT,
    FunctionAnalysis,
    analyze_variant,
    bits_to_decimal,
    bits_to_string,
    decode,
    get_variant,
)


@dataclass(frozen=True)
class Individual:
    """Особь популяции: хромосома и её приспособленность."""

    bits: tuple[int, ...]
    fitness: float

    @property
    def chromosome(self) -> str:
        return bits_to_string(self.bits)

    @property
    def decimal(self) -> int:
        return bits_to_decimal(self.bits)

    @property
    def x(self) -> float:
        return decode(self.bits)


@dataclass(frozen=True)
class PopulationStats:
    """Статистика одного поколения."""

    minimum: float
    maximum: float
    mean: float
    std: float
    best_index: int  # 1-based
    unique: int

    @property
    def spread(self) -> float:
        return self.maximum - self.minimum


@dataclass(frozen=True)
class BitFlip:
    """Одно срабатывание мутации."""

    individual_index: int  # 1-based номер потомка в новой популяции
    bit_number: int  # 1-based, слева направо
    old: int
    new: int


@dataclass
class ChildRecord:
    """Потомок и история его получения."""

    index: int  # 1-based
    individual: Individual
    crossover_bits: tuple[int, ...]  # хромосома после кроссовера, до мутации
    parent1_index: int
    parent2_index: int | None
    crossover: bool
    point: int | None
    mutations: list[BitFlip] = field(default_factory=list)
    replaced_by_elite: bool = False

    @property
    def crossover_chromosome(self) -> str:
        return bits_to_string(self.crossover_bits)


@dataclass(frozen=True)
class PairRecord:
    """Одна пара родителей и полученные от неё потомки."""

    number: int
    parent1_index: int
    parent2_index: int | None
    parent1: Individual
    parent2: Individual | None
    crossover: bool
    point: int | None
    children: tuple[ChildRecord, ...]


@dataclass(frozen=True)
class ElitismRecord:
    """Перенос лучшей особи в новое поколение."""

    enabled: bool
    applied: bool
    best_parent_index: int
    best_parent: Individual
    target_index: int | None = None
    discarded: Individual | None = None
    discarded_mutations: tuple[BitFlip, ...] = ()


@dataclass(frozen=True)
class StepRecord:
    """Операторы, породившие следующее поколение."""

    generation: int
    pairs: tuple[PairRecord, ...]
    elitism: ElitismRecord | None
    next_population: tuple[Individual, ...]


@dataclass(frozen=True)
class Generation:
    """Поколение: популяция, статистика и переход к следующему."""

    number: int
    population: tuple[Individual, ...]
    stats: PopulationStats
    step: StepRecord | None = None


@dataclass(frozen=True)
class GAConfig:
    """Параметры генетического алгоритма."""

    population_size: int = 4
    crossover_probability: float = 0.8
    mutation_probability: float = 0.05
    generations: int = 30
    tournament_size: int = 2
    elitism: int = 1
    seed: int | None = None
    variant: int = 7
    collect_history: bool = True

    def __post_init__(self) -> None:
        if not 2 <= self.population_size <= 20:
            raise ValueError("Размер популяции N должен быть от 2 до 20.")
        if not 0.0 <= self.crossover_probability <= 1.0:
            raise ValueError("Вероятность кроссовера pc должна быть от 0 до 1.")
        if not 0.0 <= self.mutation_probability <= 1.0:
            raise ValueError("Вероятность мутации pm должна быть от 0 до 1.")
        if self.generations < 1:
            raise ValueError("Количество поколений G должно быть не меньше 1.")
        if self.tournament_size < 1:
            raise ValueError("Размер турнира должен быть не меньше 1.")
        if self.elitism not in (0, 1):
            raise ValueError("Элитизм: 0 (выключен) или 1 (лучшая особь).")
        if self.variant not in range(1, 26):
            raise ValueError("Номер варианта должен быть от 1 до 25.")


@dataclass(frozen=True)
class RunResult:
    """Полный результат одного запуска алгоритма."""

    config: GAConfig
    analysis: FunctionAnalysis
    generations: tuple[Generation, ...]
    best: Individual
    best_generation: int
    seed_used: int | None

    @property
    def final_population(self) -> tuple[Individual, ...]:
        return self.generations[-1].population

    @property
    def stats_rows(self) -> tuple[PopulationStats, ...]:
        return tuple(generation.stats for generation in self.generations)


class GeneticAlgorithm:
    """Пошаговая реализация «классического» ГА с турнирной селекцией."""

    def __init__(self, config: GAConfig) -> None:
        self.config = config
        self.variant = get_variant(config.variant)
        self._rng = random.Random(config.seed)
        self._cache: dict[tuple[int, ...], float] = {}

    # ------------------------------------------------------------------
    # Оценка и начальная популяция
    # ------------------------------------------------------------------
    def _evaluate(self, bits: tuple[int, ...]) -> Individual:
        if bits not in self._cache:
            self._cache[bits] = self.variant.func(decode(bits))
        return Individual(bits, self._cache[bits])

    def _initial_population(self) -> list[Individual]:
        length = CHROMOSOME_LENGTH
        return [
            self._evaluate(tuple(self._rng.randrange(2) for _ in range(length)))
            for _ in range(self.config.population_size)
        ]

    # ------------------------------------------------------------------
    # Операторы
    # ------------------------------------------------------------------
    def _select(self, population: list[Individual]) -> int:
        """Турнирная селекция: из k случайных особей побеждает сильнейшая."""
        contenders = [
            self._rng.randrange(len(population))
            for _ in range(self.config.tournament_size)
        ]
        winner = contenders[0]
        for index in contenders[1:]:
            if population[index].fitness > population[winner].fitness:
                winner = index
        return winner

    def _crossover(
        self, parent1: tuple[int, ...], parent2: tuple[int, ...]
    ) -> tuple[tuple[int, ...], tuple[int, ...], int]:
        """Одноточечный кроссовер. Точка — число генов слева от разрыва."""
        point = self._rng.randint(1, CHROMOSOME_LENGTH - 1)
        child1 = parent1[:point] + parent2[point:]
        child2 = parent2[:point] + parent1[point:]
        return child1, child2, point

    def _mutate(
        self, bits: tuple[int, ...], child_index: int
    ) -> tuple[tuple[int, ...], list[BitFlip]]:
        """Побитовая мутация: каждый ген меняется с вероятностью pm."""
        result = list(bits)
        events: list[BitFlip] = []
        for position in range(CHROMOSOME_LENGTH):
            if self._rng.random() < self.config.mutation_probability:
                old = result[position]
                result[position] = 1 - old
                events.append(
                    BitFlip(
                        individual_index=child_index,
                        bit_number=position + 1,
                        old=old,
                        new=result[position],
                    )
                )
        return tuple(result), events

    def _make_child(
        self,
        bits: tuple[int, ...],
        index: int,
        parent1_index: int,
        parent2_index: int | None,
        crossover: bool,
        point: int | None,
    ) -> ChildRecord:
        mutated, events = self._mutate(bits, index)
        return ChildRecord(
            index=index,
            individual=self._evaluate(mutated),
            crossover_bits=bits,
            parent1_index=parent1_index,
            parent2_index=parent2_index,
            crossover=crossover,
            point=point,
            mutations=events,
        )

    def _reproduce(self, population: list[Individual], generation: int) -> StepRecord:
        """Селекция → кроссовер → мутация → (элитизм)."""
        size = len(population)
        pairs: list[PairRecord] = []
        children: list[ChildRecord] = []

        for start in range(0, size, 2):
            parent1_index = self._select(population)
            pair_number = len(pairs) + 1

            if start + 1 < size:
                parent2_index = self._select(population)
                parent1 = population[parent1_index]
                parent2 = population[parent2_index]
                do_crossover = self._rng.random() < self.config.crossover_probability
                point: int | None = None

                if do_crossover:
                    bits1, bits2, point = self._crossover(
                        parent1.bits, parent2.bits
                    )
                else:
                    bits1, bits2 = parent1.bits, parent2.bits

                child1 = self._make_child(
                    bits1,
                    len(children) + 1,
                    parent1_index + 1,
                    parent2_index + 1,
                    do_crossover,
                    point,
                )
                children.append(child1)
                child2 = self._make_child(
                    bits2,
                    len(children) + 1,
                    parent1_index + 1,
                    parent2_index + 1,
                    do_crossover,
                    point,
                )
                children.append(child2)
                pairs.append(
                    PairRecord(
                        number=pair_number,
                        parent1_index=parent1_index + 1,
                        parent2_index=parent2_index + 1,
                        parent1=parent1,
                        parent2=parent2,
                        crossover=do_crossover,
                        point=point,
                        children=(child1, child2),
                    )
                )
            else:
                # Нечётный размер популяции: последняя особь копируется.
                parent1 = population[parent1_index]
                child = self._make_child(
                    parent1.bits,
                    len(children) + 1,
                    parent1_index + 1,
                    None,
                    False,
                    None,
                )
                children.append(child)
                pairs.append(
                    PairRecord(
                        number=pair_number,
                        parent1_index=parent1_index + 1,
                        parent2_index=None,
                        parent1=parent1,
                        parent2=None,
                        crossover=False,
                        point=None,
                        children=(child,),
                    )
                )

        next_population = [child.individual for child in children]

        elitism_record: ElitismRecord | None = None
        if self.config.elitism:
            best_parent_index = max(
                range(size), key=lambda index: population[index].fitness
            )
            worst_child_index = min(
                range(size), key=lambda index: next_population[index].fitness
            )
            best_parent = population[best_parent_index]
            worst_child = next_population[worst_child_index]
            applied = best_parent.fitness > worst_child.fitness

            if applied:
                next_population[worst_child_index] = best_parent
                children[worst_child_index].replaced_by_elite = True

            elitism_record = ElitismRecord(
                enabled=True,
                applied=applied,
                best_parent_index=best_parent_index + 1,
                best_parent=best_parent,
                target_index=worst_child_index + 1 if applied else None,
                discarded=worst_child if applied else None,
                discarded_mutations=tuple(children[worst_child_index].mutations)
                if applied
                else (),
            )

        return StepRecord(
            generation=generation,
            pairs=tuple(pairs),
            elitism=elitism_record,
            next_population=tuple(next_population),
        )

    # ------------------------------------------------------------------
    # Запуск
    # ------------------------------------------------------------------
    @staticmethod
    def _stats(population: list[Individual]) -> PopulationStats:
        values = [individual.fitness for individual in population]
        best_index = max(range(len(population)), key=lambda i: values[i])
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / len(values)
        return PopulationStats(
            minimum=min(values),
            maximum=max(values),
            mean=mean,
            std=math.sqrt(variance),
            best_index=best_index + 1,
            unique=len({individual.bits for individual in population}),
        )

    def run(self) -> RunResult:
        population = self._initial_population()
        history: list[Generation] = []
        best = max(population, key=lambda individual: individual.fitness)
        best_generation = 1

        for number in range(1, self.config.generations + 1):
            stats = self._stats(population)
            step = None
            if number < self.config.generations:
                step = self._reproduce(population, number)

            if stats.maximum > best.fitness:
                best = population[stats.best_index - 1]
                best_generation = number

            history.append(
                Generation(
                    number=number,
                    population=tuple(population) if self.config.collect_history else (),
                    stats=stats,
                    step=step if self.config.collect_history else None,
                )
            )

            if step is not None:
                population = list(step.next_population)

        return RunResult(
            config=self.config,
            analysis=analyze_variant(self.config.variant),
            generations=tuple(history),
            best=best,
            best_generation=best_generation,
            seed_used=self.config.seed,
        )
