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
    "televisores": f'<rect x="12" y="24" width="104" height="66" rx="7" fill="{INK}"/><rect x="18" y="30" width="92" height="54" rx="3" fill="TINT" opacity=".5"/>'
                   f'<path d="M52 100h24l-3-10H55z" fill="{INK}"/><rect x="40" y="100" width="48" height="6" rx="3" fill="{INK}"/>',
    "aspiradores": f'<circle cx="64" cy="70" r="42" fill="{INK}"/><circle cx="64" cy="70" r="30" fill="TINT" opacity=".45"/>'
                   f'<circle cx="64" cy="48" r="9" fill="{INK}"/><path d="M30 92a42 42 0 0 0 68 0" stroke="TINT" stroke-width="4" fill="none" stroke-linecap="round"/>',
    "cafeteras": f'<rect x="32" y="14" width="64" height="82" rx="12" fill="{INK}"/><rect x="42" y="24" width="44" height="14" rx="4" fill="TINT" opacity=".55"/>'
                 f'<rect x="54" y="48" width="20" height="10" rx="3" fill="TINT"/><path d="M50 72h28v14a8 8 0 0 1-8 8H58a8 8 0 0 1-8-8z" fill="TINT"/>'
                 f'<rect x="26" y="100" width="76" height="10" rx="5" fill="{INK}"/>',
    "freidoras": f'<rect x="28" y="18" width="72" height="92" rx="24" fill="{INK}"/><rect x="40" y="60" width="48" height="32" rx="9" fill="TINT" opacity=".55"/>'
                 f'<circle cx="64" cy="38" r="9" fill="TINT"/><rect x="56" y="96" width="16" height="5" rx="2.5" fill="TINT"/>',
    "lavadoras": f'<rect x="24" y="12" width="80" height="104" rx="12" fill="{INK}"/><rect x="24" y="12" width="80" height="20" rx="10" fill="{INK}"/>'
                 f'<circle cx="40" cy="22" r="4" fill="TINT"/><rect x="72" y="19" width="22" height="6" rx="3" fill="TINT" opacity=".6"/>'
                 f'<circle cx="64" cy="72" r="30" fill="TINT" opacity=".55"/><circle cx="64" cy="72" r="20" fill="{INK}" opacity=".55"/>',
    "zapatillas": f'<path d="M8 90c0-11 8-15 18-17l24-7 12-20c3-6 10-8 16-6l18 5c6 2 9 7 10 13l3 12c7 2 11 8 11 14v6H8z" fill="{INK}"/>'
                  f'<rect x="6" y="90" width="116" height="12" rx="6" fill="{INK}"/><rect x="10" y="93" width="108" height="5" rx="2.5" fill="TINT" opacity=".85"/>'
                  f'<path d="M54 64l10 6M60 56l10 6M66 49l10 6" stroke="TINT" stroke-width="4" stroke-linecap="round"/>'
                  f'<path d="M84 44c6 2 9 8 9 14" stroke="TINT" stroke-width="3" fill="none" stroke-linecap="round"/>',
    "chaquetas": f'<path d="M44 16l20 11 20-11 24 15 10 42-18 7-5-24v60H33V56l-5 24-18-7 10-42z" fill="{INK}"/>'
                 f'<path d="M64 28v84" stroke="TINT" stroke-width="3"/><rect x="40" y="76" width="14" height="4" rx="2" fill="TINT"/>'
                 f'<rect x="74" y="76" width="14" height="4" rx="2" fill="TINT"/><path d="M50 22l14 10 14-10" stroke="TINT" stroke-width="3" fill="none"/>',
}


def product_svg(product_id: str, category: str) -> str:
    tint = TINTS[int(hashlib.md5(product_id.encode()).hexdigest(), 16) % len(TINTS)]
    shape = SHAPES.get(category, SHAPES["tablets"]).replace("TINT", tint)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="256" height="256">'
            f'<defs><radialGradient id="g" cx="30%" cy="20%" r="90%"><stop offset="0" stop-color="#fff" stop-opacity=".45"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="128" height="128" rx="28" fill="{tint}"/><rect width="128" height="128" rx="28" fill="url(#g)"/>'
            f'<g transform="translate(64 66) scale(.86) translate(-64 -64)">{shape}</g></svg>')
