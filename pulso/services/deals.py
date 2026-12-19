"""Chollos reales y catálogo de cupones.

Un chollo en Pulso no es "lo que la tienda dice que está rebajado": se mide frente al precio
habitual del propio producto (mediana de 90 días), se descartan los descuentos inflados con un
precio tachado falso y se pondera por calidad y por confianza en la tienda.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..engine import coupons as coup
from ..engine.quality import normalised as quality_norm
from ..engine.reliability import label as reliability_label
from ..engine.specs import CATEGORIES
from ..models import Coupon, Product
from ..sources.base import Repository
from .catalog import OfferView, best_offer, offer_views

MIN_REAL_DISCOUNT = 0.05


@dataclass
class Deal:
    product: Product
    offer: OfferView
    real_discount: float     # frente al precio habitual, con el mejor cupón fiable
    score: float
    badges: list[str]


def deals(repo: Repository, today: date, coupons: list[Coupon] | None = None, group: str | None = None,
          category: str | None = None, max_price: float | None = None, limit: int = 40) -> list[Deal]:
    out: list[Deal] = []
    for p in repo.products.values():
        meta = CATEGORIES.get(p.category)
        if not meta or (group and meta["group"] != group) or (category and p.category != category):
            continue
        v = best_offer(repo, p, today, coupons)
        if not v or (max_price is not None and v.final > max_price):
            continue
        usual = v.insight.median + v.offer.shipping
        real = max(0.0, 1 - v.final / usual) if usual else 0.0
        at_min = v.insight.label.startswith("Mínimo")
        if real < MIN_REAL_DISCOUNT and not at_min:
            continue
        badges = []
        if at_min:
            badges.append("Mínimo histórico")
        if v.best_coupon:
            badges.append("Con cupón")
        if v.insight.verdict == "wait":
            badges.append("Puede bajar más")
        if v.insight.misleading:
            badges.append("Ojo: precio tachado inflado")
        q = quality_norm(p.rating, p.reviews)
        score = real * 0.55 + v.insight.deal_score * 0.2 + q * 0.15 + v.store.trust * 0.1
        if v.insight.misleading:
            score -= 0.05      # no lo escondemos, pero no premiamos a quien engaña
        out.append(Deal(p, v, round(real, 3), round(score, 4), badges))
    out.sort(key=lambda d: -d.score)
    return out[:limit]


@dataclass
class CouponEntry:
    coupon: Coupon
    store_name: str
    applies_to: str
    conditions: str
    expires_in: int | None
    confidence: float
    reliability: str
    products: int
    best_example: tuple[str, str, float] | None   # (producto, id, ahorro)


def coupon_catalog(repo: Repository, today: date, coupons: list[Coupon], store: str | None = None,
                   category: str | None = None) -> list[CouponEntry]:
    """Todos los cupones vigentes, con condiciones legibles y a qué productos se aplican."""
    entries: list[CouponEntry] = []
    for c in coupons:
        st = repo.stores.get(c.store_id)
        if not st or not st.verified or (store and c.store_id != store):
            continue
        if c.expires and c.expires < today:
            continue
        if category and c.categories and category not in c.categories:
            continue
        conf = coup.confidence(c, today)
        if conf < 0.2:
            continue
        cats = ", ".join(CATEGORIES[k]["label"] for k in c.categories if k in CATEGORIES) or "Toda la tienda"
        cond = []
        if c.min_spend:
            cond.append(f"Compra mínima {c.min_spend:g} €")
        if c.kind == "shipping":
            cond.append("Solo el envío")
        cond.append("No acumulable con otros cupones")
        # ¿A cuántos productos se aplica de verdad, y dónde ahorra más?
        n, best = 0, None
        for p in repo.products.values():
            if category and p.category != category:
                continue
            for o in repo.offers_for(p.id):
                if o.store_id != c.store_id or not coup.is_usable(c, p.category, o.price, today):
                    continue
                final, _ = coup.apply(c, o.price, o.shipping)
                saving = round(o.price + o.shipping - final, 2)
                if saving <= 0:
                    continue
                n += 1
                if not best or saving > best[2]:
                    best = (p.name, p.id, saving)
        if not n:
            continue
        entries.append(CouponEntry(c, st.name, cats, " · ".join(cond),
                                   (c.expires - today).days if c.expires else None,
                                   conf, reliability_label(conf), n, best))
    entries.sort(key=lambda e: -(e.best_example[2] if e.best_example else 0) * e.confidence)
    return entries


def alternatives(repo: Repository, product: Product, today: date, coupons: list[Coupon] | None = None,
                 limit: int = 3) -> list[tuple[Product, OfferView, str]]:
    """Otros productos de la categoría que merece la pena mirar, con el porqué."""
    me = best_offer(repo, product, today, coupons)
    if not me:
        return []
    my_q = quality_norm(product.rating, product.reviews)
    out = []
    for p in repo.products.values():
        if p.id == product.id or p.category != product.category:
            continue
        v = best_offer(repo, p, today, coupons)
        if not v:
            continue
        q = quality_norm(p.rating, p.reviews)
        if p.family and p.family == product.family:
            why = "Otra generación del mismo modelo"
        elif v.final <= me.final * 0.8:
            why = f"{me.final - v.final:.0f} € más barato"
        elif q > my_q + 0.05:
            why = "Mejor valorado"
        else:
            why = "Rival directo"
        closeness = abs(v.final - me.final) / max(me.final, 1)
        out.append((closeness - q * 0.3, p, v, why))
    out.sort(key=lambda x: x[0])
    return [(p, v, why) for _, p, v, why in out[:limit]]


def product_offers(repo: Repository, product: Product, today: date, coupons: list[Coupon]):
    return offer_views(repo, product, today, coupons)
