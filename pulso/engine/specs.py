"""Catálogo de categorías: qué importa en cada una y cómo contarlo.

Para añadir una categoría basta con una entrada aquí (y datos que la alimenten).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SpecMeta:
    key: str
    higher_is_better: bool
    pro: str            # plantilla cuando destaca
    con: str            # plantilla cuando flojea
    priority: str | None = None   # prioridad del usuario que la potencia
    boolean: bool = False


def _f(v: float) -> str:
    return f"{v:g}".replace(".", ",")


GROUPS = {"tecnologia": "Tecnología", "hogar": "Hogar", "moda": "Moda"}

S = SpecMeta
CATEGORIES: dict[str, dict] = {
    # ---------------- Tecnología ----------------
    "auriculares": {
        "label": "Auriculares", "group": "tecnologia", "budget": 200, "presets": [50, 100, 200, 400],
        "keywords": ["auricular", "cascos", "headphone", "earbuds", "anc"],
        "priorities": ["Calidad/precio", "Batería", "Ligero", "Sonido", "Marca conocida"],
        "specs": [S("battery_h", True, "Batería de {v} h", "Batería justa: {v} h", "Batería"),
                  S("weight_g", False, "Muy ligeros: {v} g", "Algo pesados: {v} g", "Ligero"),
                  S("sound", True, "Sonido sobresaliente", "Sonido mejorable", "Sonido"),
                  S("anc", True, "Cancelación de ruido", "Sin cancelación de ruido", None, True)],
    },
    "moviles": {
        "label": "Móviles", "group": "tecnologia", "budget": 500, "presets": [200, 400, 700, 1000],
        "keywords": ["movil", "smartphone", "telefono", "iphone", "android"],
        "priorities": ["Calidad/precio", "Batería", "Cámara", "Ligero", "Marca conocida"],
        "specs": [S("battery_mah", True, "Batería de {v} mAh", "Batería pequeña: {v} mAh", "Batería"),
                  S("camera_score", True, "Cámara de las mejores", "Cámara del montón", "Cámara"),
                  S("storage_gb", True, "{v} GB de almacenamiento", "Solo {v} GB de almacenamiento"),
                  S("weight_g", False, "Ligero: {v} g", "Pesado: {v} g", "Ligero")],
    },
    "portatiles": {
        "label": "Portátiles", "group": "tecnologia", "budget": 900, "presets": [500, 800, 1200, 1600],
        "keywords": ["portatil", "laptop", "ordenador", "notebook", "macbook"],
        "priorities": ["Calidad/precio", "Batería", "Potencia", "Ligero", "Marca conocida"],
        "specs": [S("battery_h", True, "Autonomía de {v} h", "Autonomía corta: {v} h", "Batería"),
                  S("ram_gb", True, "{v} GB de RAM", "Solo {v} GB de RAM", "Potencia"),
                  S("cpu_score", True, "Procesador muy rápido", "Procesador modesto", "Potencia"),
                  S("weight_kg", False, "Ligero: {v} kg", "Pesado: {v} kg", "Ligero")],
    },
    "televisores": {
        "label": "Televisores", "group": "tecnologia", "budget": 800, "presets": [400, 700, 1000, 1500],
        "keywords": ["tele", "television", "televisor", "tv", "oled", "smart tv"],
        "priorities": ["Calidad/precio", "Imagen", "Tamaño", "Consumo", "Marca conocida"],
        "specs": [S("panel_score", True, "Imagen espectacular", "Imagen correcta, sin más", "Imagen"),
                  S("screen_in", True, "Pantalla de {v}\"", "Pantalla pequeña: {v}\"", "Tamaño"),
                  S("energy_kwh", False, "Consume poco: {v} kWh/1000 h", "Consumo alto: {v} kWh/1000 h", "Consumo"),
                  S("hdmi21", True, "HDMI 2.1 para consolas", "Sin HDMI 2.1", None, True)],
    },
    "relojes": {
        "label": "Relojes", "group": "tecnologia", "budget": 250, "presets": [50, 150, 300, 500],
        "keywords": ["reloj", "smartwatch", "pulsera", "watch"],
        "priorities": ["Calidad/precio", "Batería", "Deporte", "Ligero", "Marca conocida"],
        "specs": [S("battery_days", True, "Batería de {v} días", "Batería de solo {v} días", "Batería"),
                  S("sport_score", True, "Muy completo para deporte", "Pocas funciones deportivas", "Deporte"),
                  S("gps", True, "GPS integrado", "Sin GPS propio", "Deporte", True),
                  S("weight_g", False, "Ligero: {v} g", "Pesado: {v} g", "Ligero")],
    },
    "tablets": {
        "label": "Tablets", "group": "tecnologia", "budget": 400, "presets": [150, 300, 500, 800],
        "keywords": ["tablet", "tableta", "ipad"],
        "priorities": ["Calidad/precio", "Pantalla", "Batería", "Ligero", "Marca conocida"],
        "specs": [S("screen_in", True, "Pantalla de {v}\"", "Pantalla pequeña: {v}\"", "Pantalla"),
                  S("battery_h", True, "Autonomía de {v} h", "Autonomía corta: {v} h", "Batería"),
                  S("storage_gb", True, "{v} GB de almacenamiento", "Solo {v} GB de almacenamiento"),
                  S("weight_g", False, "Ligera: {v} g", "Pesada: {v} g", "Ligero")],
    },
    "camaras": {
        "label": "Cámaras", "group": "tecnologia", "budget": 600, "presets": [300, 600, 1000, 1500],
        "keywords": ["camara", "fotografia", "reflex", "mirrorless", "gopro"],
        "priorities": ["Calidad/precio", "Imagen", "Vídeo", "Ligero", "Marca conocida"],
        "specs": [S("image_score", True, "Calidad de imagen top", "Imagen correcta, sin más", "Imagen"),
                  S("video_4k", True, "Graba en 4K", "No graba en 4K", "Vídeo", True),
                  S("megapixels", True, "{v} megapíxeles", "Solo {v} megapíxeles", "Imagen"),
                  S("weight_g", False, "Compacta: {v} g", "Voluminosa: {v} g", "Ligero")],
    },
    # ---------------- Hogar ----------------
    "aspiradores": {
        "label": "Aspiradores", "group": "hogar", "budget": 350, "presets": [150, 300, 500, 800],
        "keywords": ["aspirador", "aspiradora", "robot aspirador", "roomba", "escoba"],
        "priorities": ["Calidad/precio", "Potencia", "Batería", "Silencioso", "Marca conocida"],
        "specs": [S("suction_pa", True, "Succión potente: {v} Pa", "Succión floja: {v} Pa", "Potencia"),
                  S("battery_min", True, "Autonomía de {v} min", "Autonomía corta: {v} min", "Batería"),
                  S("noise_db", False, "Silencioso: {v} dB", "Ruidoso: {v} dB", "Silencioso"),
                  S("mop", True, "También friega", "No friega", None, True)],
    },
    "cafeteras": {
        "label": "Cafeteras", "group": "hogar", "budget": 250, "presets": [80, 150, 300, 600],
        "keywords": ["cafetera", "cafe", "espresso", "capsulas", "superautomatica"],
        "priorities": ["Calidad/precio", "Sabor", "Rapidez", "Ahorro por taza", "Marca conocida"],
        "specs": [S("coffee_score", True, "Café de cafetería", "Café correcto, sin más", "Sabor"),
                  S("cost_cup", False, "Muy barata por taza: {v} €", "Cara por taza: {v} €", "Ahorro por taza"),
                  S("heat_s", False, "Lista en {v} s", "Tarda en calentar: {v} s", "Rapidez"),
                  S("milk", True, "Espumador de leche", "Sin espumador de leche", None, True)],
    },
    "freidoras": {
        "label": "Freidoras de aire", "group": "hogar", "budget": 120, "presets": [50, 100, 150, 250],
        "keywords": ["freidora", "air fryer", "freidora de aire", "sin aceite"],
        "priorities": ["Calidad/precio", "Capacidad", "Rapidez", "Silencioso", "Marca conocida"],
        "specs": [S("capacity_l", True, "Gran capacidad: {v} L", "Capacidad justa: {v} L", "Capacidad"),
                  S("cook_score", True, "Cocina muy rápido y uniforme", "Cocinado algo irregular", "Rapidez"),
                  S("noise_db", False, "Silenciosa: {v} dB", "Ruidosa: {v} dB", "Silencioso"),
                  S("two_zones", True, "Dos cestas independientes", "Una sola cesta", None, True)],
    },
    "lavadoras": {
        "label": "Lavadoras", "group": "hogar", "budget": 500, "presets": [300, 450, 600, 900],
        "keywords": ["lavadora", "lavado", "secadora", "lava"],
        "priorities": ["Calidad/precio", "Capacidad", "Consumo", "Silencioso", "Marca conocida"],
        "specs": [S("capacity_kg", True, "Capacidad de {v} kg", "Capacidad justa: {v} kg", "Capacidad"),
                  S("energy_kwh", False, "Consume poco: {v} kWh/100 ciclos", "Consumo alto: {v} kWh/100 ciclos", "Consumo"),
                  S("noise_db", False, "Silenciosa: {v} dB", "Ruidosa: {v} dB", "Silencioso"),
                  S("rpm", True, "Centrifugado de {v} rpm", "Centrifugado flojo: {v} rpm")],
    },
    # ---------------- Moda ----------------
    "zapatillas": {
        "label": "Zapatillas", "group": "moda", "budget": 120, "presets": [50, 90, 130, 200],
        "keywords": ["zapatilla", "deportiva", "sneaker", "running", "calzado", "zapato"],
        "priorities": ["Calidad/precio", "Comodidad", "Ligero", "Impermeable", "Devolución fácil"],
        "sizes": ["38", "39", "40", "41", "42", "43", "44", "45"],
        "specs": [S("comfort", True, "Muy cómodas", "Comodidad mejorable", "Comodidad"),
                  S("weight_g", False, "Ligeras: {v} g", "Pesadas: {v} g", "Ligero"),
                  S("durability", True, "Muy duraderas", "Se desgastan pronto", None),
                  S("waterproof", True, "Impermeables", "No son impermeables", "Impermeable", True)],
    },
    "chaquetas": {
        "label": "Chaquetas", "group": "moda", "budget": 150, "presets": [60, 120, 200, 300],
        "keywords": ["chaqueta", "abrigo", "plumifero", "cazadora", "parka", "chubasquero"],
        "priorities": ["Calidad/precio", "Abrigo", "Ligero", "Impermeable", "Devolución fácil"],
        "sizes": ["XS", "S", "M", "L", "XL", "XXL"],
        "specs": [S("warmth", True, "Abriga muchísimo", "Abriga poco", "Abrigo"),
                  S("weight_g", False, "Ligera: {v} g", "Pesada: {v} g", "Ligero"),
                  S("waterproof", True, "Impermeable", "No es impermeable", "Impermeable", True),
                  S("packable", True, "Se guarda en su bolsillo", "No es plegable", None, True)],
    },
}


def render(template: str, value) -> str:
    return template.format(v=_f(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value)


def _plain(text: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def detect_category(text: str) -> str | None:
    """Adivina la categoría a partir de lo que escribe el usuario."""
    t = _plain(text)
    best, best_len = None, 0
    for cid, c in CATEGORIES.items():
        for kw in c["keywords"] + [_plain(c["label"])]:
            k = _plain(kw)
            if k and k in t and len(k) > best_len:
                best, best_len = cid, len(k)
    return best
