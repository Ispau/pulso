from datetime import date

from pulso.models import Store
from pulso.sources.feed_csv import CsvFeedSource


def test_awin_csv_is_mapped(tmp_path):
    f = tmp_path / "feed.csv"
    f.write_text(
        "aw_product_id,product_name,brand_name,search_price,delivery_cost,aw_deep_link,merchant_image_url,merchant_category,in_stock\n"
        "1,Auriculares Bluetooth X,Marca,\"59,90 €\",0,https://mitienda.es/p/1,https://mitienda.es/1.jpg,Audio,1\n"
        "2,Funda de silicona,Marca,9,0,https://mitienda.es/p/2,,Accesorios,1\n",
        encoding="utf-8")
    repo = CsvFeedSource(f, Store("s", "Mi tienda", "mitienda.es", True, 0.8), today=date(2026, 12, 19)).load()
    assert len(repo.products) == 1          # la funda no encaja en ninguna categoría
    p = next(iter(repo.products.values()))
    assert p.category == "auriculares" and p.image_url.endswith("1.jpg")
