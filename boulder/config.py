"""Vault discovery, config load/save, industry packs."""
import copy
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKS_DIR = REPO_ROOT / "packs"
TEMPLATE_DIR = REPO_ROOT / "vault-template"
CONFIG_NAME = "boulder.json"

DEFAULTS = {
    "version": 1,
    "name": "",
    "pack": "general",
    "headline": "",
    "contact": {"email": "", "phone": "", "location": "", "links": []},
    "search": {
        "domains_core": [], "domains_adjacent": [], "title_veto": [],
        "seniority_min": "mid", "remote": "any", "locations_ok": [],
        "countries_ok": ["US"], "comp_floor_base": 0, "comp_currency": "USD",
        "exclude_companies": [], "tier_a_companies": [], "threshold": 55,
        "max_results": 25,
    },
    "weights": {"skill": 30, "comp": 25, "mode": 20, "scope": 15, "tier": 10},
    "resume": {"pages": 2, "accent": "#1f4e79"},
    "tracker": {"nudge_days": [7, 14], "ghost_days": 30},
    "honesty": {"exempt_small_ints": 0},
    "tool": "",
}

# search keys that fall back to the pack when the user left them empty
PACK_FALLBACK = ["domains_core", "domains_adjacent", "title_veto"]


class VaultNotFound(SystemExit):
    pass


def find_vault(start=None):
    """--vault arg > $BOULDER_VAULT > walk up from cwd looking for boulder.json."""
    if start:
        p = Path(start).expanduser().resolve()
        if (p / CONFIG_NAME).is_file():
            return p
        raise VaultNotFound("no %s in %s (run: boulder init %s)" % (CONFIG_NAME, p, start))
    env = os.environ.get("BOULDER_VAULT")
    if env:
        return find_vault(env)
    here = Path.cwd().resolve()
    for d in [here] + list(here.parents):
        if (d / CONFIG_NAME).is_file():
            return d
    raise VaultNotFound("no vault found. Run `boulder init <folder>` or pass --vault / set BOULDER_VAULT.")


def vault_from_args(args):
    return find_vault(getattr(args, "vault", None))


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def list_packs():
    return sorted(p.stem for p in PACKS_DIR.glob("*.json"))


def load_pack(name):
    path = PACKS_DIR / (name + ".json")
    if not path.is_file():
        sys.exit("unknown pack %r. Available: %s" % (name, ", ".join(list_packs())))
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _vault_pack(vault, name):
    """<vault>/pack.json as a dict if it exists, parses, and is the named pack; else None."""
    path = Path(vault) / "pack.json"
    try:
        pack = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return pack if isinstance(pack, dict) and pack.get("name") == name else None


def pack_source(vault, name):
    """The pack file load() will use: <vault>/pack.json or the repo's packs/<name>.json."""
    if _vault_pack(vault, name) is not None:
        return Path(vault) / "pack.json"
    return PACKS_DIR / (name + ".json")


def install_pack(vault, name):
    """Copy packs/<name>.json to <vault>/pack.json. An edited old copy (one that differs
    from its repo original) is kept as pack.json.bak. Returns the backup path or None."""
    dest = Path(vault) / "pack.json"
    src = PACKS_DIR / (name + ".json")
    if not src.is_file():
        sys.exit("unknown pack %r. Available: %s" % (name, ", ".join(list_packs())))
    backup = None
    if dest.is_file():
        old = dest.read_text(encoding="utf-8-sig")
        try:
            old_name = json.loads(old).get("name")
        except (ValueError, AttributeError):
            old_name = None
        orig = PACKS_DIR / ("%s.json" % old_name) if isinstance(old_name, str) else None
        if not (orig and orig.is_file() and orig.read_text(encoding="utf-8-sig") == old):
            backup = dest.with_name("pack.json.bak")
            backup.write_text(old, encoding="utf-8")
    dest.write_text(src.read_text(encoding="utf-8-sig"), encoding="utf-8")
    return backup


def raw(vault):
    """The config exactly as stored, merged over DEFAULTS. Use this when saving."""
    path = Path(vault) / CONFIG_NAME
    return _merge(DEFAULTS, json.loads(path.read_text(encoding="utf-8-sig")))


def load(vault):
    """Effective config: stored values, pack fallbacks applied, pack attached as cfg['_pack']."""
    cfg = raw(vault)
    name = cfg.get("pack") or "general"
    pack = _vault_pack(vault, name) or load_pack(name)
    for key in PACK_FALLBACK:
        if not cfg["search"].get(key):
            cfg["search"][key] = list(pack.get(key, []))
    cfg["_pack"] = pack
    cfg["_vault"] = str(Path(vault).resolve())
    return cfg


def save(vault, cfg):
    clean = {k: v for k, v in cfg.items() if not k.startswith("_")}
    path = Path(vault) / CONFIG_NAME
    path.write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8")
    return path
