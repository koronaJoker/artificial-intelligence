"""Тесты ядра генетического алгоритма (стандартная библиотека unittest)."""

from __future__ import annotations

import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

from ga_lab.algorithm import GAConfig, GeneticAlgorithm
from ga_lab.export import save_run
from ga_lab.functions import (
    CHROMOSOME_LENGTH,
    GENOME_COUNT,
    analyze_variant,
    bits_to_decimal,
    decode,
    decimal_to_bits,
    get_variant,
)
from ga_lab.render import render_run


class FunctionTests(unittest.TestCase):
    def test_chromosome_length_is_fixed(self) -> None:
        self.assertEqual(CHROMOSOME_LENGTH, 4)
        self.assertEqual(GENOME_COUNT, 16)

    def test_decode_endpoints_and_middle(self) -> None:
        self.assertAlmostEqual(decode((0, 0, 0, 0)), 0.0)
        self.assertAlmostEqual(decode((1, 1, 1, 1)), 1.0)
        self.assertAlmostEqual(decode((0, 1, 1, 1)), 7 / 15)
        self.assertAlmostEqual(decode(decimal_to_bits(8)), 8 / 15)

    def test_decimal_roundtrip(self) -> None:
        for value in range(GENOME_COUNT):
            self.assertEqual(bits_to_decimal(decimal_to_bits(value)), value)

    def test_variant7_is_gaussian(self) -> None:
        self.assertAlmostEqual(get_variant(7).func(0.5), 1.0)
        analysis = analyze_variant(7)
        self.assertIn(bits_to_decimal(analysis.discrete_best_bits), (7, 8))
        self.assertAlmostEqual(analysis.continuous_best_fitness, 1.0, places=6)
        self.assertAlmostEqual(analysis.continuous_best_x, 0.5, places=5)

    def test_invalid_variant(self) -> None:
        with self.assertRaises(ValueError):
            get_variant(0)
        with self.assertRaises(ValueError):
            get_variant(26)


