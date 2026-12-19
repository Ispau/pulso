"""Modelos de dominio de Pulso.

Todo el motor trabaja con estas estructuras, vengan los datos de la demo o de un
feed real de afiliados (ver ``pulso/sources``).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Literal

Condition = Literal["new", "refurbished"]
CouponKind = Literal["percent", "fixed", "shipping"]


@dataclass(frozen=True)
class Store:
    id: str
    name: str
    domain: str
    verified: bool          # solo se muestran tiendas verificadas
    trust: float            # 0..1, reputación (reseñas, devoluciones, antigüedad)
    shipping_days: int = 2
    return_days: int = 14       # días para devolver gratis


@dataclass(frozen=True)
class PricePoint:
    day: date
    price: float


@dataclass
class Product:
    id: str
    name: str
    brand: str
    category: str
    model_year: int
    condition: Condition
    rating: float           # media de opiniones, 0..5
    reviews: int            # número de opiniones
    specs: dict[str, float | int | bool]
    image_url: str | None = None
    family: str | None = None   # agrupa generaciones del mismo modelo
    sizes: tuple[str, ...] = ()   # tallas disponibles (moda)
    fit: str | None = None        # true | small | large: cómo talla según opiniones


@dataclass
class Offer:
    id: str
    product_id: str
    store_id: str
    price: float
    shipping: float
    url: str                # enlace a la ficha en la tienda (o enlace de afiliado)
    in_stock: bool = True
    history: list[PricePoint] = field(default_factory=list)
    list_price: float | None = None   # "precio tachado" que anuncia la tienda


@dataclass(frozen=True)
class Coupon:
    id: str
    store_id: str
    code: str
    kind: CouponKind
    value: float            # % (0..100) o euros
    min_spend: float
    found_at: date
    expires: date | None
    last_verified: date
    success_rate: float     # proporción de usos que funcionaron, 0..1
    categories: tuple[str, ...] = ()   # vacío = toda la tienda
