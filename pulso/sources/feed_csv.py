"""Conector genérico para feeds de producto en CSV (Awin, Admitad, TradeTracker…).

Las redes de afiliados entregan el catálogo de cada tienda como CSV con columnas
parecidas. Aquí se mapean a los modelos de Pulso. Para usarlo con un feed real,
descarga el CSV con tus credenciales de afiliado y apunta ``PULSO_FEEDS`` a él
(ver README). Las especificaciones técnicas no suelen venir en el feed: se
enriquecen después por EAN desde una fuente de fichas técnicas.
"""
from __future__ import annotations

import csv
import re
from datetime import date
from pathlib import Path

from ..models import Offer, PricePoint, Product, Store
from .base import Repository, Source

# Nombres de columna habituales en feeds de Awin. Otro proveedor: pasa tu propio mapa.
AWIN_COLUMNS = {
    "id": "aw_product_id",
    "name": "product_name",
    "brand": "brand_name",
    "price": "search_price",
    "shipping": "delivery_cost",
    "url": "aw_deep_link",
    "image": "merchant_image_url",
    "category": "merchant_category",
    "in_stock": "in_stock",
    "rating": "rating",
    "reviews": "reviews",
    "condition": "condition",
}

CATEGORY_HINTS = {
    "auriculares": ["auricular", "headphone", "cascos"],
    "moviles": ["móvil", "movil", "smartphone", "teléfono"],
    "portatiles": ["portátil", "portatil", "laptop", "notebook"],
    "relojes": ["reloj", "smartwatch", "pulsera"],
    "tablets": ["tablet", "tableta"],
    "camaras": ["cámara", "camara", "camera"],
}


def _num(v: str | None, default: float = 0.0) -> float:
    if not v:
        return default
    v = re.sub(r"[^\d,.\-]", "", v).replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return default


def guess_category(text: str) -> str | None:
    t = text.lower()
    for cat, hints in CATEGORY_HINTS.items():
        if any(h in t for h in hints):
            return cat
    return None


class CsvFeedSource(Source):
    name = "csv-feed"

    def __init__(self, path: str | Path, store: Store, columns: dict[str, str] | None = None,
                 today: date | None = None):
        self.path, self.store = Path(path), store
        self.cols = columns or AWIN_COLUMNS
        self.today = today or date.today()

    def load(self) -> Repository:
        repo = Repository()
        repo.add_store(self.store)
        c = self.cols
        with self.path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                name = row.get(c["name"], "").strip()
                cat = guess_category(f"{row.get(c['category'], '')} {name}")
                price = _num(row.get(c["price"]))
                if not name or not cat or price <= 0:
                    continue
                pid = f"{self.store.id}-{row.get(c['id'])}"
                cond = "refurbished" if "reacond" in (row.get(c["condition"], "") + name).lower() else "new"
                repo.add_product(Product(
                    pid, name, row.get(c["brand"], "").strip() or "—", cat, self.today.year, cond,
                    _num(row.get(c["rating"]), 4.0), int(_num(row.get(c["reviews"]), 0)), {},
                    row.get(c["image"]) or None, None))
                repo.add_offer(Offer(
                    f"{pid}@{self.store.id}", pid, self.store.id, price, _num(row.get(c["shipping"])),
                    row.get(c["url"], ""), row.get(c["in_stock"], "1") not in ("0", "false", "no"),
                    [PricePoint(self.today, price)]))
        return repo
