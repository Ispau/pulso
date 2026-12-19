"""API HTTP de Pulso y servidor de la web."""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db as dbmod
from .engine import preferences as pref
from .engine import session as sess
from .engine.core import Candidate, SearchParams, build_candidates
from .engine import reliability
from .engine.quality import bayesian_stars
from .engine.specs import CATEGORIES, GROUPS, detect_category
from .images import product_svg
from .models import Coupon, Product, Store
from .search.index import SearchIndex
from .services import deals as dealsvc
from .services.catalog import OfferView, offer_views
from .engine.proscons import pros_and_cons
from .sources.base import Repository
from .sources.demo import DemoSource
from .sources.feed_csv import CsvFeedSource

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


class StartRequest(BaseModel):
    category: str
    query: str = ""
    budget: float = Field(200, gt=0)
    priorities: list[str] = []
    include_refurbished: bool = True
    include_previous: bool = True
    size: str | None = None
    seed: str | None = None


class CouponReport(BaseModel):
    worked: bool


class PickRequest(BaseModel):
    outcome: str = Field(pattern="^(champion|challenger|skip)$")


class AlertRequest(BaseModel):
    offer_id: str
    target_price: float = Field(gt=0)
    contact: str | None = None


def _euros(v: float) -> str:
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (s[:-3] if s.endswith(",00") else s) + " €"


def _sample(history, shipping: float = 0.0, step: int = 7) -> list[dict]:
    """Un punto por semana (y siempre el de hoy), con envío, para dibujar el gráfico de precios."""
    if not history:
        return []
    pts = history[::-1][::step][::-1]
    if pts[-1] is not history[-1]:
        pts.append(history[-1])
    return [{"d": p.day.isoformat(), "p": round(p.price + shipping, 2)} for p in pts]


def load_repository(today: date) -> Repository:
    repo = DemoSource(today).load() if os.environ.get("PULSO_DEMO", "1") == "1" else Repository()
    feed = os.environ.get("PULSO_FEED_CSV")
    if feed:
        name = os.environ.get("PULSO_FEED_STORE", "Tienda del feed")
        domain = os.environ.get("PULSO_FEED_DOMAIN", "")
        repo.merge(CsvFeedSource(feed, Store("feed", name, domain, True, 0.85), today=today).load())
    return repo


