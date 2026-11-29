"""Versioned research configuration and the frozen Yoga classification.

A configuration is identified by its `config_version` and by the SHA-256 of its canonical JSON form. The database keeps
the hash recorded for each version; loading a version whose content no longer matches its recorded hash is refused, so
an edited configuration cannot silently change what a version means (create a new file and version instead).
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import pathlib

import yaml

PKG = pathlib.Path(__file__).resolve().parent
ROOT = PKG.parent
CONFIG_DIR = PKG / "configs"
CLASSES = ("BULLISH", "BEARISH", "NEUTRAL")
DIRECTION = {"BULLISH": 1, "BEARISH": -1, "NEUTRAL": 0}
#: The traditional sequence (the specification's spelling). The engine checks every classification file against it.
YOGA_SEQUENCE = ("Vishkumbha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti", "Shoola", "Ganda",
                 "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha", "Shiva",
                 "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti")


class ConfigError(ValueError):
    pass


def canonical_hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


def _date(s, field):
    try:
        return dt.date.fromisoformat(str(s))
    except ValueError as ex:
        raise ConfigError(f"{field}: not an ISO date: {s!r}") from ex


def load_classification(name: str) -> dict:
    path = (CONFIG_DIR / name).resolve()
    if path.parent != CONFIG_DIR.resolve() or not path.is_file():
        raise ConfigError(f"classification file not found in {CONFIG_DIR}: {name}")
    raw = yaml.safe_load(path.read_text())
    if not raw.get("frozen"):
        raise ConfigError(f"{name}: classification must be frozen")
    ys = raw.get("yogas") or {}
    if sorted(int(k) for k in ys) != list(range(1, 28)):
        raise ConfigError(f"{name}: needs exactly yogas 1..27")
    table = {}
    for n in range(1, 28):
        name_, cls = ys[n] if n in ys else ys[str(n)]
        if name_ != YOGA_SEQUENCE[n - 1]:
            raise ConfigError(f"{name}: yoga {n} is {name_!r}, the sequence has {YOGA_SEQUENCE[n - 1]!r}")
        if cls not in CLASSES:
            raise ConfigError(f"{name}: yoga {n} class {cls!r} not in {CLASSES}")
        table[n] = dict(number=n, name=name_, classification=cls, direction=DIRECTION[cls])
    out = dict(version=raw["classification_version"], source=raw.get("source", ""), yogas=table)
    out["hash"] = canonical_hash({k: v for k, v in out.items()})
    return out


REQUIRED = ("config_version", "classification", "instrument", "period", "astrology", "time", "data", "sessions", "horizons",
            "entry", "threshold_pct", "splits", "costs", "statistics", "regimes", "risk_free_rate_annual")


def validate(cfg: dict) -> dict:
    """Check a raw configuration and return it with parsed dates; raises ConfigError on any problem."""
    miss = [k for k in REQUIRED if k not in cfg]
    if miss:
        raise ConfigError(f"missing keys: {miss}")
    a = cfg["astrology"]
    if (a.get("zodiac"), a.get("ayanamsa"), a.get("reference")) != ("sidereal", "LAHIRI", "geocentric"):
        raise ConfigError("this engine computes sidereal Lahiri geocentric positions only")
    if cfg["time"].get("internal") != "UTC" or cfg["time"].get("display") != "America/New_York":
        raise ConfigError("internal time must be UTC and display America/New_York")
    s, e = _date(cfg["period"]["start"], "period.start"), _date(cfg["period"]["end"], "period.end")
    if e <= s:
        raise ConfigError("period.end must be after period.start")
    sp = {k: tuple(_date(x, f"splits.{k}") for x in v) for k, v in cfg["splits"].items()}
    if set(sp) != {"train", "validation", "test"}:
        raise ConfigError("splits must be train, validation and test")
    if not (sp["train"][1] < sp["validation"][0] <= sp["validation"][1] < sp["test"][0]):
        raise ConfigError("splits must be chronological and non-overlapping")
    t = cfg["threshold_pct"]
    if not isinstance(t, (int, float)) or t < 0:
        raise ConfigError("threshold_pct must be a number >= 0")
    h = cfg["horizons"]
    for k in ("elapsed_hours", "trading_hours"):
        if not all(isinstance(x, (int, float)) and 0 < x <= 24 * 30 for x in h.get(k, [])):
            raise ConfigError(f"horizons.{k}: hours must be positive")
    st = cfg["statistics"]
    if int(st.get("bootstrap_reps", 0)) < 100 or int(st.get("permutations", 0)) < 100:
        raise ConfigError("statistics: at least 100 bootstrap replications and permutations")
    for c in cfg["costs"]["scenarios"]:
        if any(float(c.get(k, 0)) < 0 for k in ("spread", "slippage", "commission")):
            raise ConfigError("costs must be >= 0")
    out = copy.deepcopy(cfg)
    out["_period"], out["_splits"] = (s, e), sp
    return out


def load(name_or_path: str) -> dict:
    """Load a research configuration with its classification; adds `hash` (configuration + classification content)."""
    p = pathlib.Path(name_or_path)
    if not p.suffix:
        p = CONFIG_DIR / f"{name_or_path}.yaml"
    if not p.is_absolute() and not p.exists():
        p = CONFIG_DIR / p
    if not p.is_file():
        raise ConfigError(f"configuration not found: {name_or_path}")
    raw = yaml.safe_load(p.read_text())
    cfg = validate(raw)
    cfg["_classification"] = load_classification(raw["classification"])
    cfg["hash"] = canonical_hash({"config": raw, "classification": cfg["_classification"]})
    cfg["_path"] = str(p)
    return cfg


def public(cfg: dict) -> dict:
    """The configuration as stored with a run (no private parsed fields)."""
    return {k: v for k, v in cfg.items() if not k.startswith("_")} | {"classification_detail": cfg["_classification"]}
