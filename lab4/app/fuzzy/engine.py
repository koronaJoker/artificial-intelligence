"""Нечёткий вывод по алгоритму Мамдани.

Этапы:
1. Фаззификация входных переменных.
2. Расчёт силы срабатывания каждого правила (min для AND, max для OR).
3. Агрегация (аккумуляция) правил по выходным термам — максимум.
4. Дефаззификация методом центроида.
"""

from __future__ import annotations

from .model import OUTPUT_STEP, RULES, STATE, VARIABLES, rule_text
from .recommendations import build_recommendations

_RULE_CACHE = {rule.id: rule_text(rule) for rule in RULES}

# При равной силе срабатывания выбираем более тяжёлое состояние.
_SEVERITY = {term.name: index for index, term in enumerate(STATE.terms)}

# Дискретизация выходной шкалы и предвычисленные степени принадлежности.
_X_SAMPLES = tuple(
    i * OUTPUT_STEP for i in range(int(round(STATE.high / OUTPUT_STEP)) + 1)
)
_TERM_MEMBERSHIP = {
    term.name: tuple(term.mu(x) for x in _X_SAMPLES) for term in STATE.terms
}


def _infer(load: float, delay: float, errors: float):
    """Фаззификация и агрегация без построения отчёта."""
    values = {"load": load, "delay": delay, "errors": errors}
    fuzz = {key: VARIABLES[key].fuzzify(value) for key, value in values.items()}

    aggregated = {term.name: 0.0 for term in STATE.terms}
    for rule in RULES:
        mu = [fuzz[c.variable][c.term] for c in rule.antecedents]
        raw = max(mu) if rule.connector == "OR" else min(mu)
        strength = raw * rule.weight
        if strength > aggregated[rule.consequent]:
            aggregated[rule.consequent] = strength

    return values, fuzz, aggregated


def _activation(rule, fuzz: dict[str, dict[str, float]]) -> float:
    """Сила срабатывания правила с учётом веса."""
    mu = [fuzz[c.variable][c.term] for c in rule.antecedents]
    raw = max(mu) if rule.connector == "OR" else min(mu)
    return raw * rule.weight


def _centroid(aggregated: dict[str, float]) -> float:
    """Центр тяжести агрегированной функции принадлежности."""
    active = [(name, value) for name, value in aggregated.items() if value > 0.0]
    if not active:
        return 0.0

    numerator = 0.0
    denominator = 0.0
    for index, x in enumerate(_X_SAMPLES):
        level = 0.0
        for name, value in active:
            mu = _TERM_MEMBERSHIP[name][index]
            if mu > value:
                mu = value
            if mu > level:
                level = mu
        numerator += x * level
        denominator += level

    return numerator / denominator if denominator else 0.0


def _classify(aggregated: dict[str, float]) -> tuple[str, float]:
    """Лингвистическая метка и чёткое значение по агрегированным степеням."""
    if max(aggregated.values()) <= 0.0:
        return "не определено", 0.0
    label = max(aggregated, key=lambda name: (aggregated[name], _SEVERITY[name]))
    return label, round(_centroid(aggregated), 1)


def crisp(load: float, delay: float, errors: float) -> tuple[str, float]:
    """Быстрый расчёт только метки и числа (для сценарного анализа)."""
    _, _, aggregated = _infer(load, delay, errors)
    return _classify(aggregated)


def evaluate(load: float, delay: float, errors: float) -> dict:
    """Полный цикл нечёткого вывода с подробным отчётом для интерфейса."""
    values, fuzz, aggregated = _infer(load, delay, errors)

    rule_results = [
        {
            "id": rule.id,
            "text": _RULE_CACHE[rule.id],
            "connector": rule.connector,
            "weight": rule.weight,
            "strength": round(_activation(rule, fuzz), 4),
            "consequent": rule.consequent,
            "fired": _activation(rule, fuzz) > 0.0,
        }
        for rule in RULES
    ]

    label, crisp_value = _classify(aggregated)
    fired = [rule for rule in rule_results if rule["fired"]]

    dominant = []
    for key, variable in VARIABLES.items():
        for term_name, mu in fuzz[key].items():
            if mu >= 0.2:
                dominant.append(
                    {
                        "variable": variable.rule_label,
                        "term": term_name,
                        "mu": round(mu, 4),
                    }
                )
    dominant.sort(key=lambda item: item["mu"], reverse=True)

    if label == "не определено":
        interpretation = (
            "Не удалось определить состояние сети: ни одно правило не сработало. "
            "Проверьте корректность входных значений."
        )
        recommendations = [
            "Исходные данные не соответствуют ни одному правилу базы знаний. "
            "Проверьте значения загрузки, задержки и доли ошибок."
        ]
    else:
        interpretation = (
            f"Состояние сети: {label} (оценка {crisp_value:.1f} из 100). "
            f"Сработало правил: {len(fired)} из {len(RULES)}."
        )
        recommendations = build_recommendations(fuzz, label)

    return {
        "inputs": values,
        "fuzzification": {
            key: [
                {"term": term_name, "mu": round(mu, 4)}
                for term_name, mu in fuzz[key].items()
            ]
            for key in VARIABLES
        },
        "rules": rule_results,
        "aggregated": {name: round(value, 4) for name, value in aggregated.items()},
        "centroid": crisp_value,
        "label": label,
        "interpretation": interpretation,
        "dominant": dominant,
        "recommendations": recommendations,
    }


def export_model() -> dict:
    """Описание модели для клиента: шкалы, термы, правила."""
    return {
        "variables": {key: var.to_dict() for key, var in VARIABLES.items()},
        "output": STATE.to_dict(),
        "rules": [
            {
                "id": rule.id,
                "text": _RULE_CACHE[rule.id],
                "connector": rule.connector,
                "weight": rule.weight,
                "consequent": rule.consequent,
            }
            for rule in RULES
        ],
        "output_step": OUTPUT_STEP,
    }
