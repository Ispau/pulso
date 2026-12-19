"""Ilustraciones SVG de producto para cuando el feed no trae foto (y para la demo)."""
from __future__ import annotations

import hashlib

TINTS = ["#C6F432", "#9FE3C1", "#C7BEFF", "#FFD3A8", "#A8D8FF", "#F5B8D0", "#E2DED3"]
INK = "#0E0F13"

SHAPES = {
    "auriculares": f'<path d="M30 70V56a34 34 0 0 1 68 0v14" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
                   f'<rect x="20" y="62" width="26" height="40" rx="13" fill="{INK}"/><rect x="82" y="62" width="26" height="40" rx="13" fill="{INK}"/>'
                   '<rect x="28" y="72" width="10" height="20" rx="5" fill="TINT"/><rect x="90" y="72" width="10" height="20" rx="5" fill="TINT"/>',
    "moviles": f'<rect x="40" y="16" width="48" height="96" rx="12" fill="{INK}"/><rect x="45" y="24" width="38" height="76" rx="6" fill="TINT" opacity=".55"/>'
               f'<circle cx="64" cy="106" r="2.5" fill="TINT"/><circle cx="74" cy="31" r="4" fill="{INK}"/>',
    "portatiles": f'<rect x="24" y="30" width="80" height="54" rx="6" fill="{INK}"/><rect x="30" y="36" width="68" height="42" rx="3" fill="TINT" opacity=".55"/>'
                  f'<path d="M14 90h100l-6 10H20z" fill="{INK}"/>',
    "relojes": f'<rect x="50" y="10" width="28" height="22" rx="5" fill="{INK}"/><rect x="50" y="96" width="28" height="22" rx="5" fill="{INK}"/>'
               f'<rect x="38" y="30" width="52" height="68" rx="16" fill="{INK}"/><rect x="45" y="37" width="38" height="54" rx="11" fill="TINT" opacity=".6"/>'
               f'<path d="M64 52v13l8 6" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>',
    "tablets": f'<rect x="26" y="20" width="76" height="90" rx="10" fill="{INK}"/><rect x="32" y="27" width="64" height="76" rx="5" fill="TINT" opacity=".55"/>',
    "camaras": f'<path d="M22 44h20l8-12h28l8 12h20a6 6 0 0 1 6 6v44a6 6 0 0 1-6 6H22a6 6 0 0 1-6-6V50a6 6 0 0 1 6-6z" fill="{INK}"/>'
               f'<circle cx="64" cy="71" r="20" fill="TINT"/><circle cx="64" cy="71" r="11" fill="{INK}"/>',
}


def product_svg(product_id: str, category: str) -> str:
    tint = TINTS[int(hashlib.md5(product_id.encode()).hexdigest(), 16) % len(TINTS)]
    shape = SHAPES.get(category, SHAPES["tablets"]).replace("TINT", tint)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="256" height="256">'
            f'<rect width="128" height="128" rx="28" fill="{tint}"/>{shape}</svg>')
