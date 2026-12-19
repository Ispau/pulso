from datetime import date

import pytest

from pulso.search.index import SearchIndex, parse
from pulso.search.text import stem, tokens
from pulso.sources.demo import DemoSource

TODAY = date(2026, 12, 19)


@pytest.fixture(scope="module")
def ix():
    return SearchIndex(DemoSource(TODAY).load())


def ids(res, n=3):
    return [h.product.id for h in res.hits[:n]]


def test_spanish_normalisation():
    assert stem("auriculares") == "auricular" and stem("relojes") == "reloj" and stem("zapatillas") == "zapatilla"
    assert tokens("Cascos con cancelación de ruido") == ["auricular", "anc", "anc"]
    assert tokens("tele 55\"") == ["televisor", "55", "pulgada"]


def test_natural_language_filters():
    q = parse("portátil 16 GB menos de 900 €")
    assert q.max_price == 900 and q.gb == 16
    q = parse('tele de 55 pulgadas desde 300 euros reacondicionada')
    assert q.inches == 55 and q.min_price == 300 and q.condition == "refurbished"
    assert parse("zapatillas talla 42").size == "42"


def test_typo_correction(ix):
    res = ix.search("auriculres sonda", TODAY)
    assert res.category == "auriculares" and ids(res, 1) == ["sonda-q5"]
    assert res.did_you_mean and "auricular" in res.did_you_mean


def test_feature_and_intent_ranking(ix):
    assert ids(ix.search("cascos con cancelación de ruido", TODAY), 3)[0].startswith("nimbus-anc")
    assert "kora-air" not in ids(ix.search("cascos con cancelación de ruido", TODAY), 3)
    assert ids(ix.search("chaqueta para el frío", TODAY), 1) == ["cumbre-down"]
    assert ids(ix.search("lavadora silenciosa", TODAY), 1) == ["nimbus-w10"]
    assert ids(ix.search("portátil ligero", TODAY), 1) == ["lumen-air13"]
    assert ids(ix.search("tele oled", TODAY), 2) == ["lumen-oled55-25", "lumen-oled55"] or \
        set(ids(ix.search("tele oled", TODAY), 2)) == {"lumen-oled55-25", "lumen-oled55"}


def test_hard_filters_are_respected(ix):
    res = ix.search("auriculares menos de 100 €", TODAY)
    assert res.hits and all(h.offer.final <= 100 for h in res.hits)
    res = ix.search("zapatillas talla 45", TODAY)
    assert res.hits and all("45" in h.product.sizes for h in res.hits)
    res = ix.search("tablet reacondicionada", TODAY)
    assert ids(res, 1) == ["nimbus-pad-r"]


def test_nonsense_returns_nothing(ix):
    assert ix.search("xyzzy qwerty", TODAY).hits == []


def test_suggestions(ix):
    s = ix.suggest("aur")
    assert s[0] == {"type": "category", "id": "auriculares", "label": "Auriculares"}
    assert any(x["type"] == "product" for x in ix.suggest("lumen"))
