"""Aplicación y fiabilidad de cupones."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..models import Coupon


@dataclass(frozen=True)
class AppliedCoupon:
    coupon: Coupon
    label: str          # "-20 €", "-10 %", "Envío gratis"
    final: float        # precio total (producto + envío) con el cupón
    saving: float
    confidence: float   # 0..1, probabilidad estimada de que funcione


def confidence(c: Coupon, today: date) -> float:
    """Fiabilidad: tasa de éxito, penalizada si hace tiempo que nadie lo verifica."""
    age = max(0, (today - c.last_verified).days)
    freshness = 1.0 if age <= 2 else max(0.2, 1.0 - (age - 2) * 0.08)
    return round(c.success_rate * freshness, 3)


def is_usable(c: Coupon, category: str, subtotal: float, today: date) -> bool:
    if c.expires and c.expires < today:
        return False
    if c.categories and category not in c.categories:
        return False
    return subtotal >= c.min_spend


def apply(c: Coupon, price: float, shipping: float) -> tuple[float, str]:
    if c.kind == "percent":
        cut = round(price * c.value / 100, 2)
        return price - cut + shipping, f"-{c.value:g} %"
    if c.kind == "fixed":
        return max(0.0, price - c.value) + shipping, f"-{c.value:g} €"
    return price, "Envío gratis"


def best_coupons(coupons: list[Coupon], store_id: str, category: str, price: float,
                 shipping: float, today: date, limit: int = 3,
                 min_confidence: float = 0.35) -> list[AppliedCoupon]:
    """Cupones utilizables de una tienda, ordenados por precio final esperado."""
    base = price + shipping
    out: list[AppliedCoupon] = []
    for c in coupons:
        if c.store_id != store_id or not is_usable(c, category, price, today):
            continue
        conf = confidence(c, today)
        if conf < min_confidence:
            continue
        final, label = apply(c, price, shipping)
        if final >= base:
            continue
        out.append(AppliedCoupon(c, label, round(final, 2), round(base - final, 2), conf))
    # Orden por ahorro esperado (ahorro × fiabilidad), no solo por ahorro nominal.
    out.sort(key=lambda a: -(a.saving * a.confidence))
    return out[:limit]
