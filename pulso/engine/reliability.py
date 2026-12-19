"""Fiabilidad de cupones: estimación bayesiana que mejora con los reportes de la comunidad.

Cada cupón parte de su tasa de éxito conocida como si fueran 10 usos (prior Beta) y
cada "me funcionó / no me funcionó" la va corrigiendo. Así un cupón nuevo no pasa
de 0 a 100 % con un solo reporte, y uno que deja de funcionar cae enseguida.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from ..models import Coupon

PRIOR_STRENGTH = 10.0


@dataclass(frozen=True)
class CouponStats:
    worked: int = 0
    failed: int = 0
    last_worked: date | None = None
    recent_failed: int = 0      # fallos en los últimos 3 días: señal de que acaba de dejar de funcionar


def posterior(success_rate: float, stats: CouponStats) -> float:
    a = success_rate * PRIOR_STRENGTH + stats.worked
    b = (1 - success_rate) * PRIOR_STRENGTH + stats.failed
    p = a / (a + b)
    if stats.recent_failed >= 3 and stats.recent_failed > stats.worked:
        p *= 0.5
    return round(p, 3)


def effective(coupons: list[Coupon], stats: dict[str, CouponStats]) -> list[Coupon]:
    """Cupones con la fiabilidad y la última verificación actualizadas con los reportes."""
    out = []
    for c in coupons:
        st = stats.get(c.id)
        if not st:
            out.append(c)
            continue
        last = max(c.last_verified, st.last_worked) if st.last_worked else c.last_verified
        out.append(replace(c, success_rate=posterior(c.success_rate, st), last_verified=last))
    return out


def label(confidence: float) -> str:
    """Texto que entiende cualquiera: "Funciona 9 de cada 10 veces"."""
    n = max(1, min(10, round(confidence * 10)))
    return f"Funciona {n} de cada 10 veces"
