"""Procesado de texto en español para el buscador: normalización, raíces, sinónimos y erratas."""
from __future__ import annotations

import re
import unicodedata

STOPWORDS = {
    "a", "al", "algo", "con", "de", "del", "el", "en", "es", "la", "las", "lo", "los", "mas", "me",
    "mi", "muy", "o", "para", "pero", "por", "que", "se", "sin", "su", "un", "una", "uno", "unos", "unas",
    "y", "quiero", "busco", "necesito", "comprar", "mejor", "mejores", "buen", "buena", "bueno", "barato",
    "barata", "baratos", "baratas", "precio", "oferta", "ofertas", "chollo", "regalo", "algun", "alguna",
}

# Sinónimos y formas coloquiales → término canónico del catálogo.
SYNONYMS = {
    "tele": "televisor", "tv": "televisor", "television": "televisor", "smarttv": "televisor",
    "cascos": "auricular", "headphones": "auricular", "earbuds": "auricular", "inalambricos": "inalambrico",
    "celular": "movil", "smartphone": "movil", "telefono": "movil", "mobil": "movil",
    "laptop": "portatil", "notebook": "portatil", "ordenador": "portatil", "pc": "portatil",
    "smartwatch": "reloj", "pulsera": "reloj", "tableta": "tablet", "aspiradora": "aspirador",
    "roomba": "robot", "freidora": "freidora", "airfryer": "freidora", "sneakers": "zapatilla",
    "deportivas": "zapatilla", "tenis": "zapatilla", "abrigo": "chaqueta", "plumas": "plumifero",
    "anorak": "chaqueta", "cazadora": "chaqueta", "parca": "parka", "camara": "camara",
    "cancelacion": "anc", "noise": "anc", "ruido": "anc", "reacondicionado": "reacondicionado",
    "refurbished": "reacondicionado",
    "reacondicionada": "reacondicionado", "reacondicionados": "reacondicionado", "reacondicionadas": "reacondicionado",
    "renovada": "reacondicionado", "renovado": "reacondicionado", "segunda": "reacondicionado",
    "impermeable": "impermeable", "waterproof": "impermeable", "gore": "impermeable", "gtx": "impermeable",
}

VOWELS = set("aeiou")


def plain(text: str) -> str:
    """Minúsculas y sin tildes."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def stem(word: str) -> str:
    """Raíz ligera para plurales: auriculares → auricular, relojes → reloj, cables → cable."""
    if len(word) <= 3 or word.isdigit() or not word.isalpha():
        return word
    if word.endswith("ces") and len(word) > 5:           # luces → luz
        return word[:-3] + "z"
    if word.endswith("es") and len(word) > 5 and word[-3] not in VOWELS and word[-4] in VOWELS:
        return word[:-2]                                  # auriculares, relojes, moviles
    if word.endswith("s") and len(word) > 4 and word[-2] in VOWELS:
        return word[:-1]                                  # zapatillas, cables
    return word


def tokens(text: str, drop_stopwords: bool = True) -> list[str]:
    """Texto → lista de términos normalizados (con sinónimos y raíz)."""
    raw = re.findall(r"[a-z0-9]+", plain(text).replace('"', " pulgadas "))
    out = []
    for w in raw:
        if drop_stopwords and w in STOPWORDS:
            continue
        w = SYNONYMS.get(w, w)
        w = stem(w)
        out.append(SYNONYMS.get(w, w))
    return out


def trigrams(word: str) -> set[str]:
    w = f"  {word} "
    return {w[i:i + 3] for i in range(len(w) - 2)}


def levenshtein(a: str, b: str, limit: int = 3) -> int:
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]
