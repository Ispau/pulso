"""Resolución de ofertas: cada tienda, con su envío, su mejor cupón fiable y su análisis de precio."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..engine import coupons as coup
from ..engine.pricing import PriceInsight, analyse
from ..models import Coupon, Offer, Product, Store
from ..sources.base import Repository

MIN_COUPON_CONFIDENCE_FOR_PRICE = 0.6   # solo cuenta para el precio final si es fiable


@dataclass
class OfferView:
    offer: Offer
    store: Store
    coupons: list[coup.AppliedCoupon]
    base_total: float
    final: float
    insight: PriceInsight

    @property
    def best_coupon(self) -> coup.AppliedCoupon | None:
        reliable = [a for a in self.coupons if a.confidence >= MIN_COUPON_CONFIDENCE_FOR_PRICE]
        return min(reliable, key=lambda a: a.final) if reliable else None


def offer_view(product: Product, o: Offer, store: Store, coupons: list[Coupon], today: date) -> OfferView:
    applied = coup.best_coupons(coupons, store.id, product.category, o.price, o.shipping, today)
    base_total = round(o.price + o.shipping, 2)
    reliable = [a.final for a in applied if a.confidence >= MIN_COUPON_CONFIDENCE_FOR_PRICE]
    final = min([base_total] + reliable)
    return OfferView(o, store, applied, base_total, final, analyse(o.history, o.price, today, o.list_price))


def offer_views(repo: Repository, product: Product, today: date,
                coupons: list[Coupon] | None = None) -> tuple[list[OfferView], int]:
    """Ofertas en tiendas verificadas ordenadas por precio final, y cuántas se han ocultado."""
    coupons = repo.coupons if coupons is None else coupons
    views, hidden = [], 0
    for o in repo.offers_for(product.id):
        store = repo.stores.get(o.store_id)
        if not store or not o.in_stock:
            continue
        if not store.verified:
            hidden += 1
            continue
        views.append(offer_view(product, o, store, coupons, today))
    # 1 € de diferencia no compensa una tienda peor: desempate por confianza.
    views.sort(key=lambda v: v.final - v.store.trust * 5)
    return views, hidden


def best_offer(repo: Repository, product: Product, today: date,
               coupons: list[Coupon] | None = None) -> OfferView | None:
    views, _ = offer_views(repo, product, today, coupons)
    return views[0] if views else None
