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
from .engine.quality import bayesian_stars
from .engine.specs import CATEGORIES, GROUPS, detect_category
from .images import product_svg
from .models import Store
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
    app = FastAPI(title="Pulso", version="0.1.0", description="Motor de decisión de compra por comparación cara a cara.")
    app.state.today = today
    app.state.repo = repo
    app.state.db = store or dbmod.Store()

    def day() -> date:
        return app.state.today or date.today()

    def repository() -> Repository:
        if app.state.repo is None:
            app.state.repo = load_repository(day())
        return app.state.repo

    def candidates(state: dict) -> list[Candidate]:
        return build_candidates(repository(), SearchParams(**state["params"]), day())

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
            "price_insight": {"label": c.insight.label, "tone": c.insight.tone, "verdict": c.insight.verdict,
                              "verdict_text": c.insight.verdict_text, "minimum": _euros(c.insight.minimum),
                              "median": _euros(c.insight.median), "days_tracked": c.insight.days_tracked},
            "pros": c.pros, "cons": c.cons,
            "coupons": [{"label": a.label, "code": a.coupon.code, "final": _euros(a.final), "saving": _euros(a.saving),
                         "found": a.coupon.found_at.isoformat(), "confidence": a.confidence} for a in c.coupons],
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
        params = SearchParams(req.category, req.query, req.budget, req.priorities,
                              req.include_refurbished, req.include_previous, req.size)
        cands = build_candidates(repository(), params, day())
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
