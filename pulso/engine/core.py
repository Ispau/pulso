"""El motor de Pulso: candidatos, características, emparejamientos y veredictos."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from datetime import date

from ..models import Coupon, Offer, Product, Store
from ..sources.base import Repository
from . import coupons as coup
from . import preferences as pref
from . import quality
from .pricing import PriceInsight
from .proscons import pros_and_cons
from .specs import CATEGORIES



@dataclass
class Candidate:
    product: Product
    offer: Offer
    store: Store
    insight: PriceInsight
    coupons: list[coup.AppliedCoupon]
    base_total: float
    final: float
    features: dict[str, float] = field(default_factory=dict)
    pros: list[str] = field(default_factory=list)
    cons: list[str] = field(default_factory=list)
    kind: str = "Rival directo"

    @property
    def id(self) -> str:
        return self.product.id


@dataclass
class SearchParams:
    category: str
    query: str = ""
    budget: float = 10_000
    priorities: list[str] = field(default_factory=list)
    include_refurbished: bool = True
    include_previous: bool = True
    size: str | None = None
    seed: str | None = None      # producto elegido por el usuario: entra seguro y empieza de campeón


def _norm(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(ch) != "Mn")


STOPWORDS = {"que", "para", "con", "sin", "una", "uno", "unos", "unas", "los", "las", "del", "por", "muy",
             "quiero", "busco", "necesito", "mejor", "barato", "barata", "buen", "buena", "algo", "mas", "menos"}


def query_tokens(query: str, category: str) -> list[str]:
    """Palabras útiles de la búsqueda (sin relleno). Las que no aparecen en ningún producto
    restan lo mismo a todos, así que no alteran el orden."""
    return [t for t in _norm(query).split() if len(t) > 2 and t not in STOPWORDS]


def _match(product: Product, tokens: list[str]) -> float:
    """Cuánto encaja el producto con lo que escribió el usuario (nombre, marca y ventajas)."""
    if not tokens:
        return 0.0
    hay = _norm(f"{product.name} {product.brand}")
    return sum(1 for t in tokens if t in hay) / len(tokens)


def _rank01(values: list[float], v: float, higher_is_better: bool = True) -> float:
    lo, hi = min(values), max(values)
    if hi == lo:
        return 0.5
    r = (v - lo) / (hi - lo)
    return r if higher_is_better else 1 - r


def build_candidates(repo: Repository, params: SearchParams, today: date,
                     coupons: list[Coupon] | None = None) -> list[Candidate]:
    from ..services.catalog import best_offer   # import diferido: evita el ciclo core ↔ servicios
    cat = params.category
    products = [p for p in repo.products.values() if p.category == cat]
    if not params.include_refurbished:
        products = [p for p in products if p.condition != "refurbished"]
    if not params.include_previous:
        newest: dict[str, int] = {}
        for p in products:
            if p.family:
                newest[p.family] = max(newest.get(p.family, 0), p.model_year)
        products = [p for p in products if not p.family or p.model_year >= newest[p.family]]

    if params.size and CATEGORIES[cat].get("sizes"):
        products = [p for p in products if params.size in p.sizes]

    if params.seed and params.seed in repo.products and params.seed not in {p.id for p in products}:
        seed = repo.products[params.seed]
        if seed.category == cat:
            products.append(seed)

    tokens = query_tokens(params.query, cat)

    cands: list[Candidate] = []
    for p in products:
        v = best_offer(repo, p, today, coupons)
        if not v or (v.final > params.budget and p.id != params.seed):
            continue
        cands.append(Candidate(p, v.offer, v.store, v.insight, v.coupons, v.base_total, v.final))
    if not cands:
        return []

    metas = CATEGORIES[cat]["specs"]
    finals = [c.final for c in cands]
    years = [c.product.model_year for c in cands]
    for c in cands:
        f = {
            "value": _rank01(finals, c.final, higher_is_better=False),
            "quality": quality.normalised(c.product.rating, c.product.reviews),
            "deal": c.insight.deal_score,
            "trust": c.store.trust,
            "newness": _rank01(years, c.product.model_year),
            "brand": repo.brand_tier.get(c.product.brand, 0.5),
            "condition": 1.0 if c.product.condition == "new" else 0.0,
            "returns": min(1.0, c.store.return_days / 30),
            "match": _match(c.product, tokens),
        }
        for i, m in enumerate(metas[:4], start=1):
            vals = [float(x.product.specs[m.key]) for x in cands if m.key in x.product.specs]
            v = c.product.specs.get(m.key)
            f[f"spec_{i}"] = 0.5 if v is None or not vals else _rank01(vals, float(v), m.higher_is_better)
        c.features = f
    top = max(c.features["match"] for c in cands)
    if top > 0:
        for c in cands:
            c.features["match"] /= top
    for c in cands:
        c.pros, c.cons = pros_and_cons(c.product, [x.product for x in cands], c.final, finals,
                                       c.store.return_days)
    return cands


def boosted_features(category: str, priorities: list[str]) -> set[str]:
    out: set[str] = set()
    metas = CATEGORIES[category]["specs"]
    for pr in priorities:
        if pr == "Calidad/precio":
            out |= {"value", "quality"}
        elif pr == "Marca conocida":
            out.add("brand")
        elif pr == "Devolución fácil":
            out.add("returns")
        for i, m in enumerate(metas[:4], start=1):
            if m.priority == pr:
                out.add(f"spec_{i}")
    return out


def classify(challenger: Candidate, champion: Candidate) -> str:
    p, q = challenger.product, champion.product
    if p.condition == "refurbished":
        return "Reacondicionado"
    if p.family and p.family == q.family and p.model_year < q.model_year:
        return "Modelo anterior"
    if challenger.final <= champion.final * 0.8:
        return "Más barato"
    if challenger.final >= champion.final * 1.1 and challenger.features["quality"] >= champion.features["quality"]:
        return "Gama superior"
    return "Rival directo"


def choose_champion(cands: list[Candidate], weights: dict[str, float], seed: str | None = None) -> Candidate:
    if seed:
        for c in cands:
            if c.id == seed:
                return c
    return max(cands, key=lambda c: pref.utility(weights, c.features))


def choose_challenger(cands: list[Candidate], champion: Candidate, weights: dict[str, float],
                      shown: set[str], kinds_shown: set[str]) -> Candidate | None:
    """El rival que más enseña: un duelo reñido y, a ser posible, de un tipo aún no visto."""
    best, best_score = None, -1.0
    for c in cands:
        if c.id == champion.id or c.id in shown:
            continue
        p = pref.prob_prefers(weights, champion.features, c.features)
        closeness = 1 - abs(p - 0.5) * 2
        kind = classify(c, champion)
        score = closeness + (0.35 if kind not in kinds_shown else 0.0)
        if score > best_score:
            best, best_score = c, score
    if best is not None:
        best.kind = classify(best, champion)
    return best
