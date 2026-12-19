"""Ventajas e inconvenientes calculados frente a los rivales reales del pulso."""
from __future__ import annotations

from ..models import Product
from .specs import CATEGORIES, render


def _rank(value: float, peers: list[float], higher_is_better: bool) -> float:
    """Percentil (0..1) del valor entre sus rivales; 1 = el mejor."""
    if len(peers) < 2:
        return 0.5
    better = sum(1 for p in peers if (p < value if higher_is_better else p > value))
    equal = sum(1 for p in peers if p == value) - 1
    return (better + 0.5 * max(equal, 0)) / (len(peers) - 1)


def pros_and_cons(product: Product, peers: list[Product], final_price: float,
                  peer_prices: list[float], return_days: int = 14) -> tuple[list[str], list[str]]:
    metas = CATEGORIES[product.category]["specs"]
    scored: list[tuple[float, str, bool]] = []   # (fuerza, texto, es_ventaja)

    for m in metas:
        if m.key not in product.specs:
            continue
        v = product.specs[m.key]
        if m.boolean:
            share = sum(1 for p in peers if p.specs.get(m.key)) / max(1, len(peers))
            if v and share <= 0.6:
                scored.append((0.6 + (1 - share) * 0.4, m.pro, True))
            elif not v:
                scored.append((0.5 + share * 0.5, m.con, False))
            continue
        values = [float(p.specs[m.key]) for p in peers if m.key in p.specs]
        r = _rank(float(v), values, m.higher_is_better)
        if r >= 0.7:
            scored.append((r, render(m.pro, v), True))
        elif r <= 0.3:
            scored.append((1 - r, render(m.con, v), False))

    if peer_prices and len(peer_prices) > 1:
        cheapest = min(peer_prices)
        if final_price <= cheapest:
            scored.append((0.95, "El más barato de los que comparas", True))
        elif final_price >= max(peer_prices):
            scored.append((0.7, "El más caro de los que comparas", False))
    if product.condition == "refurbished":
        scored.append((0.65, "Reacondicionado: revisa la garantía", False))
        scored.append((0.6, "Gama alta a precio menor", True))
    if CATEGORIES[product.category]["group"] == "moda":
        if product.fit == "small":
            scored.append((0.9, "Talla pequeña: pide una más", False))
        elif product.fit == "large":
            scored.append((0.9, "Talla grande: pide una menos", False))
        elif product.fit == "true":
            scored.append((0.5, "Talla fiel", True))
        if return_days >= 30:
            scored.append((0.75, f"Devolución gratis en {return_days} días", True))
        elif return_days < 15:
            scored.append((0.6, f"Solo {return_days} días para devolver", False))
    newest = max((p.model_year for p in peers), default=product.model_year)
    if product.model_year < newest:
        scored.append((0.55, f"Modelo de {product.model_year}", False))

    scored.sort(key=lambda s: -s[0])
    pros = [t for _, t, ok in scored if ok][:3]
    cons = [t for _, t, ok in scored if not ok][:2]
    if not pros:
        pros = ["Equilibrado en todo"]
    if not cons:
        cons = ["Sin puntos flojos claros"]
    return pros, cons
