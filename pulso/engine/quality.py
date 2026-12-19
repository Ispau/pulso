"""Nota de calidad robusta a productos con pocas opiniones."""
from __future__ import annotations

PRIOR_MEAN = 4.0     # media de partida para cualquier producto
PRIOR_WEIGHT = 50    # equivale a 50 opiniones "neutras"


def bayesian_stars(rating: float, reviews: int) -> float:
    """Media bayesiana: un 5,0 con 3 opiniones no gana a un 4,6 con 3.000."""
    return round((PRIOR_MEAN * PRIOR_WEIGHT + rating * reviews) / (PRIOR_WEIGHT + reviews), 2)


def normalised(rating: float, reviews: int) -> float:
    """0..1 entre 3 y 5 estrellas."""
    return max(0.0, min(1.0, (bayesian_stars(rating, reviews) - 3.0) / 2.0))
