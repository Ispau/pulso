from datetime import date, timedelta

from pulso.engine.pricing import discount_truth
from pulso.engine.reliability import CouponStats, effective, posterior
from pulso.models import PricePoint
from pulso.services.catalog import offer_views
from pulso.services.deals import alternatives, coupon_catalog, deals
from pulso.sources.demo import DemoSource

TODAY = date(2026, 12, 19)


def test_misleading_list_price_is_detected():
    hist = [PricePoint(TODAY - timedelta(days=i), 100) for i in range(90, 0, -1)]
    real, claimed, misleading, warning = discount_truth(hist, 99, 170, TODAY)
    assert claimed > 0.4 and real < 0.02 and misleading and "engañoso" in warning
    assert not discount_truth(hist, 80, 110, TODAY)[2]


def test_bayesian_coupon_reliability_learns_from_reports():
    assert posterior(0.9, CouponStats(0, 8)) < 0.6
    assert posterior(0.5, CouponStats(20, 0)) > 0.8
    assert posterior(0.9, CouponStats(0, 4, None, 4)) < 0.4


def test_deals_are_real_and_from_verified_stores():
    repo = DemoSource(TODAY).load()
    ds = deals(repo, TODAY)
    assert ds and all(d.offer.store.verified for d in ds)
    assert all(d.real_discount >= 0.05 or "Mínimo histórico" in d.badges for d in ds)
    assert ds == sorted(ds, key=lambda d: -d.score)


def test_offer_views_hide_unverified_and_sort_by_final():
    repo = DemoSource(TODAY).load()
    views, hidden = offer_views(repo, repo.products["nimbus-anc2"], TODAY)
    assert hidden == 1 and views
    finals = [v.final for v in views]
    assert finals[0] == min(finals) or views[0].store.trust >= views[1].store.trust


def test_coupon_catalog_and_reports_change_ranking_inputs():
    repo = DemoSource(TODAY).load()
    cat = coupon_catalog(repo, TODAY, repo.coupons)
    codes = {e.coupon.code for e in cat}
    assert "VERANO15" not in codes          # caducado
    assert "SUPER50" not in codes           # poco fiable
    assert all(e.products > 0 for e in cat)
    worse = effective(repo.coupons, {"a-20": CouponStats(0, 15)})
    assert next(c for c in worse if c.id == "a-20").success_rate < 0.5


def test_alternatives():
    repo = DemoSource(TODAY).load()
    alts = alternatives(repo, repo.products["lumen-oled55"], TODAY)
    assert len(alts) == 3 and all(p.category == "televisores" for p, _, _ in alts)
    assert any(why == "Otra generación del mismo modelo" for _, _, why in alts)
