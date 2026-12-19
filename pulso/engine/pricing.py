"""Análisis del historial de precios: ¿es buen momento para comprar?"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import median

from ..models import PricePoint

# Eventos de rebajas habituales en España: (mes, día inicio, duración en días, nombre)
SALE_EVENTS = [
    (1, 7, 40, "las rebajas de enero"),
    (3, 20, 10, "la Fiesta de Primavera"),
    (7, 8, 5, "el Prime Day de julio"),
    (11, 21, 11, "el Black Friday"),
]


@dataclass(frozen=True)
class PriceInsight:
    current: float
    minimum: float
    median: float
    p25: float
    days_tracked: int
    trend: float            # pendiente relativa en 30 días (negativa = bajando)
    deal_score: float       # 0..1, 1 = el mejor precio que se ha visto
    label: str              # texto corto para la tarjeta
    tone: str               # good | flat | warn
    verdict: str            # buy_now | fair | wait
    verdict_text: str
    real_discount: float = 0.0       # frente a su precio habitual (mediana de 90 días)
    claimed_discount: float = 0.0    # el que anuncia la tienda con el precio tachado
    misleading: bool = False         # el descuento anunciado es mucho mayor que el real
    warning: str | None = None


def _percentile(values: list[float], q: float) -> float:
    s = sorted(values)
    if not s:
        return 0.0
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _trend(points: list[PricePoint], days: int = 30) -> float:
    """Pendiente de una regresión lineal sobre los últimos ``days`` días, relativa al precio."""
    if len(points) < 3:
        return 0.0
    end = points[-1].day
    window = [p for p in points if (end - p.day).days <= days]
    if len(window) < 3:
        return 0.0
    xs = [(p.day - window[0].day).days for p in window]
    ys = [p.price for p in window]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    var = sum((x - mx) ** 2 for x in xs)
    if var == 0 or my == 0:
        return 0.0
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / var
    return slope * days / my


def next_sale_event(today: date, horizon_days: int = 45) -> tuple[str, int] | None:
    """Devuelve (nombre, días que faltan) si hay rebajas importantes en el horizonte."""
    best = None
    for year in (today.year, today.year + 1):
        for month, day, length, name in SALE_EVENTS:
            start = date(year, month, day)
            end = start + timedelta(days=length)
            if start <= today <= end:
                return name, 0
            delta = (start - today).days
            if 0 < delta <= horizon_days and (best is None or delta < best[1]):
                best = (name, delta)
    return best


def _usual_price(history: list[PricePoint], today: date, days: int = 90) -> float | None:
    recent = [p.price for p in history if 0 < (today - p.day).days <= days]
    return median(recent) if len(recent) >= 7 else None


def discount_truth(history: list[PricePoint], current: float, list_price: float | None,
                   today: date) -> tuple[float, float, bool, str | None]:
    """Compara el descuento anunciado (precio tachado) con el real (frente al precio habitual)."""
    usual = _usual_price(history, today)
    real = max(0.0, 1 - current / usual) if usual else 0.0
    claimed = max(0.0, 1 - current / list_price) if list_price and list_price > current else 0.0
    misleading = claimed >= 0.25 and claimed - real >= 0.2
    warning = None
    if misleading:
        truth = "en realidad cuesta lo de siempre" if real < 0.01 else f"frente a su precio habitual baja solo un {real:.0%}"
        warning = f"Descuento engañoso: anuncian −{claimed:.0%}, pero {truth}".replace("%", " %")
    return round(real, 3), round(claimed, 3), misleading, warning


def analyse(history: list[PricePoint], current: float, today: date,
            list_price: float | None = None) -> PriceInsight:
    prices = [p.price for p in history] or [current]
    lo, med, p25 = min(prices + [current]), median(prices), _percentile(prices, 0.25)
    hi = max(prices + [current])
    trend = _trend(history)
    deal = 1.0 if hi == lo else max(0.0, min(1.0, (hi - current) / (hi - lo)))
    months = max(1, round(len({p.day for p in history}) / 30))

    if current <= lo * 1.01:
        label, tone = f"Mínimo de {months} meses", "good"
    elif current <= p25:
        label, tone = "Buen precio", "good"
    elif current >= med * 1.05:
        label, tone = "Precio por encima de lo normal", "warn"
    else:
        label, tone = "Precio estable", "flat"

    event = next_sale_event(today)
    near_min = current <= lo * 1.03
    if near_min:
        verdict, text = "buy_now", "Compra ya: buen momento"
    elif event and event[1] > 0 and current > p25:
        verdict, text = "wait", f"Espera: suele bajar en {event[0]}"
        if tone != "warn":
            label, tone = f"Suele bajar en {event[0].split(' de ')[-1] if ' de ' in event[0] else event[0]}", "warn"
    elif trend < -0.04:
        verdict, text = "wait", "Está bajando: espera unos días"
    elif tone == "warn":
        verdict, text = "wait", "Caro ahora mismo: mejor espera"
    else:
        verdict, text = "fair", "Precio justo"

    real, claimed, misleading, warning = discount_truth(history, current, list_price, today)
    return PriceInsight(
        current=current, minimum=lo, median=med, p25=p25, days_tracked=len(history),
        trend=round(trend, 4), deal_score=round(deal, 3), label=label, tone=tone,
        verdict=verdict, verdict_text=text, real_discount=real, claimed_discount=claimed,
        misleading=misleading, warning=warning,
    )