def create_app(repo: Repository | None = None, store: dbmod.Store | None = None,
               today: date | None = None) -> FastAPI:
    app = FastAPI(title="Pulso", version="0.2.0", description="Motor de decisión de compra por comparación cara a cara.")
    app.state.today = today
    app.state.repo = repo
    app.state.db = store or dbmod.Store()

    def day() -> date:
        return app.state.today or date.today()

    def repository() -> Repository:
        if app.state.repo is None:
            app.state.repo = load_repository(day())
        return app.state.repo

    def live_coupons() -> list[Coupon]:
        """Cupones con la fiabilidad corregida por los reportes de la comunidad."""
        return reliability.effective(repository().coupons, app.state.db.coupon_stats(day()))

    def search_index() -> SearchIndex:
        r = repository()
        if getattr(app.state, "index_for", None) is not r:
            app.state.index, app.state.index_for = SearchIndex(r), r
        return app.state.index

    def candidates(state: dict) -> list[Candidate]:
        return build_candidates(repository(), SearchParams(**state["params"]), day(), live_coupons())

    def coupon_json(a) -> dict:
        return {"id": a.coupon.id, "label": a.label, "code": a.coupon.code, "final": _euros(a.final),
                "final_value": a.final, "saving": _euros(a.saving), "found": a.coupon.found_at.isoformat(),
                "expires": a.coupon.expires.isoformat() if a.coupon.expires else None,
                "min_spend": a.coupon.min_spend, "confidence": a.confidence,
                "reliability": reliability.label(a.confidence)}

    def insight_json(ins) -> dict:
        return {"label": ins.label, "tone": ins.tone, "verdict": ins.verdict, "verdict_text": ins.verdict_text,
                "minimum": _euros(ins.minimum), "median": _euros(ins.median), "days_tracked": ins.days_tracked,
                "real_discount": ins.real_discount, "claimed_discount": ins.claimed_discount,
                "misleading": ins.misleading, "warning": ins.warning}

    def offer_json(v: OfferView) -> dict:
        o = v.offer
        return {"offer_id": o.id, "store": {"id": v.store.id, "name": v.store.name, "trust": v.store.trust,
                                           "shipping_days": v.store.shipping_days, "return_days": v.store.return_days},
                "price": _euros(o.price), "shipping": _euros(o.shipping) if o.shipping else "Gratis",
                "list_price": _euros(o.list_price) if o.list_price else None,
                "base": _euros(v.base_total), "base_value": v.base_total,
                "final": _euros(v.final), "final_value": v.final,
                "best_coupon": coupon_json(v.best_coupon) if v.best_coupon else None,
                "coupons": [coupon_json(a) for a in v.coupons], "insight": insight_json(v.insight),
                "history": _sample(o.history, o.shipping),
                "buy_url": f"/go/{o.id}", "product_url": f"/go/{o.id}?dest=product"}

    def summary_json(p: Product, v: OfferView) -> dict:
        return {"id": p.id, "name": p.name, "brand": p.brand, "category": p.category,
                "category_label": CATEGORIES[p.category]["label"], "condition": p.condition,
                "image": p.image_url or f"/api/images/{p.id}.svg",
                "rating": {"stars": round(p.rating, 1), "reviews": p.reviews},
                "store": v.store.name, "final": _euros(v.final), "final_value": v.final,
                "base": _euros(v.base_total), "coupons": len(v.coupons),
                "insight": insight_json(v.insight), "sizes": list(p.sizes)}

    def card(c: Candidate, role: str, peers: int) -> dict:
        p, o = c.product, c.offer
        return {
            "role": role, "kind": c.kind, "product_id": p.id, "offer_id": o.id,
            "name": p.name, "brand": p.brand, "condition": p.condition, "year": p.model_year,
            "image": p.image_url or f"/api/images/{p.id}.svg",
            "store": {"name": c.store.name, "verified": c.store.verified, "trust": c.store.trust,
                      "shipping_days": c.store.shipping_days, "return_days": c.store.return_days},
            "sizes": list(p.sizes), "fit": p.fit,
            "history": _sample(o.history, o.shipping),
            "price": _euros(c.base_total), "price_value": c.base_total,
            "final": _euros(c.final), "final_value": c.final, "saving": _euros(c.base_total - c.final),
            "saving_value": round(c.base_total - c.final, 2),
            "rating": {"stars": round(p.rating, 1), "bayes": bayesian_stars(p.rating, p.reviews), "reviews": p.reviews},
            "price_insight": insight_json(c.insight),
            "pros": c.pros, "cons": c.cons,
            "coupons": [coupon_json(a) for a in c.coupons],
            "buy_url": f"/go/{o.id}", "product_url": f"/go/{o.id}?dest=product",
            "competitors": peers,
        }

    def view(sid: str, state: dict) -> dict:
        cands = candidates(state)
        idx = {c.id: c for c in cands}
        out = {"id": sid, "done": state["done"], "round": len(state["rounds"]) + (0 if state["done"] else 1),
               "rounds": state["max_rounds"], "can_undo": bool(state["rounds"]), "params": state["params"],
               "candidates": len(cands)}
        champ = idx.get(state["champion"]) if state["champion"] else None
        if champ is None:
            out.update(winner=None, champion=None, challenger=None)
            return out
        if state["done"]:
            out["winner"] = card(champ, "winner", len(cands))
            runner = sorted((c for c in cands if c.id != champ.id),
                            key=lambda c: -pref.utility(state["weights"], c.features))
            out["runner_up"] = card(runner[0], "runner_up", len(cands)) if runner else None
        else:
            out["champion"] = card(champ, "champion", len(cands))
            chal = idx[state["challenger"]]
            chal.kind = state["kind"] or chal.kind
            out["challenger"] = card(chal, "challenger", len(cands))
        return out

    # --- API -------------------------------------------------------------
    @app.get("/api/health")
    def health():
        r = repository()
        return {"ok": True, "products": len(r.products), "offers": len(r.offers), "today": day().isoformat(),
                **app.state.db.stats()}

    @app.get("/api/categories")
    def categories():
        return {"demo": os.environ.get("PULSO_DEMO", "1") == "1",
                "groups": [{"id": g, "label": label} for g, label in GROUPS.items()],
                "categories": [{"id": k, "label": v["label"], "group": v["group"], "priorities": v["priorities"],
                                "budget": v["budget"], "presets": v["presets"], "sizes": v.get("sizes", [])}
                               for k, v in CATEGORIES.items()]}

    @app.get("/api/detect")
    def detect(q: str = ""):
        """Adivina la categoría de lo que escribe el usuario (\"quiero una cafetera\" → cafeteras)."""
        return {"category": detect_category(q)}

    @app.post("/api/sessions")
    def start(req: StartRequest):
        if req.category not in CATEGORIES:
            raise HTTPException(400, "Categoría desconocida")
        if req.seed and (req.seed not in repository().products
                         or repository().products[req.seed].category != req.category):
            raise HTTPException(400, "El producto elegido no pertenece a esa categoría")
        params = SearchParams(req.category, req.query, req.budget, req.priorities,
                              req.include_refurbished, req.include_previous, req.size, req.seed)
        cands = build_candidates(repository(), params, day(), live_coupons())
        state = sess.new_state(cands, params, app.state.db.global_weights(req.category))
        sid = app.state.db.create_session(state)
        return view(sid, state)

    def _load(sid: str) -> dict:
        state = app.state.db.get_session(sid)
        if state is None:
            raise HTTPException(404, "Sesión no encontrada")
        return state

    @app.get("/api/sessions/{sid}")
    def get_session(sid: str):
        return view(sid, _load(sid))

    @app.post("/api/sessions/{sid}/pick")
    def pick(sid: str, req: PickRequest):
        state = _load(sid)
        cands = candidates(state)
        state, learned = sess.pick(state, cands, req.outcome)
        if learned:
            cat = state["params"]["category"]
            gw = app.state.db.global_weights(cat) or dict(pref.BASE_WEIGHTS)
            app.state.db.save_global_weights(cat, pref.update(gw, learned[0], learned[1], pref.GLOBAL_LR))
        app.state.db.save_session(sid, state)
        return view(sid, state)

    @app.post("/api/sessions/{sid}/undo")
    def undo(sid: str):
        state = sess.undo(_load(sid), candidates(_load(sid)))
        app.state.db.save_session(sid, state)
        return view(sid, state)

    @app.get("/api/sessions/{sid}/weights")
    def weights(sid: str):
        """Lo que el motor ha aprendido de esta persona (transparencia)."""
        return _load(sid)["weights"]

    # --- Buscador -----------------------------------------------------------
    @app.get("/api/search")
    def search(q: str = "", category: str | None = None, limit: int = 30):
        if category and category not in CATEGORIES:
            raise HTTPException(400, "Categoría desconocida")
        res = search_index().search(q, day(), live_coupons(), category, max(1, min(limit, 60)))
        return {"query": q, "category": res.category,
                "category_label": CATEGORIES[res.category]["label"] if res.category else None,
                "did_you_mean": res.did_you_mean, "filters": res.query.filters, "total": res.total,
                "results": [summary_json(h.product, h.offer) | {"score": h.score, "matched": h.matched}
                            for h in res.hits]}

    @app.get("/api/suggest")
    def suggest(q: str = ""):
        return search_index().suggest(q)

    # --- Ficha de producto ------------------------------------------------------
    @app.get("/api/products/{product_id}")
    def product(product_id: str):
        r = repository()
        p = r.products.get(product_id)
        if not p:
            raise HTTPException(404, "Producto no encontrado")
        coupons = live_coupons()
        views, hidden = offer_views(r, p, day(), coupons)
        if not views:
            raise HTTPException(404, "Este producto no está disponible en tiendas verificadas")
        best = views[0]
        peers = [x for x in r.products.values() if x.category == p.category]
        peer_finals = []
        for x in peers:
            vv, _ = offer_views(r, x, day(), coupons)
            if vv:
                peer_finals.append(vv[0].final)
        pros, cons = pros_and_cons(p, peers, best.final, peer_finals, best.store.return_days)
        cheapest_list = max((v.base_total for v in views), default=best.base_total)
        return {
            **summary_json(p, best), "year": p.model_year, "fit": p.fit,
            "specs": {k: v for k, v in p.specs.items()},
            "spec_labels": [{"key": m.key, "label": m.pro.split(":")[0].replace("{v}", "").strip()}
                            for m in CATEGORIES[p.category]["specs"]],
            "pros": pros, "cons": cons, "offers": [offer_json(v) for v in views],
            "hidden_offers": hidden, "best": offer_json(best),
            "spread": _euros(cheapest_list - best.final),
            "alternatives": [summary_json(a, v) | {"why": why}
                             for a, v, why in dealsvc.alternatives(r, p, day(), coupons)],
        }

    # --- Ofertas y cupones --------------------------------------------------------
    @app.get("/api/deals")
    def deals(group: str | None = None, category: str | None = None, max_price: float | None = None,
              limit: int = 30):
        items = dealsvc.deals(repository(), day(), live_coupons(), group, category, max_price, max(1, min(limit, 60)))
        return [summary_json(d.product, d.offer) | {"real_discount": d.real_discount, "badges": d.badges,
                                                     "usual": _euros(d.offer.insight.median + d.offer.offer.shipping)}
                for d in items]

    @app.get("/api/coupons")
    def coupons(store: str | None = None, category: str | None = None):
        out = []
        for e in dealsvc.coupon_catalog(repository(), day(), live_coupons(), store, category):
            c = e.coupon
            label = {"percent": f"-{c.value:g} %", "fixed": f"-{c.value:g} €", "shipping": "Envío gratis"}[c.kind]
            out.append({"id": c.id, "code": c.code, "label": label, "store": e.store_name, "store_id": c.store_id,
                        "applies_to": e.applies_to, "conditions": e.conditions, "expires_in": e.expires_in,
                        "found": c.found_at.isoformat(), "last_verified": c.last_verified.isoformat(),
                        "confidence": e.confidence, "reliability": e.reliability, "products": e.products,
                        "best_example": {"name": e.best_example[0], "id": e.best_example[1],
                                         "saving": _euros(e.best_example[2])} if e.best_example else None})
        return out

    @app.post("/api/coupons/{coupon_id}/report")
    def report_coupon(coupon_id: str, req: CouponReport):
        if coupon_id not in {c.id for c in repository().coupons}:
            raise HTTPException(404, "Cupón no encontrado")
        app.state.db.report_coupon(coupon_id, req.worked)
        c = next(c for c in live_coupons() if c.id == coupon_id)
        from .engine.coupons import confidence
        conf = confidence(c, day())
        return {"confidence": conf, "reliability": reliability.label(conf)}

    @app.post("/api/alerts")
    def alert(req: AlertRequest):
        if req.offer_id not in repository().offers:
            raise HTTPException(404, "Oferta no encontrada")
        return {"id": app.state.db.add_alert(req.offer_id, req.target_price, req.contact)}

    @app.get("/api/images/{product_id}.svg")
    def image(product_id: str):
        p = repository().products.get(product_id)
        if not p:
            raise HTTPException(404)
        return Response(product_svg(p.id, p.category), media_type="image/svg+xml",
                        headers={"Cache-Control": "public, max-age=86400"})

    # --- Salida a la tienda (con control de confianza) ---------------------
    @app.get("/go/{offer_id}")
    def go(offer_id: str, request: Request, dest: str = "buy", s: str | None = None):
        r = repository()
        o = r.offers.get(offer_id)
        st = r.stores.get(o.store_id) if o else None
        if not o or not st or not st.verified:
            raise HTTPException(404, "Oferta no disponible")
        host = urlparse(o.url).hostname or ""
        if st.domain and not (host == st.domain or host.endswith("." + st.domain)):
            raise HTTPException(409, "El enlace no coincide con el dominio verificado de la tienda")
        app.state.db.log_click(offer_id, s, dest)
        if host.endswith(".example"):      # tiendas de la demo: página simulada
            return RedirectResponse(f"/tienda-demo/{offer_id}?dest={dest}", status_code=302)
        return RedirectResponse(o.url, status_code=302)

    @app.get("/tienda-demo/{offer_id}", response_class=HTMLResponse)
    def demo_store(offer_id: str, dest: str = "buy"):
        r = repository()
        o = r.offers.get(offer_id)
        if not o:
            raise HTTPException(404)
        p, st = r.products[o.product_id], r.stores[o.store_id]
        action = "Ficha del producto" if dest == "product" else "Carrito"
        return f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{st.name} · demo</title><body style="font-family:system-ui;background:#f4f3ef;color:#16181d;margin:0;padding:32px;max-width:560px">
<p style="font-size:13px;color:#555">Tienda simulada de la demo de Pulso. Con datos reales, aquí se abriría la web de la tienda.</p>
<h1 style="margin:8px 0">{st.name} — {action}</h1><img src="/api/images/{p.id}.svg" width="160" height="160" alt="">
<h2>{p.name}</h2><p style="font-size:24px;font-weight:700">{_euros(o.price)}</p><p><a href="/">Volver a Pulso</a></p></body></html>"""

    # --- Web ---------------------------------------------------------------
    if WEB_DIR.exists():
        app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

        @app.get("/", include_in_schema=False)
        def index():
            return FileResponse(WEB_DIR / "index.html")

        @app.get("/manifest.webmanifest", include_in_schema=False)
        def manifest():
            return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")

        @app.get("/sw.js", include_in_schema=False)
        def service_worker():
            return FileResponse(WEB_DIR / "sw.js", media_type="text/javascript")

    return app


app = create_app()
