"""Gates and the weighted fit score. Everything comes from config + pack; nothing is hardcoded
to one industry.

score(posting, cfg) -> {"total", "parts": {skill, comp, mode, scope, tier}, "gates_failed",
"flags", "level", "reasons"}. A posting with any gate failed shouldn't be shown as a match.
"""
import re
import sys
from functools import lru_cache


@lru_cache(maxsize=None)
def _rx(term):
    """Pack/config term -> compiled regex with word boundaries (works for c++, sr., fp&a)."""
    try:
        return re.compile(r"(?<![a-z0-9])(?:%s)(?![a-z0-9])" % term, re.I)
    except re.error as e:
        raise ValueError("bad search term %r: %s" % (term, e))


def matched(text, terms):
    """Terms (regex fragments) that match text, in the order given."""
    return [t for t in (terms or []) if t and _rx(t).search(text or "")]


def place_match(text, places):
    """Plain place names (locations_ok) found in text, matched as whole words."""
    return [p for p in (places or []) if p and _rx(re.escape(p)).search(text or "")]


def _level(title, ladder):
    """(index, explicit). Highest rung whose terms hit the title. A title with no ladder term
    lands on the second rung: a bare "Accountant" or "Software Engineer" is the working level."""
    best = None
    for i, lv in enumerate(ladder or []):
        if matched(title, lv.get("terms")):
            best = i
    if best is None:
        return min(1, max(len(ladder or []) - 1, 0)), False
    return best, True


def level_of(title, ladder):
    """The ladder entry (dict) a title sits on, or None when the ladder is empty."""
    return ladder[_level(title, ladder)[0]] if ladder else None


def level_index(title, ladder):
    return _level(title, ladder)[0]


_warned = set()


def seniority_index(name, ladder):
    """Ladder index for search.seniority_min. Unknown names fall back to the second rung, with a
    warning (so the config default "mid" still works on a pack whose rungs are named differently)."""
    names = [str(lv.get("level", "")).lower() for lv in ladder or []]
    if not names:
        return 0
    key = str(name or "").lower()
    if key in names:
        return names.index(key)
    fallback = min(1, len(names) - 1)
    if key not in _warned:
        _warned.add(key)
        print("warning: seniority_min %r isn't a rung in this pack (rungs: %s); using %r"
              % (name, ", ".join(names), names[fallback]), file=sys.stderr)
    return fallback


def mode_part(posting, s):
    """(fraction 0..1, gate message or "", flag or "") for remote/location fit."""
    pref = s.get("remote") or "any"
    loc = posting.get("location") or ""
    places = s.get("locations_ok") or []
    # No locations_ok means "anywhere is fine", except under remote-only where it means "nowhere onsite".
    in_ok = bool(place_match(loc, places)) if places else pref != "remote-only"
    remote = posting.get("remote")
    if remote is True:
        return 1.0, "", ""
    if remote is None:
        return (0.6 if in_ok else 0.4), "", "mode unknown"
    if in_ok:
        return (1.0 if pref == "any" else 0.6), "", ""
    if pref == "remote-only":
        return 0.2, "onsite outside locations_ok (remote-only)", ""
    if places and pref != "any":
        # You listed where you can work and didn't say "any": an onsite or hybrid role elsewhere means relocating.
        return 0.2, "onsite/hybrid outside locations_ok (set remote to \"any\" if you'd relocate)", ""
    return 0.2, "", ""


def comp_part(posting, s):
    """(fraction 0..1, reason, flag or "")."""
    floor = float(s.get("comp_floor_base") or 0)
    top = float(posting.get("comp_max") or 0)
    cur, want = posting.get("comp_currency") or "", s.get("comp_currency") or "USD"
    if not top:
        return 0.25, "no comp posted", ""
    if floor and cur and cur != want:
        return 0.25, "comp in %s, floor in %s" % (cur, want), "comp in " + cur
    if not floor:
        return 1.0, "comp posted (no floor set)", ""
    if top >= floor:
        headroom = min((top - floor) / floor, 1.0)
        return min(1.0, 0.6 + 0.4 * headroom), "top of band %d vs floor %d" % (top, floor), ""
    if top >= 0.8 * floor:
        return 0.4, "top of band %d is within 20%% under floor %d" % (top, floor), "near floor"
    return 0.0, "top of band %d is under floor %d" % (top, floor), "below floor"


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def score(posting, cfg):
    s, w = cfg["search"], cfg["weights"]
    ladder = (cfg.get("_pack") or {}).get("seniority_ladder") or []
    title = posting.get("title") or ""
    parts, gates, flags, reasons = {}, [], [], []

    core, adj = matched(title, s.get("domains_core")), matched(title, s.get("domains_adjacent"))
    points = 2 * len(core) + len(adj)
    parts["skill"] = w.get("skill", 0) * min(points / 2.0, 1.0)
    if points:
        reasons.append("skill: core %s, adjacent %s" % (core or "-", adj or "-"))
    else:
        gates.append("no domain match")
        reasons.append("skill: title matches no domain term")
    veto = matched(title, s.get("title_veto"))
    if veto:
        gates.append("title veto: %s" % veto[0])

    frac, why, flag = comp_part(posting, s)
    parts["comp"] = w.get("comp", 0) * frac
    reasons.append("comp: " + why)
    if flag:
        flags.append(flag)

    frac, gate, flag = mode_part(posting, s)
    parts["mode"] = w.get("mode", 0) * frac
    reasons.append("mode: %s, %s" % ({True: "remote", False: "onsite/hybrid", None: "unknown"}[
        posting.get("remote")], posting.get("location") or "no location"))
    if gate:
        gates.append(gate)
    if flag:
        flags.append(flag)

    idx, explicit = _level(title, ladder)
    lv = ladder[idx] if ladder else {}
    parts["scope"] = w.get("scope", 0) * float(lv.get("scope", 0.5))
    reasons.append("scope: %s%s" % (lv.get("level", "no ladder"), "" if explicit else " (no level word in title)"))
    if ladder and idx < seniority_index(s.get("seniority_min"), ladder):
        gates.append("below seniority_min %s" % s.get("seniority_min"))

    tier_a = {_norm(c) for c in s.get("tier_a_companies") or []}
    is_a = _norm(posting.get("company")) in tier_a or str(posting.get("tier", "")).upper() == "A"
    parts["tier"] = w.get("tier", 0) * (1.0 if is_a else 0.6)
    reasons.append("tier: %s" % ("A" if is_a else "other"))

    parts = {k: int(round(v)) for k, v in parts.items()}
    return {"total": sum(parts.values()), "parts": parts, "gates_failed": gates, "flags": flags,
            "level": lv.get("level", ""), "reasons": reasons}


def fit_str(result):
    """72 (Sk26 C15 M20 Sc9 T6), the Fit cell format shared with the pipeline contract."""
    p = result["parts"]
    return "%d (Sk%d C%d M%d Sc%d T%d)" % (result["total"], p["skill"], p["comp"], p["mode"],
                                           p["scope"], p["tier"])