class AlgorithmTests(unittest.TestCase):
    def test_reproducible_for_same_seed(self) -> None:
        config = GAConfig(seed=233, generations=12)
        first = GeneticAlgorithm(config).run()
        second = GeneticAlgorithm(config).run()
        self.assertEqual(
            [i.bits for i in first.generations[-1].population],
            [i.bits for i in second.generations[-1].population],
        )
        self.assertEqual(first.best.bits, second.best.bits)

    def test_different_seed_changes_population(self) -> None:
        first = GeneticAlgorithm(GAConfig(seed=1, generations=8)).run()
        second = GeneticAlgorithm(GAConfig(seed=2, generations=8)).run()
        self.assertNotEqual(
            [i.bits for i in first.generations[0].population],
            [i.bits for i in second.generations[0].population],
        )

    def test_all_population_sizes_run(self) -> None:
        for size in range(2, 21):
            with self.subTest(size=size):
                result = GeneticAlgorithm(
                    GAConfig(population_size=size, generations=6, seed=7)
                ).run()
                self.assertEqual(len(result.generations), 6)
                self.assertEqual(len(result.final_population), size)

    def test_odd_population_copies_last_parent(self) -> None:
        result = GeneticAlgorithm(
            GAConfig(population_size=5, generations=2, seed=3)
        ).run()
        step = result.generations[0].step
        self.assertIsNotNone(step)
        self.assertIsNone(step.pairs[-1].parent2_index)
        self.assertEqual(len(step.next_population), 5)

    def test_no_crossover_when_probability_zero(self) -> None:
        result = GeneticAlgorithm(
            GAConfig(
                population_size=6,
                crossover_probability=0.0,
                mutation_probability=0.2,
                generations=10,
                seed=11,
            )
        ).run()
        for generation in result.generations[:-1]:
            for pair in generation.step.pairs:
                self.assertFalse(pair.crossover)
                self.assertIsNone(pair.point)

    def test_no_mutation_when_probability_zero(self) -> None:
        result = GeneticAlgorithm(
            GAConfig(mutation_probability=0.0, generations=10, seed=5)
        ).run()
        flips = [
            flip
            for generation in result.generations
            if generation.step
            for pair in generation.step.pairs
            for child in pair.children
            for flip in child.mutations
        ]
        self.assertEqual(flips, [])

    def test_mutation_probability_one_flips_every_bit(self) -> None:
        result = GeneticAlgorithm(
            GAConfig(
                population_size=2,
                crossover_probability=0.0,
                mutation_probability=1.0,
                elitism=0,
                generations=2,
                seed=9,
            )
        ).run()
        step = result.generations[0].step
        for pair in step.pairs:
            for child in pair.children:
                self.assertEqual(len(child.mutations), 4)

    def test_elitism_keeps_best(self) -> None:
        result = GeneticAlgorithm(
            GAConfig(
                population_size=4,
                crossover_probability=1.0,
                mutation_probability=0.3,
                elitism=1,
                generations=30,
                seed=233,
            )
        ).run()
        maxima = [generation.stats.maximum for generation in result.generations]
        self.assertEqual(maxima, sorted(maxima))
        self.assertGreaterEqual(result.best.fitness, maxima[0])

    def test_best_is_really_best_over_generations(self) -> None:
        result = GeneticAlgorithm(GAConfig(generations=30, seed=233)).run()
        all_fitness = [
            individual.fitness
            for generation in result.generations
            for individual in generation.population
        ]
        self.assertAlmostEqual(result.best.fitness, max(all_fitness))

    def test_problem_is_solved_by_standard_parameters(self) -> None:
        result = GeneticAlgorithm(GAConfig(generations=30, seed=233)).run()
        self.assertAlmostEqual(
            result.best.fitness,
            result.analysis.discrete_best_fitness,
            places=12,
        )
        self.assertIn(result.best.decimal, (7, 8))

    def test_invalid_configuration(self) -> None:
        for invalid in (
            {"population_size": 1},
            {"population_size": 21},
            {"crossover_probability": -0.1},
            {"crossover_probability": 1.1},
            {"mutation_probability": -0.1},
            {"mutation_probability": 1.1},
            {"generations": 0},
            {"elitism": 2},
            {"variant": 0},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                GAConfig(**invalid)


class LogAndExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.result = GeneticAlgorithm(
            GAConfig(generations=30, seed=233)
        ).run()

    def test_log_has_required_sections(self) -> None:
        log = render_run(self.result)
        for fragment in (
            "Поколение: 1",
            "Популяция:",
            "Селекция",
            "Кроссовер",
            "точка кроссовера",
            "Мутация",
            "Максимальный fitness",
            "Минимальный fitness",
            "Средний fitness",
            "ИТОГОВЫЙ РЕЗУЛЬТАТ",
            "x* =",
            "f(x*) =",
        ):
            self.assertIn(fragment, log)
        self.assertIn("изменён с", log)

    def test_log_contains_all_generations(self) -> None:
        log = render_run(self.result)
        for number in range(1, 31):
            self.assertIn(f"Поколение: {number}\n", log)

    def test_export_creates_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            paths = save_run(self.result, Path(directory))
            for key in ("log", "stats", "evolution", "summary"):
                self.assertTrue(paths[key].exists(), key)

            with paths["summary"].open(encoding="utf-8") as handle:
                summary = json.load(handle)
            self.assertIn(summary["best"]["decimal"], (7, 8))
            self.assertEqual(summary["config"]["chromosome_length"], 4)

            with paths["stats"].open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.reader(handle, delimiter=";"))
            self.assertEqual(len(rows), 31)  # заголовок + 30 поколений

            with paths["evolution"].open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                rows = list(csv.reader(handle, delimiter=";"))
            self.assertEqual(len(rows), 1 + 30 * 4)

    def test_all_variants_produce_finite_fitness(self) -> None:
        for variant in range(1, 26):
            with self.subTest(variant=variant):
                result = GeneticAlgorithm(
                    GAConfig(variant=variant, generations=5, seed=1)
                ).run()
                for generation in result.generations:
                    self.assertTrue(math.isfinite(generation.stats.maximum))
                    self.assertTrue(math.isfinite(generation.stats.mean))


if __name__ == "__main__":
    unittest.main()
