"""Repositorio en memoria al que alimentan las fuentes de datos (demo, feeds de afiliados…)."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..models import Coupon, Offer, Product, Store


@dataclass
class Repository:
    stores: dict[str, Store] = field(default_factory=dict)
    products: dict[str, Product] = field(default_factory=dict)
    offers: dict[str, Offer] = field(default_factory=dict)
    coupons: list[Coupon] = field(default_factory=list)
    brand_tier: dict[str, float] = field(default_factory=dict)   # 0..1 notoriedad de marca

    def add_store(self, s: Store) -> None:
        self.stores[s.id] = s

    def add_product(self, p: Product) -> None:
        self.products[p.id] = p

    def add_offer(self, o: Offer) -> None:
        self.offers[o.id] = o

    def offers_for(self, product_id: str) -> list[Offer]:
        return [o for o in self.offers.values() if o.product_id == product_id]

    def merge(self, other: "Repository") -> None:
        self.stores.update(other.stores)
        self.products.update(other.products)
        self.offers.update(other.offers)
        self.coupons.extend(other.coupons)
        self.brand_tier.update(other.brand_tier)


class Source:
    """Interfaz de una fuente de datos. Cada conector devuelve un Repository parcial."""

    name = "base"

    def load(self) -> Repository:  # pragma: no cover - interfaz
        raise NotImplementedError
