"""База знаний: переменные, термы и правила нечёткого вывода."""

from __future__ import annotations

from dataclasses import dataclass

from .terms import Term, Variable

# ---------------------------------------------------------------------------
# Входные лингвистические переменные
# ---------------------------------------------------------------------------

LOAD = Variable(
    key="load",
    label="Загрузка канала",
    rule_label="загрузка канала",
    unit="%",
    low=0,
    high=100,
    terms=(
        Term("низкая", (0, 0, 25, 45)),
        Term("средняя", (30, 50, 50, 70)),
        Term("высокая", (55, 75, 100, 100)),
    ),
)

DELAY = Variable(
    key="delay",
    label="Задержка",
    rule_label="задержка",
    unit="мс",
    low=0,
    high=200,
    terms=(
        Term("малая", (0, 0, 20, 45)),
        Term("средняя", (30, 80, 80, 130)),
        Term("большая", (110, 160, 200, 200)),
    ),
)

ERRORS = Variable(
    key="errors",
    label="Доля ошибок передачи",
    rule_label="доля ошибок",
    unit="%",
    low=0,
    high=10,
    terms=(
        Term("низкая", (0, 0, 1, 2.5)),
        Term("средняя", (2, 4, 4, 6)),
        Term("высокая", (5, 7.5, 10, 10)),
    ),
)

VARIABLES: dict[str, Variable] = {
    LOAD.key: LOAD,
    DELAY.key: DELAY,
    ERRORS.key: ERRORS,
}

# ---------------------------------------------------------------------------
# Выходная лингвистическая переменная
# ---------------------------------------------------------------------------

STATE = Variable(
    key="state",
    label="Состояние сети",
    rule_label="состояние сети",
    unit="/ 100",
    low=0,
    high=100,
    terms=(
        Term("нормальное", (0, 0, 20, 40)),
        Term("перегруженное", (35, 50, 50, 65)),
        Term("критическое", (60, 80, 100, 100)),
    ),
)

OUTPUT_STEP = 0.25  # шаг дискретизации при дефаззификации центроидом


# ---------------------------------------------------------------------------
# Правила нечёткого вывода
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Condition:
    variable: str
    term: str


@dataclass(frozen=True)
class Rule:
    id: int
    antecedents: tuple[Condition, ...]
    connector: str
    consequent: str
    weight: float = 1.0


RULES: tuple[Rule, ...] = (
    Rule(1, (Condition("load", "низкая"), Condition("delay", "малая")), "AND", "нормальное", 1.0),
    Rule(2, (Condition("load", "низкая"), Condition("delay", "средняя")), "AND", "нормальное", 0.7),
    Rule(3, (Condition("load", "низкая"), Condition("delay", "большая")), "AND", "перегруженное", 0.9),
    Rule(4, (Condition("delay", "малая"), Condition("errors", "низкая")), "AND", "нормальное", 0.9),
    Rule(5, (Condition("load", "средняя"), Condition("delay", "средняя")), "AND", "перегруженное", 1.0),
    Rule(6, (Condition("load", "средняя"), Condition("delay", "малая")), "AND", "нормальное", 0.7),
    Rule(7, (Condition("load", "средняя"), Condition("delay", "большая")), "AND", "перегруженное", 0.9),
    Rule(8, (Condition("load", "высокая"), Condition("delay", "малая")), "AND", "перегруженное", 0.8),
    Rule(9, (Condition("load", "высокая"), Condition("delay", "средняя")), "AND", "перегруженное", 1.0),
    Rule(10, (Condition("load", "высокая"), Condition("delay", "большая")), "AND", "перегруженное", 1.0),
    Rule(11, (Condition("load", "высокая"), Condition("errors", "высокая")), "AND", "критическое", 1.0),
    Rule(12, (Condition("load", "средняя"), Condition("errors", "высокая")), "AND", "критическое", 1.0),
    Rule(13, (Condition("errors", "высокая"),), "AND", "критическое", 0.9),
    Rule(14, (Condition("delay", "большая"), Condition("errors", "высокая")), "OR", "перегруженное", 0.5),
    Rule(15, (Condition("load", "средняя"), Condition("errors", "средняя")), "AND", "перегруженное", 0.6),
    Rule(16, (Condition("load", "высокая"), Condition("errors", "средняя")), "AND", "перегруженное", 0.8),
    Rule(17, (Condition("load", "низкая"), Condition("errors", "средняя")), "AND", "нормальное", 0.5),
)


def rule_text(rule: Rule) -> str:
    """Текст правила в виде «ЕСЛИ ... ТО ...»."""
    joiner = " ИЛИ " if rule.connector == "OR" else " И "
    parts = [
        f"{VARIABLES[c.variable].rule_label} = {c.term}" for c in rule.antecedents
    ]
    return f"ЕСЛИ {joiner.join(parts)} ТО {STATE.rule_label} = {rule.consequent}"
