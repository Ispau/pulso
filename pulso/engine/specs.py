"""Qué significa cada especificación, por categoría, y cómo contarla en las ventajas."""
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


CATEGORIES: dict[str, dict] = {
    "auriculares": {
        "label": "Auriculares",
        "priorities": ["Calidad/precio", "Batería", "Ligero", "Sonido", "Marca conocida"],
        "specs": [
            SpecMeta("battery_h", True, "Batería de {v} h", "Batería justa: {v} h", "Batería"),
            SpecMeta("weight_g", False, "Muy ligeros: {v} g", "Algo pesados: {v} g", "Ligero"),
            SpecMeta("sound", True, "Sonido sobresaliente", "Sonido mejorable", "Sonido"),
            SpecMeta("anc", True, "Cancelación de ruido", "Sin cancelación de ruido", None, True),
        ],
    },
    "moviles": {
        "label": "Móviles",
        "priorities": ["Calidad/precio", "Batería", "Cámara", "Ligero", "Marca conocida"],
        "specs": [
            SpecMeta("battery_mah", True, "Batería de {v} mAh", "Batería pequeña: {v} mAh", "Batería"),
            SpecMeta("camera_score", True, "Cámara de las mejores", "Cámara del montón", "Cámara"),
            SpecMeta("storage_gb", True, "{v} GB de almacenamiento", "Solo {v} GB de almacenamiento"),
            SpecMeta("weight_g", False, "Ligero: {v} g", "Pesado: {v} g", "Ligero"),
        ],
    },
    "portatiles": {
        "label": "Portátiles",
        "priorities": ["Calidad/precio", "Batería", "Potencia", "Ligero", "Marca conocida"],
        "specs": [
            SpecMeta("battery_h", True, "Autonomía de {v} h", "Autonomía corta: {v} h", "Batería"),
            SpecMeta("ram_gb", True, "{v} GB de RAM", "Solo {v} GB de RAM", "Potencia"),
            SpecMeta("cpu_score", True, "Procesador muy rápido", "Procesador modesto", "Potencia"),
            SpecMeta("weight_kg", False, "Ligero: {v} kg", "Pesado: {v} kg", "Ligero"),
        ],
    },
    "relojes": {
        "label": "Relojes",
        "priorities": ["Calidad/precio", "Batería", "Deporte", "Ligero", "Marca conocida"],
        "specs": [
            SpecMeta("battery_days", True, "Batería de {v} días", "Batería de solo {v} días", "Batería"),
            SpecMeta("sport_score", True, "Muy completo para deporte", "Pocas funciones deportivas", "Deporte"),
            SpecMeta("gps", True, "GPS integrado", "Sin GPS propio", "Deporte", True),
            SpecMeta("weight_g", False, "Ligero: {v} g", "Pesado: {v} g", "Ligero"),
        ],
    },
    "tablets": {
        "label": "Tablets",
        "priorities": ["Calidad/precio", "Pantalla", "Batería", "Ligero", "Marca conocida"],
        "specs": [
            SpecMeta("screen_in", True, "Pantalla de {v}\"", "Pantalla pequeña: {v}\"", "Pantalla"),
            SpecMeta("battery_h", True, "Autonomía de {v} h", "Autonomía corta: {v} h", "Batería"),
            SpecMeta("storage_gb", True, "{v} GB de almacenamiento", "Solo {v} GB de almacenamiento"),
            SpecMeta("weight_g", False, "Ligera: {v} g", "Pesada: {v} g", "Ligero"),
        ],
    },
    "camaras": {
        "label": "Cámaras",
        "priorities": ["Calidad/precio", "Imagen", "Vídeo", "Ligero", "Marca conocida"],
        "specs": [
            SpecMeta("image_score", True, "Calidad de imagen top", "Imagen correcta, sin más", "Imagen"),
            SpecMeta("video_4k", True, "Graba en 4K", "No graba en 4K", "Vídeo", True),
            SpecMeta("megapixels", True, "{v} megapíxeles", "Solo {v} megapíxeles", "Imagen"),
            SpecMeta("weight_g", False, "Compacta: {v} g", "Voluminosa: {v} g", "Ligero"),
        ],
    },
}


def render(template: str, value) -> str:
    return template.format(v=_f(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value)
