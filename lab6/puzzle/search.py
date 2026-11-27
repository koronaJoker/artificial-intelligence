"""Стратегии поиска в пространстве состояний «Пятнашек».

Реализованы:
- BFS (поиск в ширину);
- DFS (поиск в глубину, итеративный, с ограничением глубины);
- Greedy best-first (жадный поиск);
- A* с манхэттенской эвристикой и линейными конфликтами;
- обратный BFS (от цели к началу);
- двунаправленный BFS (прямой + обратный);
- гибридный A*: обратный BFS строит точные расстояния в подпространстве
  около цели, а прямой A* использует их как эвристику.
"""

from __future__ import annotations

import heapq
import time
from collections import deque
from dataclasses import dataclass, field

from .state import (
    GOAL,
    INVERSE_ACTION,
    State,
    get_heuristic,
    manhattan,
    neighbors,
)


@dataclass
class SearchResult:
    """Результат работы одной стратегии."""

    algorithm: str
    found: bool
    path: tuple[State, ...]
    actions: tuple[str, ...]
    cost: int | None
    expanded: int
    generated: int
    frontier_peak: int
    visited: int
    elapsed: float
    guarantees_optimal: bool
    meeting: State | None = None
    extra: dict[str, object] = field(default_factory=dict)

    @property
    def time_ms(self) -> float:
        return self.elapsed * 1000

    @property
    def path_length(self) -> int:
        return len(self.path) - 1 if self.path else 0


def _reconstruct(
    parent: dict[State, State | None],
    move: dict[State, str],
    goal: State,
) -> tuple[tuple[State, ...], tuple[str, ...]]:
    states = [goal]
    actions: list[str] = []
    current = goal
    while parent[current] is not None:
        actions.append(move[current])
        current = parent[current]  # type: ignore[assignment]
        states.append(current)
    states.reverse()
    actions.reverse()
    return tuple(states), tuple(actions)


def bfs(start: State, goal: State = GOAL) -> SearchResult:
    """Поиск в ширину. Гарантирует кратчайший путь при единичных стоимостях."""
    started = time.perf_counter()
    if start == goal:
        return SearchResult(
            "BFS", True, (start,), (), 0, 0, 0, 1, 1,
            time.perf_counter() - started, True,
        )

    queue: deque[State] = deque([start])
    parent: dict[State, State | None] = {start: None}
    move: dict[State, str] = {}
    expanded = 0
    generated = 0
    frontier_peak = 1

    while queue:
        state = queue.popleft()
        expanded += 1
        for action, nxt in neighbors(state):
            generated += 1
            if nxt in parent:
                continue
            parent[nxt] = state
            move[nxt] = action
            if nxt == goal:
                path, actions = _reconstruct(parent, move, nxt)
                return SearchResult(
                    "BFS", True, path, actions, len(actions), expanded,
                    generated, frontier_peak, len(parent),
                    time.perf_counter() - started, True,
                )
            queue.append(nxt)
        frontier_peak = max(frontier_peak, len(queue))

    return SearchResult(
        "BFS", False, (), (), None, expanded, generated, frontier_peak,
        len(parent), time.perf_counter() - started, True,
    )


def dfs(start: State, goal: State = GOAL, max_depth: int = 100) -> SearchResult:
    """Итеративный поиск в глубину с ограничением глубины.

    Путь не обязан быть кратчайшим; посещённые состояния не повторяются,
    поэтому зацикливание исключено.
    """
    started = time.perf_counter()
    if start == goal:
        return SearchResult(
            "DFS", True, (start,), (), 0, 0, 0, 1, 1,
            time.perf_counter() - started, False,
        )

    stack: list[tuple[State, int]] = [(start, 0)]
    parent: dict[State, State | None] = {start: None}
    move: dict[State, str] = {}
    expanded = 0
    generated = 0
    frontier_peak = 1
    hit_depth_limit = False

    while stack:
        state, depth = stack.pop()
        expanded += 1
        if depth >= max_depth:
            hit_depth_limit = True
            continue
        # Reverse order, чтобы первой раскрывалась ветка U (как в neighbors).
        for action, nxt in reversed(neighbors(state)):
            generated += 1
            if nxt in parent:
                continue
            parent[nxt] = state
            move[nxt] = action
            if nxt == goal:
                path, actions = _reconstruct(parent, move, nxt)
                return SearchResult(
                    "DFS", True, path, actions, len(actions), expanded,
                    generated, frontier_peak, len(parent),
                    time.perf_counter() - started, False,
                    extra={"max_depth": max_depth, "depth_limit_reached": False},
                )
            stack.append((nxt, depth + 1))
        frontier_peak = max(frontier_peak, len(stack))

    return SearchResult(
        "DFS", False, (), (), None, expanded, generated, frontier_peak,
        len(parent), time.perf_counter() - started, False,
        extra={"max_depth": max_depth, "depth_limit_reached": hit_depth_limit},
    )


