"""Ciclo de vida de un pulso: campeón contra retadores hasta encontrar al ganador."""
from __future__ import annotations

from dataclasses import asdict

from . import preferences as pref
from .core import Candidate, SearchParams, boosted_features, choose_challenger, choose_champion

MAX_ROUNDS = 5


def _by_id(cands: list[Candidate]) -> dict[str, Candidate]:
    return {c.id: c for c in cands}


def new_state(cands: list[Candidate], params: SearchParams, global_w: dict | None) -> dict:
    from .core import query_tokens
    w0 = pref.initial_weights(global_w, boosted_features(params.category, params.priorities),
                              bool(query_tokens(params.query, params.category)))
    state = {
        "params": asdict(params),
        "initial_weights": w0,
        "weights": dict(w0),
        "rounds": [],              # {champion, challenger, kind, outcome}
        "max_rounds": min(MAX_ROUNDS, max(0, len(cands) - 1)),
        "champion": None,
        "challenger": None,
        "kind": None,
        "done": False,
    }
    if cands:
        state["champion"] = choose_champion(cands, w0, params.seed).id
    _advance(state, cands)
    return state


def _advance(state: dict, cands: list[Candidate]) -> None:
    """Prepara el siguiente retador o cierra el pulso."""
    idx = _by_id(cands)
    played = [r for r in state["rounds"]]
    if not cands or len(played) >= state["max_rounds"]:
        state.update(challenger=None, kind=None, done=True)
        return
    champ = idx[state["champion"]]
    shown = {r["challenger"] for r in played} | {r["champion"] for r in played}
    kinds = {r["kind"] for r in played}
    ch = choose_challenger(cands, champ, state["weights"], shown, kinds)
    if ch is None:
        state.update(challenger=None, kind=None, done=True)
    else:
        state.update(challenger=ch.id, kind=ch.kind, done=False)


def pick(state: dict, cands: list[Candidate], outcome: str) -> tuple[dict, tuple[dict, dict] | None]:
    """outcome: champion | challenger | skip. Devuelve el estado y el par (ganador, perdedor)
    para que la capa de datos actualice también los pesos de la comunidad."""
    if state["done"] or not state["challenger"]:
        return state, None
    idx = _by_id(cands)
    champ, chal = idx[state["champion"]], idx[state["challenger"]]
    state["rounds"].append({"champion": champ.id, "challenger": chal.id, "kind": state["kind"], "outcome": outcome})
    learned = None
    if outcome in ("champion", "challenger"):
        win, lose = (champ, chal) if outcome == "champion" else (chal, champ)
        state["weights"] = pref.update(state["weights"], win.features, lose.features, pref.SESSION_LR)
        learned = (win.features, lose.features)
        if outcome == "challenger":
            state["champion"] = chal.id
    _advance(state, cands)
    return state, learned


def undo(state: dict, cands: list[Candidate]) -> dict:
    """Deshace el último pulso volviendo a reproducir la sesión desde el principio."""
    if not state["rounds"]:
        return state
    rounds = state["rounds"][:-1]
    idx = _by_id(cands)
    state["weights"] = dict(state["initial_weights"])
    state["rounds"] = []
    state["champion"] = choose_champion(cands, state["weights"], state["params"].get("seed")).id
    for r in rounds:
        state["rounds"].append(r)
        if r["outcome"] in ("champion", "challenger"):
            a, b = idx[r["champion"]], idx[r["challenger"]]
            win, lose = (a, b) if r["outcome"] == "champion" else (b, a)
            state["weights"] = pref.update(state["weights"], win.features, lose.features, pref.SESSION_LR)
        state["champion"] = r["challenger"] if r["outcome"] == "challenger" else r["champion"]
    _advance(state, cands)
    return state
