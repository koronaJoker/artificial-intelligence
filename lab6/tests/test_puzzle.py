"""Тесты пространства состояний, эвристик и стратегий поиска."""

from __future__ import annotations

import csv
import json
import random
import tempfile
import unittest
from pathlib import Path

from puzzle.experiments import run_experiments, save_results, validate_result
from puzzle.graph import explore_graph
from puzzle.search import (
    a_star,
    bfs,
    bidirectional_bfs,
    dfs,
    greedy,
    hybrid_a_star,
    reverse_bfs,
    reverse_distance_table,
)
from puzzle.state import (
    DEFAULT_START,
    GOAL,
    apply_action,
    apply_actions,
    format_state,
    is_solvable,
    linear_conflict,
    manhattan,
    misplaced,
    neighbors,
    parse_state,
)


class StateTests(unittest.TestCase):
    def test_goal_heuristics_are_zero(self) -> None:
        self.assertEqual(manhattan(GOAL), 0)
        self.assertEqual(misplaced(GOAL), 0)
        self.assertEqual(linear_conflict(GOAL), 0)

    def test_start_heuristics(self) -> None:
        self.assertEqual(manhattan(DEFAULT_START), 8)
        self.assertEqual(misplaced(DEFAULT_START), 5)
        self.assertEqual(linear_conflict(DEFAULT_START), 10)

    def test_neighbors_are_reversible(self) -> None:
        for action, nxt in neighbors(DEFAULT_START):
            inverse = {"U": "D", "D": "U", "L": "R", "R": "L"}[action]
            self.assertEqual(apply_action(nxt, inverse), DEFAULT_START)

    def test_solvability(self) -> None:
        self.assertTrue(is_solvable(DEFAULT_START))
        self.assertTrue(is_solvable(GOAL))
        # Одна транспозиция делает состояние неразрешимым.
        self.assertFalse(is_solvable((2, 1, 3, 4, 5, 6, 7, 8, 0)))

    def test_parse_and_format(self) -> None:
        text = "5 1 6 / 4 0 3 / 7 8 2"
        state = parse_state(text)
        self.assertEqual(state, DEFAULT_START)
        self.assertEqual(parse_state(format_state(state)), state)

    def test_parse_rejects_duplicates(self) -> None:
        with self.assertRaises(ValueError):
            parse_state("1 1 3 / 4 5 6 / 7 8 0")

    def test_heuristics_are_admissible(self) -> None:
        rng = random.Random(7)
        for _ in range(6):
            state = GOAL
            previous = None
            for _ in range(rng.randint(4, 14)):
                options = [(a, n) for a, n in neighbors(state) if n != previous]
                _, nxt = rng.choice(options)
                previous, state = state, nxt
            optimal = a_star(state).cost
            self.assertLessEqual(manhattan(state), optimal)
            self.assertLessEqual(misplaced(state), optimal)
            self.assertLessEqual(linear_conflict(state), optimal)