def greedy(
    start: State,
    goal: State = GOAL,
    heuristic: str = "manhattan",
) -> SearchResult:
    """Жадный поиск: из очереди берётся состояние с минимальным h(s)."""
    started = time.perf_counter()
    h = get_heuristic(heuristic)
    if start == goal:
        return SearchResult(
            "Greedy", True, (start,), (), 0, 0, 0, 1, 1,
            time.perf_counter() - started, False,
            extra={"heuristic": heuristic},
        )

    counter = 0
    heap: list[tuple[int, int, State]] = [(h(start), counter, start)]
    parent: dict[State, State | None] = {start: None}
    move: dict[State, str] = {}
    closed: set[State] = set()
    expanded = 0
    generated = 0
    frontier_peak = 1

    while heap:
        _, _, state = heapq.heappop(heap)
        if state in closed:
            continue
        closed.add(state)
        expanded += 1
        if state == goal:
            path, actions = _reconstruct(parent, move, state)
            return SearchResult(
                "Greedy", True, path, actions, len(actions), expanded,
                generated, frontier_peak, len(parent),
                time.perf_counter() - started, False,
                extra={"heuristic": heuristic},
            )
        for action, nxt in neighbors(state):
            generated += 1
            if nxt not in parent:
                parent[nxt] = state
                move[nxt] = action
                counter += 1
                heapq.heappush(heap, (h(nxt), counter, nxt))
        frontier_peak = max(frontier_peak, len(heap))

    return SearchResult(
        "Greedy", False, (), (), None, expanded, generated, frontier_peak,
        len(parent), time.perf_counter() - started, False,
        extra={"heuristic": heuristic},
    )


def _astar(
    start: State,
    goal: State,
    heuristic_name: str,
    algorithm: str,
    extra: dict[str, object] | None = None,
) -> SearchResult:
    started = time.perf_counter()
    h = get_heuristic(heuristic_name)
    if start == goal:
        return SearchResult(
            algorithm, True, (start,), (), 0, 0, 0, 1, 1,
            time.perf_counter() - started, True,
            extra={"heuristic": heuristic_name, **(extra or {})},
        )

    counter = 0
    g_score: dict[State, int] = {start: 0}
    parent: dict[State, State | None] = {start: None}
    move: dict[State, str] = {}
    closed: set[State] = set()
    heap: list[tuple[int, int, int, State]] = [(h(start), 0, counter, start)]
    expanded = 0
    generated = 0
    frontier_peak = 1

    while heap:
        _, g, _, state = heapq.heappop(heap)
        if state in closed:
            continue
        if g != g_score.get(state):
            continue
        closed.add(state)
        expanded += 1
        if state == goal:
            path, actions = _reconstruct(parent, move, state)
            return SearchResult(
                algorithm, True, path, actions, len(actions), expanded,
                generated, frontier_peak, len(parent),
                time.perf_counter() - started, True,
                extra={"heuristic": heuristic_name, **(extra or {})},
            )
        for action, nxt in neighbors(state):
            generated += 1
            if nxt in closed:
                continue
            new_g = g + 1
            if new_g < g_score.get(nxt, 10**9):
                g_score[nxt] = new_g
                parent[nxt] = state
                move[nxt] = action
                counter += 1
                heapq.heappush(heap, (new_g + h(nxt), new_g, counter, nxt))
        frontier_peak = max(frontier_peak, len(heap))

    return SearchResult(
        algorithm, False, (), (), None, expanded, generated, frontier_peak,
        len(parent), time.perf_counter() - started, True,
        extra={"heuristic": heuristic_name, **(extra or {})},
    )


def a_star(start: State, goal: State = GOAL, heuristic: str = "manhattan") -> SearchResult:
    """A* с выбранной эвристикой. При допустимой эвристике путь оптимален."""
    return _astar(start, goal, heuristic, f"A* ({heuristic})")


