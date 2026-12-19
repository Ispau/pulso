"""Buscador de productos.

Cómo entiende una búsqueda como «auriculres sonda con cancelación de ruido menos de 200 €»:

1. **Filtros en lenguaje natural**: precio máximo/mínimo, pulgadas, GB, talla, estado
   (reacondicionado o nuevo). Se extraen y se quitan del texto.
2. **Normalización**: minúsculas, sin tildes, sin palabras vacías, sinónimos (tele → televisor,
   cascos → auricular) y raíces (auriculares → auricular).
3. **Corrección de erratas**: los términos que no existen en el catálogo se corrigen con
   trigramas + distancia de edición (auriculres → auricular) y se avisa: «¿Quisiste decir…?».
4. **Relevancia BM25 por campos**: nombre, marca, categoría y etiquetas derivadas de las
   especificaciones (anc, oled, gps, 4k, impermeable, 256gb…) con pesos distintos.
5. **Orden final**: relevancia + calidad (media bayesiana) + chollo real + confianza en la tienda.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date

from ..engine.quality import normalised as quality_norm
from ..engine.specs import CATEGORIES
from ..models import Coupon, Product
from ..services.catalog import OfferView, best_offer
from ..sources.base import Repository
from .text import levenshtein, plain, stem, tokens, trigrams

FIELD_WEIGHTS = {"name": 3.0, "brand": 2.5, "category": 2.0, "tags": 1.5}
K1, B = 1.2, 0.75

# Etiquetas que se derivan de especificaciones booleanas.
BOOL_TAGS = {"anc": ["anc", "cancelacion", "ruido"], "gps": ["gps"], "hdmi21": ["hdmi", "gaming", "consola", "jugar"],
             "video_4k": ["4k"], "waterproof": ["impermeable", "lluvia", "agua"], "packable": ["plegable"],
             "mop": ["friega", "fregona", "mopa"], "milk": ["leche", "espumador", "capuchino"],
             "two_zones": ["doble", "cesta"]}


# Adjetivos que expresan una preferencia sobre una especificación: (claves posibles, mayor es mejor).
INTENTS = {
    "silencios": (("noise_db",), False), "silenciosa": (("noise_db",), False), "silencioso": (("noise_db",), False),
    "ligero": (("weight_g", "weight_kg"), False), "ligera": (("weight_g", "weight_kg"), False),
    "liviano": (("weight_g", "weight_kg"), False), "compacto": (("weight_g",), False), "compacta": (("weight_g",), False),
    "potente": (("suction_pa", "cpu_score", "ram_gb"), True), "rapido": (("cpu_score", "cook_score"), True),
    "bateria": (("battery_h", "battery_mah", "battery_days", "battery_min"), True),
    "autonomia": (("battery_h", "battery_mah", "battery_days", "battery_min"), True),
    "grande": (("screen_in", "capacity_kg", "capacity_l"), True), "capacidad": (("capacity_kg", "capacity_l"), True),
    "eficiente": (("energy_kwh",), False), "ahorro": (("energy_kwh", "cost_cup"), False),
    "comoda": (("comfort",), True), "comodo": (("comfort",), True), "calentito": (("warmth",), True),
    "abrigado": (("warmth",), True), "frio": (("warmth",), True), "sonido": (("sound",), True),
    "foto": (("camera_score", "image_score"), True), "camara": (("camera_score",), True),
}


# Palabras de las listas de categoría que en realidad describen un tipo o rasgo concreto:
# sirven para detectar la categoría, pero también deben ordenar por relevancia.
FEATURE_WORDS = {"anc", "oled", "running", "espresso", "capsulas", "superautomatica", "gopro", "iphone",
                 "macbook", "ipad", "roomba", "plumifero", "parka", "chubasquero", "smart tv", "reflex",
                 "mirrorless", "robot aspirador", "escoba", "sin aceite", "air fryer", "secadora", "android",
                 "sneaker", "deportiva", "calzado", "zapato", "pulsera", "cazadora", "fotografia", "lava"}


@dataclass
class ParsedQuery:
    raw: str
    text: str
    terms: list[str]
    max_price: float | None = None
    min_price: float | None = None
    inches: float | None = None
    gb: int | None = None
    size: str | None = None
    condition: str | None = None
    corrections: dict[str, str] = field(default_factory=dict)
    intents: list = field(default_factory=list)

    @property
    def filters(self) -> list[dict]:
        out = []
        if self.max_price is not None:
            out.append({"key": "max_price", "label": f"Hasta {self.max_price:g} €"})
        if self.min_price is not None:
            out.append({"key": "min_price", "label": f"Desde {self.min_price:g} €"})
        if self.inches:
            out.append({"key": "inches", "label": f'{self.inches:g}"'})
        if self.gb:
            out.append({"key": "gb", "label": f"{self.gb} GB o más"})
        if self.size:
            out.append({"key": "size", "label": f"Talla {self.size.upper()}"})
        if self.condition:
            out.append({"key": "condition", "label": "Reacondicionado" if self.condition == "refurbished" else "Nuevo"})
        return out


_PRICE_MAX = re.compile(r"(?:menos de|hasta|maximo|max\.?|por debajo de|bajo|<|inferior a)\s*(\d+(?:[.,]\d+)?)\s*(?:€|euros?|eur\b)?")
_PRICE_MIN = re.compile(r"(?:mas de|desde|minimo|por encima de|>|superior a)\s*(\d+(?:[.,]\d+)?)\s*(?:€|euros?|eur\b)?")
_PRICE_BARE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:€|euros?|eur\b)")
_INCHES = re.compile(r"(\d{2,3}(?:[.,]\d)?)\s*(?:\"|”|pulgadas?|pulg\b|inch)")
_GB = re.compile(r"(\d{1,4})\s*(?:gb|gigas?)\b")
_SIZE = re.compile(r"\btalla\s+([a-z0-9]{1,3})\b")


def parse(query: str) -> ParsedQuery:
    q = plain(query).replace("€", " € ")
    pq = ParsedQuery(raw=query, text="", terms=[])

    def take(rx, conv):
        nonlocal q
        m = rx.search(q)
        if not m:
            return None
        q = q[: m.start()] + " " + q[m.end():]
        return conv(m.group(1))

    num = lambda v: float(v.replace(",", "."))   # noqa: E731
    pq.max_price = take(_PRICE_MAX, num)
    pq.min_price = take(_PRICE_MIN, num)
    if pq.max_price is None:
        pq.max_price = take(_PRICE_BARE, num)
    pq.inches = take(_INCHES, num)
    gb = take(_GB, int)
    pq.gb = gb
    size = take(_SIZE, str)
    pq.size = size.upper() if size else None
    t = tokens(q)
    if "reacondicionado" in t:
        pq.condition = "refurbished"
        t = [x for x in t if x != "reacondicionado"]
    elif "nuevo" in t:
        pq.condition = "new"
        t = [x for x in t if x != "nuevo"]
    pq.terms = [x for x in t if x not in ("pulgada", "talla")]
    pq.text = q.strip()
    return pq


@dataclass
class SearchHit:
    product: Product
    offer: OfferView
    score: float
    relevance: float
    matched: list[str]


@dataclass
class SearchResponse:
    query: ParsedQuery
    hits: list[SearchHit]
    category: str | None
    did_you_mean: str | None
    total: int


class SearchIndex:
    def __init__(self, repo: Repository):
        self.repo = repo
        self.docs: dict[str, dict[str, list[str]]] = {}
        self.postings: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(dict))
        self.avglen: dict[str, float] = {}
        self.vocab: set[str] = set()
        self.tri: dict[str, set[str]] = defaultdict(set)
        self.brands = {plain(p.brand) for p in repo.products.values()}
        self._build()

    # ---------- Construcción ----------
    def _tags(self, p: Product) -> list[str]:
        tags: list[str] = []
        for key, v in p.specs.items():
            if isinstance(v, bool):
                if v:
                    tags += BOOL_TAGS.get(key, [key])
            elif key in ("storage_gb", "ram_gb"):
                tags.append(f"{int(v)}gb")
            elif key == "screen_in":
                tags.append(f"{v:g}".replace(".", ","))
        if p.condition == "refurbished":
            tags.append("reacondicionado")
        tags.append(str(p.model_year))
        return [stem(plain(t)) for t in tags]

    def _build(self) -> None:
        lengths: dict[str, list[int]] = defaultdict(list)
        for p in self.repo.products.values():
            meta = CATEGORIES.get(p.category, {})
            fields = {
                "name": tokens(p.name, drop_stopwords=True),
                "brand": tokens(p.brand),
                "category": tokens(" ".join([meta.get("label", "")] + [k for k in meta.get("keywords", [])
                                                                        if k not in FEATURE_WORDS])),
                "tags": self._tags(p),
            }
            self.docs[p.id] = fields
            for f, toks in fields.items():
                lengths[f].append(len(toks))
                for t, n in Counter(toks).items():
                    self.postings[t][f][p.id] = n
                    self.vocab.add(t)
        self.avglen = {f: (sum(v) / len(v) if v else 1.0) for f, v in lengths.items()}
        for w in self.vocab:
            for g in trigrams(w):
                self.tri[g].add(w)

    # ---------- Búsqueda ----------
    def correct(self, term: str) -> str | None:
        if term in self.vocab or len(term) < 4 or term.isdigit():
            return None
        cand: Counter = Counter()
        for g in trigrams(term):
            for w in self.tri.get(g, ()):
                cand[w] += 1
        best, best_d = None, 99
        limit = 1 if len(term) <= 5 else 2
        for w, _ in cand.most_common(25):
            d = levenshtein(term, w, limit)
            if d <= limit and (d < best_d or (d == best_d and len(w) < len(best or w * 2))):
                best, best_d = w, d
        return best

    def _idf(self, term: str) -> float:
        n = len(self.docs)
        df = len({pid for f in self.postings.get(term, {}).values() for pid in f})
        return math.log(1 + (n - df + 0.5) / (df + 0.5)) if df else 0.0

    def _bm25(self, pid: str, terms: list[str]) -> tuple[float, list[str], bool]:
        """Puntuación, términos encontrados y si alguno aparece fuera del campo categoría."""
        score, matched, strong = 0.0, [], False
        doc = self.docs[pid]
        for t in terms:
            fields = self.postings.get(t)
            if not fields:
                continue
            if t in doc["category"]:
                # La palabra de categoría (auricular, chaqueta…) decide dónde buscar, no el orden.
                matched.append(t)
                continue
            idf = self._idf(t)
            hit = False
            for f, w in FIELD_WEIGHTS.items():
                tf = fields.get(f, {}).get(pid, 0)
                if tf:
                    hit = True
                    strong = strong or f != "category"
                    dl = len(doc[f])
                    score += w * idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / self.avglen[f]))
            if hit:
                matched.append(t)
        return score, matched, strong

    def _intent_bonus(self, p: Product, intents: list) -> float:
        """Premia a los productos que destacan en lo que pide el adjetivo (silenciosa, ligero…)."""
        bonus = 0.0
        for keys, higher in intents:
            key = next((k for k in keys if k in p.specs), None)
            if not key:
                continue
            peers = [float(x.specs[key]) for x in self.repo.products.values()
                     if x.category == p.category and key in x.specs]
            lo, hi = min(peers), max(peers)
            if hi > lo:
                r = (float(p.specs[key]) - lo) / (hi - lo)
                bonus += 3.0 * (r if higher else 1 - r)
        return bonus

    def _category_of(self, terms: list[str]) -> str | None:
        """Categoría si la búsqueda la nombra (auriculares, tele, lavadora…)."""
        votes: Counter = Counter()
        for pid, d in self.docs.items():
            if any(t in d["category"] for t in terms):
                votes[self.repo.products[pid].category] += 1
        if not votes:
            return None
        top, n = votes.most_common(1)[0]
        return top if len(votes) == 1 or n > sum(votes.values()) / 2 else None

    def search(self, query: str, today: date, coupons: list[Coupon] | None = None,
               category: str | None = None, limit: int = 30) -> SearchResponse:
        pq = parse(query)
        fixed_terms = []
        for t in pq.terms:
            c = self.correct(t)
            if c:
                pq.corrections[t] = c
            fixed_terms.append(c or t)
        pq.intents = [INTENTS[t] for t in fixed_terms if t in INTENTS]
        terms = [t for t in fixed_terms if t in self.vocab]
        unknown = [t for t in fixed_terms if t not in self.vocab and t not in INTENTS]
        cat = category or self._category_of(terms)
        if pq.terms and not terms and not pq.intents:
            return SearchResponse(pq, [], cat, None, 0)

        hits: list[SearchHit] = []
        for pid, p in self.repo.products.items():
            if cat and p.category != cat:
                continue
            if pq.condition and p.condition != pq.condition:
                continue
            if pq.size and pq.size not in p.sizes:
                continue
            if pq.gb and not any(p.specs.get(k, 0) >= pq.gb for k in ("storage_gb", "ram_gb")):
                continue
            rel, matched, strong = self._bm25(pid, terms)
            if terms and not matched:
                continue
            # Una búsqueda solo de categoría ("auriculares") no debe premiar nombres que la repiten.
            only_category = bool(matched) and not strong
            descriptive = [t for t in terms if t not in self.docs[pid]["category"]]
            if descriptive and not strong and not pq.intents:
                continue      # pidió un rasgo (anc, oled, sonda…) y este producto no lo tiene
            rel += self._intent_bonus(p, pq.intents)
            if pq.inches and "screen_in" in p.specs:
                rel += max(0.0, 3 - abs(p.specs["screen_in"] - pq.inches) / 3)
            elif pq.inches:
                continue
            offer = best_offer(self.repo, p, today, coupons)
            if not offer:
                continue
            if pq.max_price is not None and offer.final > pq.max_price:
                continue
            if pq.min_price is not None and offer.final < pq.min_price:
                continue
            hits.append(SearchHit(p, offer, 0.0, (0.0 if only_category else rel) + self._intent_bonus(p, pq.intents) * only_category, matched))

        if hits:
            top = max(h.relevance for h in hits)
            for h in hits:
                base = (0.5 * quality_norm(h.product.rating, h.product.reviews)
                        + 0.3 * h.offer.insight.deal_score + 0.2 * h.offer.store.trust)
                h.score = round(0.6 * h.relevance / top + 0.4 * base if top else base, 4)
            hits.sort(key=lambda h: -h.score)

        did_you_mean = None
        if pq.corrections:
            words = plain(query).split()
            fixed = []
            for w in words:
                key = SYNONYM_SAFE(w)
                fixed.append(pq.corrections.get(key, w))
            did_you_mean = " ".join(fixed)
        return SearchResponse(pq, hits[:limit], cat, did_you_mean, len(hits))

    def suggest(self, prefix: str, limit: int = 6) -> list[dict]:
        pre = plain(prefix).strip()
        if len(pre) < 2:
            return []
        out: list[dict] = []
        for cid, c in CATEGORIES.items():
            if plain(c["label"]).startswith(pre) or any(plain(k).startswith(pre) for k in c["keywords"]):
                out.append({"type": "category", "id": cid, "label": c["label"]})
        for p in self.repo.products.values():
            name = plain(p.name)
            if name.startswith(pre) or f" {pre}" in f" {name}" or plain(p.brand).startswith(pre):
                out.append({"type": "product", "id": p.id, "label": p.name})
        return out[:limit]


def SYNONYM_SAFE(word: str) -> str:   # noqa: N802 - pequeño ayudante para mapear palabra → término
    t = tokens(word, drop_stopwords=False)
    return t[0] if t else word