class SearchTests(unittest.TestCase):
    def test_bfs_finds_optimal_path(self) -> None:
        result = bfs(DEFAULT_START)
        self.assertTrue(result.found)
        self.assertEqual(result.cost, 16)
        self.assertTrue(validate_result(result, DEFAULT_START))

    def test_all_main_strategies_find_valid_paths(self) -> None:
        results = [
            dfs(DEFAULT_START, max_depth=100),
            greedy(DEFAULT_START),
            a_star(DEFAULT_START),
            a_star(DEFAULT_START, heuristic="linear_conflict"),
            reverse_bfs(DEFAULT_START),
            bidirectional_bfs(DEFAULT_START),
            hybrid_a_star(DEFAULT_START),
        ]
        for result in results:
            with self.subTest(algorithm=result.algorithm):
                self.assertTrue(result.found)
                self.assertTrue(validate_result(result, DEFAULT_START))
                self.assertEqual(result.path[0], DEFAULT_START)
                self.assertEqual(result.path[-1], GOAL)

    def test_optimal_strategies_have_equal_cost(self) -> None:
        expected = a_star(DEFAULT_START).cost
        for result in (
            bfs(DEFAULT_START),
            a_star(DEFAULT_START, heuristic="misplaced"),
            a_star(DEFAULT_START, heuristic="linear_conflict"),
            reverse_bfs(DEFAULT_START),
            bidirectional_bfs(DEFAULT_START),
            hybrid_a_star(DEFAULT_START),
        ):
            with self.subTest(algorithm=result.algorithm):
                self.assertEqual(result.cost, expected)

    def test_dfs_is_not_optimal_here(self) -> None:
        result = dfs(DEFAULT_START, max_depth=100)
        self.assertTrue(result.found)
        self.assertGreater(result.cost, 16)

    def test_greedy_tradeoff(self) -> None:
        result = greedy(DEFAULT_START)
        self.assertTrue(result.found)
        self.assertGreater(result.cost, 16)
        self.assertLess(result.expanded, bfs(DEFAULT_START).expanded)

    def test_linear_conflict_reduces_nodes(self) -> None:
        manhattan_result = a_star(DEFAULT_START, heuristic="manhattan")
        linear_result = a_star(DEFAULT_START, heuristic="linear_conflict")
        self.assertLess(linear_result.expanded, manhattan_result.expanded)

    def test_bidirectional_matches_astar_on_random_states(self) -> None:
        rng = random.Random(19)
        for _ in range(8):
            state = GOAL
            previous = None
            for _ in range(rng.randint(8, 18)):
                options = [(a, n) for a, n in neighbors(state) if n != previous]
                _, nxt = rng.choice(options)
                previous, state = state, nxt
            optimal = a_star(state)
            bidirectional = bidirectional_bfs(state)
            self.assertEqual(bidirectional.cost, optimal.cost, state)
            self.assertTrue(validate_result(bidirectional, state))

    def test_reverse_and_hybrid_on_random_states(self) -> None:
        rng = random.Random(23)
        for _ in range(5):
            state = GOAL
            previous = None
            for _ in range(rng.randint(6, 14)):
                options = [(a, n) for a, n in neighbors(state) if n != previous]
                _, nxt = rng.choice(options)
                previous, state = state, nxt
            optimal = a_star(state)
            self.assertEqual(reverse_bfs(state).cost, optimal.cost)
            hybrid = hybrid_a_star(state, reverse_depth=8)
            self.assertEqual(hybrid.cost, optimal.cost)
            self.assertTrue(validate_result(hybrid, state))

    def test_reverse_distance_table(self) -> None:
        table = reverse_distance_table(GOAL, max_depth=8)
        self.assertEqual(table[GOAL], 0)
        self.assertEqual(len(table), 268)
        for state, distance in table.items():
            self.assertLessEqual(manhattan(state), distance)
            self.assertLessEqual(distance, 8)

    def test_graph_exploration(self) -> None:
        nodes, edges, depth = explore_graph(DEFAULT_START, max_depth=3)
        self.assertEqual(len(nodes), 21)
        self.assertEqual(len(edges), 20)
        self.assertEqual(depth[DEFAULT_START], 0)
        self.assertEqual(max(depth.values()), 3)

    def test_actions_replay(self) -> None:
        result = a_star(DEFAULT_START)
        self.assertEqual(apply_actions(DEFAULT_START, result.actions), GOAL)


class ExportTests(unittest.TestCase):
    def test_experiment_suite_and_files(self) -> None:
        results = run_experiments(DEFAULT_START, repeats=1)
        self.assertEqual(len(results), 9)
        optimal = next(r for r in results if r.algorithm == "A* (manhattan)")
        self.assertEqual(optimal.cost, 16)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            save_results(results, DEFAULT_START, output, repeats=1, make_plots=False)
            for name in ("results.csv", "summary.json", "paths.txt", "summary.md", "state_graph.dot"):
                self.assertTrue((output / name).exists(), name)

            with (output / "results.csv").open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle, delimiter=";"))
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["algorithm"], "BFS")

            summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["optimal_cost"], 16)
            self.assertEqual(len(summary["results"]), 9)

            paths = (output / "paths.txt").read_text(encoding="utf-8")
            self.assertIn("Стратегия: A* (manhattan)", paths)
            self.assertIn("Действия:", paths)


if __name__ == "__main__":
    unittest.main()
