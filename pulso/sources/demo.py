"""Catálogo de demostración: marcas, tiendas y precios ficticios pero realistas.

Los historiales se generan de forma determinista (misma semilla = mismos datos) y
relativos a la fecha de hoy, con caídas en Prime Day y Black Friday.
"""
from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta

from ..models import Coupon, Offer, PricePoint, Product, Store
from .base import Repository, Source

STORES = [
    Store("tienda-a", "TiendaA", "tienda-a.example", True, 0.95, 1),
    Store("tienda-b", "TiendaB", "tienda-b.example", True, 0.90, 2),
    Store("tienda-c", "TiendaC", "tienda-c.example", True, 0.86, 3),
    Store("tienda-d", "TiendaD", "tienda-d.example", True, 0.92, 2),
    # Tienda sin verificar: el motor nunca la muestra aunque sea la más barata.
    Store("chollos-ya", "ChollosYa", "chollos-ya.example", False, 0.30, 9),
]

BRANDS = {"Nimbus": 0.9, "Sonda": 0.85, "Aero": 0.7, "Kora": 0.55, "Volt": 0.6,
          "Lumen": 0.8, "Orbe": 0.5, "Trazo": 0.65}

# id, nombre, marca, categoría, año, estado, familia, precio base, escenario, rating, opiniones, specs
P = [
    # Auriculares
    ("nimbus-anc2", "Auriculares Nimbus ANC 2", "Nimbus", "auriculares", 2026, "new", "nimbus-anc", 189, "min", 4.5, 2310,
     {"battery_h": 40, "weight_g": 250, "sound": 8.6, "anc": True}),
    ("nimbus-anc1", "Nimbus ANC (modelo 2025)", "Nimbus", "auriculares", 2025, "new", "nimbus-anc", 139, "normal", 4.3, 5870,
     {"battery_h": 30, "weight_g": 255, "sound": 8.3, "anc": True}),
    ("aero-qpro-r", "Aero Quiet Pro reacondicionado", "Aero", "auriculares", 2025, "refurbished", None, 129, "normal", 4.3, 940,
     {"battery_h": 32, "weight_g": 240, "sound": 8.5, "anc": True}),
    ("sonda-q5", "Sonda Q5 Wireless", "Sonda", "auriculares", 2026, "new", None, 199, "high", 4.6, 1150,
     {"battery_h": 35, "weight_g": 290, "sound": 9.2, "anc": True}),
    ("kora-air", "Kora Air Lite", "Kora", "auriculares", 2026, "new", None, 59, "min", 4.1, 3420,
     {"battery_h": 50, "weight_g": 180, "sound": 7.1, "anc": False}),
    ("volt-x3", "Volt X3 ANC", "Volt", "auriculares", 2026, "new", None, 99, "normal", 4.2, 760,
     {"battery_h": 45, "weight_g": 230, "sound": 7.8, "anc": True}),
    # Móviles
    ("lumen-s9", "Lumen S9 256 GB", "Lumen", "moviles", 2026, "new", "lumen-s", 799, "normal", 4.6, 4100,
     {"battery_mah": 5000, "camera_score": 9.1, "storage_gb": 256, "weight_g": 195}),
    ("lumen-s8", "Lumen S8 256 GB", "Lumen", "moviles", 2025, "new", "lumen-s", 599, "min", 4.5, 9800,
     {"battery_mah": 4800, "camera_score": 8.7, "storage_gb": 256, "weight_g": 198}),
    ("orbe-a5", "Orbe A5 128 GB", "Orbe", "moviles", 2026, "new", None, 249, "min", 4.2, 2200,
     {"battery_mah": 5500, "camera_score": 7.2, "storage_gb": 128, "weight_g": 205}),
    ("nimbus-p2-r", "Nimbus Phone 2 reacondicionado", "Nimbus", "moviles", 2025, "refurbished", None, 449, "normal", 4.4, 1300,
     {"battery_mah": 4600, "camera_score": 8.9, "storage_gb": 256, "weight_g": 187}),
    ("volt-m7", "Volt M7 Pro", "Volt", "moviles", 2026, "new", None, 399, "high", 4.3, 870,
     {"battery_mah": 6000, "camera_score": 8.1, "storage_gb": 256, "weight_g": 215}),
    # Portátiles
    ("trazo-book14", "Trazo Book 14 (16 GB)", "Trazo", "portatiles", 2026, "new", None, 899, "normal", 4.5, 1250,
     {"battery_h": 18, "ram_gb": 16, "cpu_score": 8.4, "weight_kg": 1.2}),
    ("lumen-air13", "Lumen Air 13 (8 GB)", "Lumen", "portatiles", 2025, "new", None, 749, "min", 4.6, 6400,
     {"battery_h": 15, "ram_gb": 8, "cpu_score": 7.9, "weight_kg": 1.1}),
    ("volt-g15", "Volt G15 Gaming", "Volt", "portatiles", 2026, "new", None, 1199, "high", 4.3, 540,
     {"battery_h": 6, "ram_gb": 32, "cpu_score": 9.3, "weight_kg": 2.3}),
    ("orbe-flex", "Orbe Flex 15", "Orbe", "portatiles", 2026, "new", None, 499, "normal", 4.0, 1900,
     {"battery_h": 9, "ram_gb": 16, "cpu_score": 6.8, "weight_kg": 1.7}),
    ("trazo-book13-r", "Trazo Book 13 reacondicionado", "Trazo", "portatiles", 2025, "refurbished", None, 629, "normal", 4.4, 380,
     {"battery_h": 16, "ram_gb": 16, "cpu_score": 7.8, "weight_kg": 1.15}),
    # Relojes
    ("sonda-run3", "Sonda Run 3", "Sonda", "relojes", 2026, "new", None, 329, "normal", 4.6, 2600,
     {"battery_days": 14, "sport_score": 9.2, "gps": True, "weight_g": 48}),
    ("lumen-watch5", "Lumen Watch 5", "Lumen", "relojes", 2026, "new", None, 399, "high", 4.5, 3900,
     {"battery_days": 2, "sport_score": 8.0, "gps": True, "weight_g": 39}),
    ("kora-band", "Kora Band 4", "Kora", "relojes", 2026, "new", None, 49, "min", 4.2, 8800,
     {"battery_days": 18, "sport_score": 6.2, "gps": False, "weight_g": 24}),
    ("aero-fit2", "Aero Fit 2", "Aero", "relojes", 2025, "new", None, 179, "normal", 4.3, 1100,
     {"battery_days": 10, "sport_score": 8.4, "gps": True, "weight_g": 41}),
    # Tablets
    ("lumen-tab11", "Lumen Tab 11", "Lumen", "tablets", 2026, "new", None, 449, "normal", 4.6, 3100,
     {"screen_in": 11, "battery_h": 12, "storage_gb": 128, "weight_g": 480}),
    ("orbe-tab10", "Orbe Tab 10", "Orbe", "tablets", 2026, "new", None, 179, "min", 4.1, 4300,
     {"screen_in": 10.1, "battery_h": 13, "storage_gb": 64, "weight_g": 460}),
    ("nimbus-pad-r", "Nimbus Pad 12 reacondicionada", "Nimbus", "tablets", 2025, "refurbished", None, 399, "normal", 4.4, 520,
     {"screen_in": 12.4, "battery_h": 11, "storage_gb": 256, "weight_g": 560}),
    ("volt-tab8", "Volt Tab 8 Mini", "Volt", "tablets", 2026, "new", None, 149, "high", 4.0, 900,
     {"screen_in": 8.7, "battery_h": 10, "storage_gb": 64, "weight_g": 330}),
    # Cámaras
    ("trazo-z30", "Trazo Z30 con objetivo", "Trazo", "camaras", 2026, "new", None, 899, "normal", 4.7, 870,
     {"image_score": 9.0, "video_4k": True, "megapixels": 33, "weight_g": 650}),
    ("orbe-snap", "Orbe Snap Compacta", "Orbe", "camaras", 2025, "new", None, 279, "min", 4.2, 1400,
     {"image_score": 7.1, "video_4k": False, "megapixels": 20, "weight_g": 240}),
    ("sonda-action5", "Sonda Action 5", "Sonda", "camaras", 2026, "new", None, 349, "high", 4.5, 2900,
     {"image_score": 7.8, "video_4k": True, "megapixels": 27, "weight_g": 145}),
    ("lumen-x100-r", "Lumen X100 reacondicionada", "Lumen", "camaras", 2025, "refurbished", None, 999, "normal", 4.6, 310,
     {"image_score": 9.3, "video_4k": True, "megapixels": 40, "weight_g": 520}),
]