def reverse_bfs(start: State, goal: State = GOAL) -> SearchResult:
    """Обратный BFS: поиск от цели к началу, затем разворот пути.

    Граф «Пятнашек» неориентированный (каждый ход обратим), поэтому
    обратный поиск корректно находит путь от start к goal. В отчёте он
    нужен, чтобы показать возможность поиска «от цели».
    """
    started = time.perf_counter()
    backward = bfs(goal, start)
    elapsed = time.perf_counter() - started
    if not backward.found:
        return SearchResult(
            "Обратный BFS", False, (), (), None, backward.expanded,
            backward.generated, backward.frontier_peak, backward.visited,
            elapsed, True,
        )
    path = tuple(reversed(backward.path))
    actions = tuple(INVERSE_ACTION[action] for action in reversed(backward.actions))
    return SearchResult(
        "Обратный BFS", True, path, actions, len(actions), backward.expanded,
        backward.generated, backward.frontier_peak, backward.visited,
        elapsed, True,
        extra={"reverse_path_cost": backward.cost},
    )


def bidirectional_bfs(start: State, goal: State = GOAL) -> SearchResult:
    """Двунаправленный BFS: прямой и обратный фронты встречаются посередине.

    Оба поиска раскрывают состояния слоями. Лучшая найденная встреча
    запоминается, а поиск продолжается, пока сумма глубин не достигнет
    её стоимости, поэтому кратчайший путь не теряется.
    """
    started = time.perf_counter()
    if start == goal:
        return SearchResult(
            "Двунаправленный BFS", True, (start,), (), 0, 0, 0, 1, 1,
            time.perf_counter() - started, True,
        )

    parent_f: dict[State, State | None] = {start: None}
    move_f: dict[State, str] = {}
    parent_b: dict[State, State | None] = {goal: None}
    move_b: dict[State, str] = {}  # для состояния n: (следующее к цели, действие n -> следующее)
    front_f: set[State] = {start}
    front_b: set[State] = {goal}
    depth_f = 0
    depth_b = 0
    expanded = 0
    generated = 0
    frontier_peak = 1
    best_cost: int | None = None
    meeting: State | None = None

    while (
        front_f
        and front_b
        and (best_cost is None or depth_f + depth_b < best_cost)
    ):
        if depth_f <= depth_b:
            new_front: set[State] = set()
            for state in front_f:
                expanded += 1
                for action, nxt in neighbors(state):
                    generated += 1
                    if nxt not in parent_f:
                        parent_f[nxt] = state
                        move_f[nxt] = action
                        new_front.add(nxt)
                    if nxt in parent_b:
                        cost = _forward_distance(nxt, parent_f) + _backward_distance(
                            nxt, parent_b
                        )
                        if best_cost is None or cost < best_cost:
                            best_cost = cost
                            meeting = nxt
            front_f = new_front
            depth_f += 1
        else:
            new_front = set()
            for state in front_b:
                expanded += 1
                for action, nxt in neighbors(state):
                    generated += 1
                    if nxt not in parent_b:
                        parent_b[nxt] = state
                        # action в neighbors — из state в nxt; нам нужно
                        # обратное действие: из nxt в state (к цели).
                        move_b[nxt] = INVERSE_ACTION[action]
                        new_front.add(nxt)
                    if nxt in parent_f:
                        cost = _forward_distance(nxt, parent_f) + _backward_distance(
                            nxt, parent_b
                        )
                        if best_cost is None or cost < best_cost:
                            best_cost = cost
                            meeting = nxt
            front_b = new_front
            depth_b += 1
        frontier_peak = max(frontier_peak, len(front_f) + len(front_b))

    if meeting is None:
        return SearchResult(
            "Двунаправленный BFS", False, (), (), None, expanded, generated,
            frontier_peak, len(parent_f) + len(parent_b) - 1,
            time.perf_counter() - started, True,
        )

    # Прямая часть: start -> meeting.
    forward_states = [meeting]
    forward_actions: list[str] = []
    current = meeting
    while parent_f[current] is not None:
        forward_actions.append(move_f[current])
        current = parent_f[current]  # type: ignore[assignment]
        forward_states.append(current)
    forward_states.reverse()
    forward_actions.reverse()

    # Обратная часть: meeting -> goal.
    backward_actions: list[str] = []
    backward_states: list[State] = [meeting]
    current = meeting
    while parent_b[current] is not None:
        next_state, action = parent_b[current], move_b[current]  # type: ignore[misc]
        backward_actions.append(action)
        current = next_state  # type: ignore[assignment]
        backward_states.append(current)
    path = tuple(forward_states + backward_states[1:])
    actions = tuple(forward_actions + backward_actions)

    return SearchResult(
        "Двунаправленный BFS", True, path, actions, len(actions), expanded,
        generated, frontier_peak, len(parent_f) + len(parent_b) - 1,
        time.perf_counter() - started, True, meeting=meeting,
        extra={"forward_depth": depth_f, "backward_depth": depth_b},
    )


