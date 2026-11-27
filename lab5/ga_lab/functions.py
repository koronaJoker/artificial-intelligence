"""Целевые функции вариантов лабораторной работы.

Все функции определены на отрезке x ∈ [0, 1]. Вариант выбирается по номеру
из таблицы задания; по умолчанию используется вариант 7.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

#: Длина хромосомы фиксирована заданием.
CHROMOSOME_LENGTH = 4

#: Количество различных хромосом при L = 4.
GENOME_COUNT = 1 << CHROMOSOME_LENGTH  # 16


@dataclass(frozen=True)
class Variant:
    """Описание варианта целевой функции."""

    number: int
    title: str
    latex: str
    func: Callable[[float], float]


def _f1(x: float) -> float:
    return x * math.sin(6 * math.pi * x) + 0.5 * math.cos(4 * math.pi * x) + 1


def _f2(x: float) -> float:
    return math.exp(-x) * math.sin(5 * math.pi * x)


def _f3(x: float) -> float:
    return math.sin(4 * math.pi * x) ** 2 + 0.3 * x


def _f4(x: float) -> float:
    return x * math.cos(3 * math.pi * x) + 0.2


def _f5(x: float) -> float:
    return math.sqrt(x) * math.sin(8 * math.pi * x) + 1


def _f6(x: float) -> float:
    return math.cos(5 * math.pi * x) + x**2


def _f7(x: float) -> float:
    return math.exp(-((x - 0.5) ** 2))


def _f8(x: float) -> float:
    return 1 - abs(2 * x - 1)


def _f9(x: float) -> float:
    return x * (1 - x) * math.sin(10 * math.pi * x) + 1


def _f10(x: float) -> float:
    return math.sin(2 * math.pi * x) + 0.5 * math.sin(5 * math.pi * x) + 1


def _f11(x: float) -> float:
    return math.exp(-10 * x) + 0.5 * x


def _f12(x: float) -> float:
    return x * math.sin(10 * x)


def _f13(x: float) -> float:
    return 0.5 * math.cos(6 * math.pi * x) + x**3


def _f14(x: float) -> float:
    return abs(x - 0.3) * math.sin(4 * math.pi * x) + 1


def _f15(x: float) -> float:
    return math.exp(-(x**2)) * math.cos(3 * math.pi * x)


def _f16(x: float) -> float:
    return math.sin(3 * math.pi * x) + 0.2 * x**2


def _f17(x: float) -> float:
    return x * math.log(x + 1) + 1


def _f18(x: float) -> float:
    return math.sin(6 * math.pi * x**2) + 1


def _f19(x: float) -> float:
    return (1 - x) * math.sin(5 * math.pi * x) + 1


def _f20(x: float) -> float:
    return math.exp(-5 * abs(x - 0.5))


def _f21(x: float) -> float:
    return x**2 * math.cos(5 * math.pi * x) + 1


def _f22(x: float) -> float:
    return math.sin(7 * math.pi * x) + 0.5 * math.cos(3 * math.pi * x) + 1


def _f23(x: float) -> float:
    return x**3 - 2 * x**2 + 0.5 * math.sin(4 * math.pi * x) + 1


def _f24(x: float) -> float:
    return math.exp(-2 * x) * math.sin(4 * math.pi * x) + 1


def _f25(x: float) -> float:
    return 0.7 * math.cos(8 * math.pi * x) + 0.3 * x


VARIANTS: dict[int, Variant] = {
    1: Variant(1, "Произведение x на синус", r"x\sin(6\pi x)+0.5\cos(4\pi x)+1", _f1),
    2: Variant(2, "Затухающий синус", r"e^{-x}\sin(5\pi x)", _f2),
    3: Variant(3, "Квадрат синуса", r"\sin^2(4\pi x)+0.3x", _f3),
    4: Variant(4, "Косинус с линейным членом", r"x\cos(3\pi x)+0.2", _f4),
    5: Variant(5, "Корень и синус", r"\sqrt{x}\sin(8\pi x)+1", _f5),
    6: Variant(6, "Косинус и парабола", r"\cos(5\pi x)+x^2", _f6),
    7: Variant(7, "Гауссова функция", r"e^{-(x-0.5)^2}", _f7),
    8: Variant(8, "Треугольная функция", r"1-|2x-1|", _f8),
    9: Variant(9, "Парабола и синус", r"x(1-x)\sin(10\pi x)+1", _f9),
    10: Variant(10, "Сумма синусов", r"\sin(2\pi x)+0.5\sin(5\pi x)+1", _f10),
    11: Variant(11, "Экспонента и линейный член", r"e^{-10x}+0.5x", _f11),
    12: Variant(12, "Произведение x на синус", r"x\sin(10x)", _f12),
    13: Variant(13, "Косинус и куб", r"0.5\cos(6\pi x)+x^3", _f13),
    14: Variant(14, "Модуль и синус", r"|x-0.3|\sin(4\pi x)+1", _f14),
    15: Variant(15, "Гауссиана и косинус", r"e^{-x^2}\cos(3\pi x)", _f15),
    16: Variant(16, "Синус и парабола", r"\sin(3\pi x)+0.2x^2", _f16),
    17: Variant(17, "Логарифм", r"x\ln(x+1)+1", _f17),
    18: Variant(18, "Синус квадрата", r"\sin(6\pi x^2)+1", _f18),
    19: Variant(19, "Затухающий синус", r"(1-x)\sin(5\pi x)+1", _f19),
    20: Variant(20, "Экспонента от модуля", r"e^{-5|x-0.5|}", _f20),
    21: Variant(21, "Парабола и косинус", r"x^2\cos(5\pi x)+1", _f21),
    22: Variant(22, "Синус и косинус", r"\sin(7\pi x)+0.5\cos(3\pi x)+1", _f22),
    23: Variant(23, "Куб, парабола и синус", r"x^3-2x^2+0.5\sin(4\pi x)+1", _f23),
    24: Variant(24, "Затухающий синус", r"e^{-2x}\sin(4\pi x)+1", _f24),
    25: Variant(25, "Косинус и линейный член", r"0.7\cos(8\pi x)+0.3x", _f25),
}


def get_variant(number: int) -> Variant:
    """Вернуть вариант по номеру или понятно сообщить об ошибке."""
    try:
        return VARIANTS[number]
    except KeyError:
        raise ValueError(
            f"Неизвестный вариант {number}. Допустимые номера: 1–{len(VARIANTS)}."
        ) from None


def bits_to_decimal(bits: tuple[int, ...]) -> int:
    """Перевести битовую строку (старший бит слева) в десятичное число."""
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def decimal_to_bits(value: int, length: int = CHROMOSOME_LENGTH) -> tuple[int, ...]:
    """Перевести число в битовую строку фиксированной длины."""
    if not 0 <= value < (1 << length):
        raise ValueError(f"Число {value} не помещается в {length} бит.")
    return tuple((value >> shift) & 1 for shift in range(length - 1, -1, -1))


def decode(bits: tuple[int, ...]) -> float:
    """Декодировать хромосому в x ∈ [0, 1]: x = b / (2^L - 1)."""
    if len(bits) != CHROMOSOME_LENGTH:
        raise ValueError(
            f"Длина хромосомы должна быть {CHROMOSOME_LENGTH}, получено {len(bits)}."
        )
    return bits_to_decimal(bits) / (GENOME_COUNT - 1)


def bits_to_string(bits: tuple[int, ...]) -> str:
    return "".join(str(bit) for bit in bits)


def fitness(bits: tuple[int, ...], variant: int = 7) -> float:
    """Значение целевой функции для хромосомы."""
    return get_variant(variant).func(decode(bits))


@dataclass(frozen=True)
class FunctionAnalysis:
    """Эталонные характеристики функции на сетке из 2^L точек."""

    variant: Variant
    discrete_best_bits: tuple[int, ...]
    discrete_best_decimal: int
    discrete_best_x: float
    discrete_best_fitness: float
    discrete_worst_fitness: float
    discrete_mean_fitness: float
    continuous_best_x: float
    continuous_best_fitness: float


@lru_cache(maxsize=32)
def analyze_variant(variant: int = 7, samples: int = 200_001) -> FunctionAnalysis:
    """Найти максимум на сетке хромосом и на плотной сетке отрезка.

    Дискретный максимум — это лучшее, что алгоритм может найти при L = 4.
    Непрерывный максимум нужен, чтобы показать ошибку квантования.
    """
    target = get_variant(variant)
    values = [
        (decimal_to_bits(value), target.func(decode(decimal_to_bits(value))))
        for value in range(GENOME_COUNT)
    ]
    best_bits, best_fitness = max(values, key=lambda item: item[1])
    worst_fitness = min(value for _, value in values)
    mean_fitness = sum(value for _, value in values) / len(values)

    best_x = 0.0
    best_continuous = target.func(0.0)
    for index in range(samples):
        x = index / (samples - 1)
        value = target.func(x)
        if value > best_continuous:
            best_continuous = value
            best_x = x

    return FunctionAnalysis(
        variant=target,
        discrete_best_bits=best_bits,
        discrete_best_decimal=bits_to_decimal(best_bits),
        discrete_best_x=decode(best_bits),
        discrete_best_fitness=best_fitness,
        discrete_worst_fitness=worst_fitness,
        discrete_mean_fitness=mean_fitness,
        continuous_best_x=best_x,
        continuous_best_fitness=best_continuous,
    )
