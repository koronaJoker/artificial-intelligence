"""Лингвистические переменные и функции принадлежности.

Каждый терм задаётся трапециевидной функцией принадлежности четырьмя
точками (a, b, c, d). Треугольная функция получается вырожденным случаем
b == c. Такое представление позволяет хранить все термы одним типом.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Term:
    """Лингвистический терм (нечёткое множество) на числовой шкале."""

    name: str
    points: tuple[float, float, float, float]

    def mu(self, x: float) -> float:
        """Степень принадлежности значения x терму, 0..1."""
        a, b, c, d = self.points
        if x < a or x > d:
            return 0.0
        if b <= x <= c:
            return 1.0
        if x < b:
            return (x - a) / (b - a)
        return (d - x) / (d - c)

    @property
    def vertices(self) -> list[list[float]]:
        """Ключевые точки кривой для отрисовки на клиенте."""
        a, b, c, d = self.points
        return [[a, 0.0], [b, 1.0], [c, 1.0], [d, 0.0]]


@dataclass(frozen=True)
class Variable:
    """Лингвистическая переменная: шкала и набор термов."""

    key: str
    label: str
    rule_label: str
    unit: str
    low: float
    high: float
    terms: tuple[Term, ...]

    def get_term(self, name: str) -> Term:
        for term in self.terms:
            if term.name == name:
                return term
        raise KeyError(f"Терм {name!r} не найден у переменной {self.key!r}")

    def fuzzify(self, x: float) -> dict[str, float]:
        """Фаззификация: степени принадлежности значения всем термам."""
        return {term.name: term.mu(x) for term in self.terms}

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "unit": self.unit,
            "min": self.low,
            "max": self.high,
            "terms": [
                {"name": t.name, "points": list(t.points), "vertices": t.vertices}
                for t in self.terms
            ],
        }
