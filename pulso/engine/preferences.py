"""Aprendizaje de preferencias a partir de cada pulso.

Modelo de Bradley-Terry sobre características: la probabilidad de que el usuario
prefiera A frente a B es sigmoide(w · (f(A) - f(B))). Cada elección es un paso de
descenso de gradiente sobre la verosimilitud logística. Se aprenden dos juegos de
pesos: los de la sesión (gustos de esta persona) y los globales por categoría
(lo que suele elegir la comunidad), que sirven de punto de partida a los nuevos.
"""
from __future__ import annotations

import math

FEATURES = ["value", "quality", "deal", "trust", "newness", "brand", "condition", "returns", "match",
            "spec_1", "spec_2", "spec_3", "spec_4"]

BASE_WEIGHTS = {
    "value": 1.2, "quality": 1.2, "deal": 0.6, "trust": 0.5, "newness": 0.3,
    "brand": 0.2, "condition": 0.3, "returns": 0.15, "match": 0.0, "spec_1": 0.4, "spec_2": 0.4, "spec_3": 0.4, "spec_4": 0.4,
}

PRIORITY_BOOST = 1.0
SESSION_LR = 0.6
GLOBAL_LR = 0.05


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


def utility(weights: dict[str, float], features: dict[str, float]) -> float:
    return sum(weights.get(k, 0.0) * features.get(k, 0.0) for k in FEATURES)


def prob_prefers(weights: dict[str, float], fa: dict[str, float], fb: dict[str, float]) -> float:
    return sigmoid(utility(weights, fa) - utility(weights, fb))


def update(weights: dict[str, float], winner: dict[str, float], loser: dict[str, float],
           lr: float) -> dict[str, float]:
    """Un paso de gradiente: cuanto más sorprendente la elección, más aprende."""
    surprise = 1.0 - prob_prefers(weights, winner, loser)
    new = dict(weights)
    for k in FEATURES:
        diff = winner.get(k, 0.0) - loser.get(k, 0.0)
        new[k] = max(-3.0, min(4.0, new.get(k, 0.0) + lr * surprise * diff))
    return new


QUERY_MATCH_WEIGHT = 1.5


def initial_weights(global_weights: dict[str, float] | None, boosted_features: set[str],
                    has_query: bool = False) -> dict[str, float]:
    w = dict(BASE_WEIGHTS)
    if global_weights:
        # Mezcla: 70 % base + 30 % comunidad, para no encasillar a nadie.
        for k in FEATURES:
            w[k] = 0.7 * w[k] + 0.3 * global_weights.get(k, w[k])
    for k in boosted_features:
        w[k] = w.get(k, 0.0) + PRIORITY_BOOST
    w["match"] = QUERY_MATCH_WEIGHT if has_query else 0.0
    return w