def _forward_distance(
    state: State, parent: dict[State, State | None]
) -> int:
    distance = 0
    current = state
    while parent[current] is not None:
        current = parent[current]  # type: ignore[assignment]
        distance += 1
    return distance


def _backward_distance(
    state: State, parent: dict[State, State | None]
) -> int:
    distance = 0
    current = state
    while parent[current] is not None:
        current = parent[current]  # type: ignore[assignment]
        distance += 1
    return distance


def reverse_distance_table(
    goal: State = GOAL, max_depth: int = 8
) -> dict[State, int]:
    """Точные расстояния до цели для состояний в радиусе max_depth.

    Это обратный BFS от цели. Таблица используется гибридным A* как
    «частное решение» для подпространства вблизи целевого состояния.
    """
    distances: dict[State, int] = {goal: 0}
    frontier: set[State] = {goal}
    for depth in range(max_depth):
        new_frontier: set[State] = set()
        for state in frontier:
            for _, nxt in neighbors(state):
                if nxt not in distances:
                    distances[nxt] = depth + 1
                    new_frontier.add(nxt)
        frontier = new_frontier
        if not frontier:
            break
    return distances


def hybrid_a_star(
    start: State,
    goal: State = GOAL,
    reverse_depth: int = 8,
) -> SearchResult:
    """Гибрид: обратный BFS + прямой A*.

    Обратный BFS заранее вычисляет точные расстояния для состояний
    не дальше reverse_depth от цели. Прямой A* использует:
      h(s) = точное расстояние, если s есть в таблице;
      h(s) = манхэттенская оценка иначе.
    Такой гибрид остаётся оптимальным: обе оценки допустимы.
    """
    started = time.perf_counter()
    table = reverse_distance_table(goal, reverse_depth)
    h_base = manhattan

    def h(state: State) -> int:
        return table[state] if state in table else h_base(state)

    # Локальная копия A* с произвольной функцией h.
    counter = 0
    g_score: dict[State, int] = {start: 0}
    parent: dict[State, State | None] = {start: None}
    move: dict[State, str] = {}
    closed: set[State] = set()
    heap: list[tuple[int, int, int, State]] = [(h(start), 0, counter, start)]
    expanded = 0
    generated = 0
    frontier_peak = 1

    while heap:
        _, g, _, state = heapq.heappop(heap)
        if state in closed:
            continue
        closed.add(state)
        expanded += 1
        if g != g_score.get(state):
            continue
        if state == goal:
            path, actions = _reconstruct(parent, move, state)
            return SearchResult(
                "Гибридный A*", True, path, actions, len(actions), expanded,
                generated, frontier_peak, len(parent),
                time.perf_counter() - started, True,
                extra={
                    "heuristic": "точная таблица + манхэттен",
                    "reverse_depth": reverse_depth,
                    "table_size": len(table),
                },
            )
        for action, nxt in neighbors(state):
            generated += 1
            if nxt in closed:
                continue
            new_g = g + 1
            if new_g < g_score.get(nxt, 10**9):
                g_score[nxt] = new_g
                parent[nxt] = state
                move[nxt] = action
                counter += 1
                heapq.heappush(heap, (new_g + h(nxt), new_g, counter, nxt))
        frontier_peak = max(frontier_peak, len(heap))

    return SearchResult(
        "Гибридный A*", False, (), (), None, expanded, generated,
        frontier_peak, len(parent), time.perf_counter() - started, True,
        extra={
            "heuristic": "точная таблица + манхэттен",
            "reverse_depth": reverse_depth,
            "table_size": len(table),
        },
    )


def path_as_text(result: SearchResult, step_limit: int | None = None) -> str:
    """Текстовая последовательность состояний и действий."""
    if not result.found:
        return f"{result.algorithm}: решение не найдено."
    lines = [
        f"Стратегия: {result.algorithm}",
        f"Стоимость пути: {result.cost}",
        f"Раскрыто узлов: {result.expanded}, сгенерировано: {result.generated}, "
        f"максимум фронта: {result.frontier_peak}",
        f"Время: {result.time_ms:.2f} мс",
        "",
    ]
    states = result.path if step_limit is None else result.path[:step_limit]
    for number, state in enumerate(states):
        pretty = " / ".join(
            " ".join("." if tile == 0 else str(tile) for tile in state[index : index + 3])
            for index in range(0, 9, 3)
        )
        action = "" if number == 0 else f"  ({result.actions[number - 1]})"
        lines.append(f"{number:2d}. {pretty}{action}")
    if len(states) < len(result.path):
        lines.append("...")
    lines.append("")
    lines.append("Действия: " + " ".join(result.actions))
    return "\n".join(lines)
