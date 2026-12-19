from datetime import date, timedelta

from pulso.engine import coupons as coup
from pulso.engine import preferences as pref
from pulso.engine import session as sess
from pulso.engine.core import SearchParams, build_candidates
from pulso.engine.pricing import analyse, next_sale_event
from pulso.engine.quality import bayesian_stars
from pulso.models import Coupon, PricePoint
from pulso.sources.demo import DemoSource

TODAY = date(2026, 12, 19)


def hist(prices):
    return [PricePoint(TODAY - timedelta(days=len(prices) - i), p) for i, p in enumerate(prices)]


def test_historical_minimum_means_buy_now():
    h = hist([120] * 60 + [100] * 5 + [118] * 60)
    ins = analyse(h, 99, TODAY)
    assert ins.verdict == "buy_now" and ins.tone == "good" and ins.deal_score == 1.0


def test_wait_before_january_sales_when_price_is_high():
    ins = analyse(hist([100] * 120), 112, TODAY)
    assert ins.verdict == "wait" and "enero" in ins.verdict_text


def test_sale_event_detection():
    assert next_sale_event(date(2026, 11, 25))[1] == 0         # en pleno Black Friday
    name, days = next_sale_event(TODAY)
    assert "enero" in name and days == 19


def test_coupons_respect_expiry_min_spend_and_reliability():
    cs = [
        Coupon("ok", "s", "OK10", "fixed", 10, 50, TODAY, TODAY + timedelta(days=5), TODAY, 0.9),
        Coupon("exp", "s", "OLD", "fixed", 30, 0, TODAY, TODAY - timedelta(days=1), TODAY, 0.9),
        Coupon("min", "s", "BIG", "fixed", 40, 500, TODAY, None, TODAY, 0.9),
        Coupon("bad", "s", "FAKE", "percent", 50, 0, TODAY, None, TODAY - timedelta(days=30), 0.15),
        Coupon("cat", "s", "CAM", "percent", 20, 0, TODAY, None, TODAY, 0.9, ("camaras",)),
    ]
    got = coup.best_coupons(cs, "s", "auriculares", 100, 0, TODAY)
    assert [a.coupon.id for a in got] == ["ok"]
    assert got[0].final == 90 and got[0].label == "-10 €"


def test_bayesian_stars_punish_tiny_samples():
    assert bayesian_stars(5.0, 3) < bayesian_stars(4.6, 3000)


def test_preference_update_moves_weights_toward_winner():
    w = dict(pref.BASE_WEIGHTS)
    a = {k: 0.5 for k in pref.FEATURES} | {"spec_1": 1.0}
    b = {k: 0.5 for k in pref.FEATURES} | {"spec_1": 0.0}
    w2 = pref.update(w, a, b, 0.6)
    assert w2["spec_1"] > w["spec_1"] and w2["value"] == w["value"]


def test_untrusted_store_never_selected_even_if_cheaper():
    repo = DemoSource(TODAY).load()
    cands = build_candidates(repo, SearchParams("auriculares", budget=1000), TODAY)
    assert cands and all(c.store.verified for c in cands)
    assert all(c.store.id != "chollos-ya" for c in cands)


def test_budget_and_filters():
    repo = DemoSource(TODAY).load()
    cands = build_candidates(repo, SearchParams("auriculares", budget=100, include_refurbished=False), TODAY)
    assert all(c.final <= 100 for c in cands)
    assert all(c.product.condition == "new" for c in cands)
    no_prev = build_candidates(repo, SearchParams("auriculares", budget=1000, include_previous=False), TODAY)
    assert "nimbus-anc1" not in {c.id for c in no_prev}


def test_every_candidate_has_pros_and_cons():
    repo = DemoSource(TODAY).load()
    for cat in ("auriculares", "moviles", "portatiles", "relojes", "tablets", "camaras"):
        for c in build_candidates(repo, SearchParams(cat, budget=5000), TODAY):
            assert c.pros and c.cons


def test_session_flow_and_undo_are_consistent():
    repo = DemoSource(TODAY).load()
    params = SearchParams("auriculares", budget=300, priorities=["Batería"])
    cands = build_candidates(repo, params, TODAY)
    st = sess.new_state(cands, params, None)
    first = (st["champion"], st["challenger"])
    st, learned = sess.pick(st, cands, "challenger")
    assert learned and st["champion"] == first[1]
    st = sess.undo(st, cands)
    assert (st["champion"], st["challenger"]) == first and not st["rounds"]
    rounds = 0
    while not st["done"]:
        st, _ = sess.pick(st, cands, "champion")
        rounds += 1
    assert rounds == st["max_rounds"]


def test_category_detection():
    from pulso.engine.specs import detect_category
    assert detect_category("Quiero una cafetera con espumador") == "cafeteras"
    assert detect_category("robot aspirador que friegue") == "aspiradores"
    assert detect_category("zapatillas de running") == "zapatillas"
    assert detect_category("una tele OLED grande") == "televisores"
    assert detect_category("algo bonito") is None


def test_fashion_size_filter_and_fit_advice():
    repo = DemoSource(TODAY).load()
    cands = build_candidates(repo, SearchParams("zapatillas", budget=300, size="45"), TODAY)
    assert cands and all("45" in c.product.sizes for c in cands)
    run = build_candidates(repo, SearchParams("zapatillas", budget=300), TODAY)
    paso = next(c for c in run if c.id == "paso-run")
    assert "Talla pequeña: pide una más" in paso.cons


def test_all_categories_have_candidates_and_category_coupons():
    from pulso.engine.specs import CATEGORIES
    repo = DemoSource(TODAY).load()
    for cat, meta in CATEGORIES.items():
        cands = build_candidates(repo, SearchParams(cat, budget=5000), TODAY)
        assert len(cands) >= 4, cat
    lav = build_candidates(repo, SearchParams("lavadoras", budget=5000), TODAY)
    assert any(a.coupon.code == "HOGAR30" for c in lav for a in c.coupons)
