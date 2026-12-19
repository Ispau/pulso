from datetime import date

import pytest
from fastapi.testclient import TestClient

from pulso.api import create_app
from pulso.db import Store
from pulso.sources.demo import DemoSource

TODAY = date(2026, 12, 19)


@pytest.fixture()
def client(tmp_path):
    app = create_app(DemoSource(TODAY).load(), Store(str(tmp_path / "t.db")), TODAY)
    return TestClient(app)


def test_full_pulse(client):
    s = client.post("/api/sessions", json={"category": "auriculares", "budget": 250,
                                           "priorities": ["Batería"]}).json()
    assert s["champion"] and s["challenger"] and not s["done"]
    card = s["champion"]
    for key in ("image", "pros", "cons", "rating", "coupons", "buy_url", "product_url", "price_insight"):
        assert key in card
    while not s["done"]:
        s = client.post(f"/api/sessions/{s['id']}/pick", json={"outcome": "challenger"}).json()
    assert s["winner"]["name"]
    assert client.get("/api/health").json()["community_picks"] >= 1


def test_undo_and_reload(client):
    s = client.post("/api/sessions", json={"category": "moviles", "budget": 900}).json()
    first = s["challenger"]["product_id"]
    s2 = client.post(f"/api/sessions/{s['id']}/pick", json={"outcome": "champion"}).json()
    assert s2["can_undo"]
    s3 = client.post(f"/api/sessions/{s['id']}/undo").json()
    assert s3["challenger"]["product_id"] == first
    assert client.get(f"/api/sessions/{s['id']}").json()["round"] == 1


def test_redirect_only_to_verified_store(client):
    s = client.post("/api/sessions", json={"category": "tablets", "budget": 1000}).json()
    r = client.get(s["champion"]["buy_url"], follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"].startswith("/tienda-demo/")
    assert client.get("/go/orbe-tab10@chollos-ya", follow_redirects=False).status_code == 404


def test_empty_result_and_validation(client):
    s = client.post("/api/sessions", json={"category": "camaras", "budget": 10}).json()
    assert s["champion"] is None and s["done"]
    assert client.post("/api/sessions", json={"category": "coches", "budget": 10}).status_code == 400
    assert client.post(f"/api/sessions/{s['id']}/pick", json={"outcome": "otro"}).status_code == 422


def test_image_and_alert(client):
    r = client.get("/api/images/kora-air.svg")
    assert r.status_code == 200 and r.text.startswith("<svg")
    assert client.post("/api/alerts", json={"offer_id": "kora-air@tienda-a", "target_price": 40}).status_code in (200, 404)


def test_categories_detect_and_history(client):
    data = client.get("/api/categories").json()
    assert {g["id"] for g in data["groups"]} == {"tecnologia", "hogar", "moda"}
    assert any(c["sizes"] for c in data["categories"])
    assert client.get("/api/detect", params={"q": "freidora de aire"}).json()["category"] == "freidoras"
    s = client.post("/api/sessions", json={"category": "chaquetas", "budget": 300, "size": "M",
                                           "priorities": ["Abrigo", "Devolución fácil"]}).json()
    assert s["champion"]["history"] and "M" in s["champion"]["sizes"]
    assert s["params"]["size"] == "M"
    assert client.get("/manifest.webmanifest").status_code == 200