STORE_SPREAD = {"tienda-a": 1.00, "tienda-b": 1.03, "tienda-c": 0.99, "tienda-d": 1.02}


def _rng(key: str) -> random.Random:
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:12], 16))


def _history(key: str, base: float, scenario: str, today: date, days: int = 180) -> tuple[list[PricePoint], float]:
    rng = _rng(key)
    pts: list[PricePoint] = []
    level = base
    for i in range(days, 0, -1):
        d = today - timedelta(days=i)
        level += (base - level) * 0.08 + rng.gauss(0, base * 0.006)
        price = level
        if d.month == 7 and 8 <= d.day <= 12:           # Prime Day
            price *= 0.86
        if (d.month == 11 and d.day >= 21) or (d.month == 12 and d.day <= 1):   # Black Friday
            price *= 0.82
        pts.append(PricePoint(d, round(price, 2)))
    lo = min(p.price for p in pts)
    if scenario == "min":
        current = round(lo * 0.99, 2)
    elif scenario == "high":
        current = round(base * 1.06, 2)
    else:
        current = round(base * rng.uniform(0.95, 1.0), 2)
    pts.append(PricePoint(today, current))
    return pts, current


class DemoSource(Source):
    name = "demo"

    def __init__(self, today: date | None = None):
        self.today = today or date.today()

    def load(self) -> Repository:
        t = self.today
        repo = Repository(brand_tier=dict(BRANDS))
        for s in STORES:
            repo.add_store(s)
        for (pid, name, brand, cat, year, cond, family, base, scen, rating, reviews, specs) in P:
            repo.add_product(Product(pid, name, brand, cat, year, cond, rating, reviews, specs, None, family))
            rng = _rng(pid)
            stores = rng.sample(sorted(STORE_SPREAD), k=rng.choice([2, 3]))
            for sid in stores:
                b = base * STORE_SPREAD[sid] * rng.uniform(0.98, 1.03)
                hist, cur = _history(f"{pid}:{sid}", b, scen, t)
                ship = 0.0 if cur >= 50 else 3.99
                oid = f"{pid}@{sid}"
                repo.add_offer(Offer(oid, pid, sid, cur, ship, f"https://{sid}.example/p/{pid}", True, hist))
            # Oferta "trampa" de tienda sin verificar, siempre más barata.
            hist, cur = _history(f"{pid}:chollos", base * 0.8, "normal", t)
            repo.add_offer(Offer(f"{pid}@chollos-ya", pid, "chollos-ya", cur, 0.0,
                                 f"https://chollos-ya.example/{pid}", True, hist))

        d = lambda n: t - timedelta(days=n)       # noqa: E731
        f = lambda n: t + timedelta(days=n)       # noqa: E731
        repo.coupons = [
            Coupon("a-20", "tienda-a", "PULSO20", "fixed", 20, 120, d(1), f(12), d(0), 0.93),
            Coupon("a-10p", "tienda-a", "INVIERNO10", "percent", 10, 80, d(2), f(20), d(1), 0.88),
            Coupon("a-old", "tienda-a", "VERANO15", "percent", 15, 0, d(150), d(60), d(140), 0.9),   # caducado
            Coupon("b-15", "tienda-b", "HOLA15", "fixed", 15, 100, d(0), f(30), d(0), 0.9),
            Coupon("b-5p", "tienda-b", "APP5", "percent", 5, 0, d(9), None, d(8), 0.75),
            Coupon("c-8p", "tienda-c", "REACON8", "percent", 8, 50, d(3), f(9), d(2), 0.86),
            Coupon("c-5", "tienda-c", "BIENVENIDA5", "fixed", 5, 30, d(4), f(40), d(3), 0.8),
            Coupon("c-ship", "tienda-c", "ENVIOGRATIS", "shipping", 0, 0, d(0), f(5), d(0), 0.95),
            Coupon("d-25", "tienda-d", "TECH25", "fixed", 25, 150, d(1), f(14), d(1), 0.82),
            Coupon("d-dudoso", "tienda-d", "SUPER50", "percent", 50, 0, d(30), f(30), d(28), 0.12),   # poco fiable
            Coupon("d-audio", "tienda-d", "AUDIO12", "percent", 12, 60, d(2), f(10), d(1), 0.85, ("auriculares",)),
        ]
        return repo
