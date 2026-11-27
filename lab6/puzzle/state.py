"""Состояние игры «Пятнашки 3×3» и эвристики.

Состояние — кортеж из 9 чисел: восемь фишек 1..8 и 0 (пустая клетка).
Порядок клеток — построчный, слева направо и сверху вниз.
"""

from __future__ import annotations

from dataclasses import dataclass

State = tuple[int, ...]

GOAL: State = (1, 2, 3, 4, 5, 6, 7, 8, 0)

#: Начальное состояние для демонстрационных экспериментов.
#: Оптимальная стоимость пути до GOAL равна 16.
DEFAULT_START: State = (5, 1, 6, 4, 0, 3, 7, 8, 2)

#: Действия описывают перемещение пустой клетки.
ACTION_TITLES = {
    "U": "вверх",
    "D": "вниз",
    "L": "влево",
    "R": "вправо",
}
INVERSE_ACTION = {"U": "D", "D": "U", "L": "R", "R": "L"}

GOAL_POSITION = {
    tile: (index // 3, index % 3) for index, tile in enumerate(GOAL) if tile
}


def parse_state(text: str) -> State:
    """Разобрать состояние из строки вида "1 2 3 / 4 5 6 / 7 8 0"."""
    numbers = [
        int(token)
        for token in text.replace("/", " ").replace(".", " 0 ").split()
    ]
    if sorted(numbers) != list(range(9)):
        raise ValueError("Состояние должно содержать числа 0..8 без повторов.")
    return tuple(numbers)


def format_state(state: State) -> str:
    """Красивая трёхстрочная запись состояния."""
    rows = [state[index : index + 3] for index in range(0, 9, 3)]
    return "\n".join(" ".join(str(tile) if tile else "." for tile in row) for row in rows)


def compact_state(state: State) -> str:
    return "".join(str(tile) for tile in state)


def blank_index(state: State) -> int:
    return state.index(0)


def neighbors(state: State) -> list[tuple[str, State]]:
    """Все допустимые переходы: действие и новое состояние.

    Действие — это направление перемещения пустой клетки. Порядок
    фиксирован (U, D, L, R), чтобы алгоритмы были воспроизводимы.
    """
    index = state.index(0)
    row, column = divmod(index, 3)
    result: list[tuple[str, State]] = []

    def move(action: str, target: int) -> None:
        cells = list(state)
        cells[index], cells[target] = cells[target], cells[index]
        result.append((action, tuple(cells)))

    if row > 0:
        move("U", index - 3)
    if row < 2:
        move("D", index + 3)
    if column > 0:
        move("L", index - 1)
    if column < 2:
        move("R", index + 1)
    return result


def apply_action(state: State, action: str) -> State:
    for candidate_action, candidate_state in neighbors(state):
        if candidate_action == action:
            return candidate_state
    raise ValueError(f"Действие {action!r} недопустимо в состоянии {state}.")


def apply_actions(state: State, actions: tuple[str, ...] | list[str]) -> State:
    for action in actions:
        state = apply_action(state, action)
    return state


def is_solvable(state: State) -> bool:
    """Критерий чётности числа инверсий для доски 3×3."""
    tiles = [tile for tile in state if tile]
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions % 2 == 0


def manhattan(state: State) -> int:
    """Сумма манхэттенских расстояний фишек до своих целевых клеток."""
    distance = 0
    for index, tile in enumerate(state):
        if not tile:
            continue
        row, column = divmod(index, 3)
        goal_row, goal_column = GOAL_POSITION[tile]
        distance += abs(row - goal_row) + abs(column - goal_column)
    return distance


def misplaced(state: State) -> int:
    """Количество фишек не на своих местах (пустая клетка не считается)."""
    return sum(
        1 for index, tile in enumerate(state) if tile and tile != GOAL[index]
    )


def linear_conflict(state: State) -> int:
    """Манхэттен + 2 за каждую линейную конфликтную пару.

    Пара фишек в одной строке (столбце) уже находится в своей целевой
    строке (столбце), но стоит в обратном порядке. Одной из них придётся
    выйти из строки (столбца), поэтому к оценке добавляется 2 хода.
    """
    conflicts = 0

    for row in range(3):
        tiles = [state[row * 3 + column] for column in range(3)]
        for i in range(3):
            for j in range(i + 1, 3):
                first, second = tiles[i], tiles[j]
                if not first or not second:
                    continue
                if (
                    GOAL_POSITION[first][0] == row
                    and GOAL_POSITION[second][0] == row
                    and GOAL_POSITION[first][1] > GOAL_POSITION[second][1]
                ):
                    conflicts += 1

    for column in range(3):
        tiles = [state[row * 3 + column] for row in range(3)]
        for i in range(3):
            for j in range(i + 1, 3):
                first, second = tiles[i], tiles[j]
                if not first or not second:
                    continue
                if (
                    GOAL_POSITION[first][1] == column
                    and GOAL_POSITION[second][1] == column
                    and GOAL_POSITION[first][0] > GOAL_POSITION[second][0]
                ):
                    conflicts += 1

    return manhattan(state) + 2 * conflicts


HEURISTICS = {
    "manhattan": manhattan,
    "misplaced": misplaced,
    "linear_conflict": linear_conflict,
}


def get_heuristic(name: str):
    try:
        return HEURISTICS[name]
    except KeyError:
        raise ValueError(
            f"Неизвестная эвристика {name!r}. Доступны: {', '.join(HEURISTICS)}."
        ) from None


@dataclass(frozen=True)
class PuzzleProblem:
    """Формальная постановка задачи: S, S0, SG, R, C."""

    start: State
    goal: State = GOAL

    def __post_init__(self) -> None:
        if sorted(self.start) != list(range(9)):
            raise ValueError("Начальное состояние должно быть перестановкой 0..8.")
        if not is_solvable(self.start):
            raise ValueError(
                "Начальное состояние неразрешимо: нечётное число инверсий."
            )

    def successors(self, state: State) -> list[tuple[str, State, int]]:
        """Правила перехода вместе со стоимостью (все ходы стоят 1)."""
        return [(action, nxt, 1) for action, nxt in neighbors(state)]

    def is_goal(self, state: State) -> bool:
        return state == self.goal
