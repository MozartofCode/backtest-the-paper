"""Load, validate and lock a strategy.json file."""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .jsonschema_lite import validate as schema_validate

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "schema", "strategy.json")

SUPPORTED_TYPES = ("ma_crossover", "momentum")
PARAMS_BY_TYPE = {
    "ma_crossover": {"fast_window": int, "slow_window": int, "ma_type": str},
    "momentum": {"lookback_days": int, "skip_days": int, "top_n": int, "absolute_filter": bool},
}
UNSPECIFIED = "unspecified"
WINDOW_PARAMS = ("fast_window", "slow_window", "lookback_days", "skip_days")
WINDOW_UNITS = ("trading_days", "weeks", "months")
FROM_FILE = "from_file"


class StrategyError(ValueError):
    pass


def file_sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_schema() -> dict:
    with open(SCHEMA_PATH) as f:
        return json.load(f)


def value(node: Any) -> Any:
    """Return the value of a param object ({"value": ..., "source": ...})."""
    if isinstance(node, dict) and "value" in node:
        return node["value"]
    return node


def find_unspecified(doc: dict) -> List[str]:
    """Paths of every param whose value is 'unspecified'."""
    out: List[str] = []

    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            if "value" in node and "source" in node:
                if node["value"] == UNSPECIFIED:
                    out.append(path)
                return
            for k, v in node.items():
                # requirements describe the paper; they do not block a run
                if k in ("rules", "paper", "confirmation", "requirements"):
                    continue
                walk(v, f"{path}.{k}" if path else k)

    walk(doc, "")
    return out


@dataclass
class Strategy:
    doc: dict
    path: Optional[str]
    sha256: Optional[str]

    @property
    def name(self) -> str:
        return self.doc["name"]

    @property
    def type(self) -> str:
        return value(self.doc["strategy_type"])

    @property
    def universe(self) -> List[str]:
        return list(value(self.doc["universe"]))

    @property
    def benchmark(self) -> str:
        return value(self.doc["benchmark"])

    @property
    def rebalance(self) -> str:
        return value(self.doc["rebalance"])

    def param(self, key: str) -> Any:
        return value(self.doc["parameters"][key])

    def params(self) -> Dict[str, Any]:
        return {k: value(v) for k, v in self.doc["parameters"].items()}

    @property
    def cost_bps(self) -> float:
        c = self.doc["costs"]
        return float(value(c["commission_bps"])) + float(value(c["slippage_bps"]))

    @property
    def cash_rate(self):
        """Annual cash rate as a float, or the string 'from_file'."""
        v = value(self.doc["cash_rate_annual"])
        return v if v == FROM_FILE else float(v)

    @property
    def window_unit(self) -> str:
        return value(self.doc.get("window_unit", {"value": "trading_days"}))

    @property
    def period(self) -> tuple:
        p = self.doc["period"]
        return value(p["start"]), value(p["end"])

    @property
    def confirmed(self) -> bool:
        return bool(self.doc["confirmation"].get("confirmed_by_user"))


def schema_errors(doc: dict) -> List[str]:
    return schema_validate(doc, load_schema())


def runnable_errors(doc: dict) -> List[str]:
    """Reasons the engine cannot run this strategy (empty list = runnable)."""
    errs = schema_errors(doc)
    if errs:
        return errs
    stype = value(doc["strategy_type"])
    if stype not in SUPPORTED_TYPES:
        errs.append(f"strategy_type {stype!r} is not supported (supported: {list(SUPPORTED_TYPES)})")
        return errs
    unspecified = find_unspecified(doc)
    if unspecified:
        errs.append("these values are 'unspecified' and must be filled in (as a recorded "
                    "assumption) before running: " + ", ".join(unspecified))
    params = doc["parameters"]
    for key, typ in PARAMS_BY_TYPE[stype].items():
        if key not in params:
            errs.append(f"parameters.{key} is required for {stype}")
            continue
        v = value(params[key])
        if v == UNSPECIFIED:
            continue
        if typ is int and not (isinstance(v, int) and not isinstance(v, bool)):
            errs.append(f"parameters.{key} must be a whole number, got {v!r}")
        if typ is bool and not isinstance(v, bool):
            errs.append(f"parameters.{key} must be true or false, got {v!r}")
        if typ is str and not isinstance(v, str):
            errs.append(f"parameters.{key} must be text, got {v!r}")
    for key in params:
        if key not in PARAMS_BY_TYPE[stype]:
            errs.append(f"parameters.{key} is not used by {stype}")
    if errs:
        return errs
    p = {k: value(v) for k, v in params.items()}
    if stype == "ma_crossover":
        if p["fast_window"] < 1 or p["slow_window"] < 2:
            errs.append("fast_window must be >= 1 and slow_window >= 2")
        elif p["fast_window"] >= p["slow_window"]:
            errs.append("fast_window must be smaller than slow_window")
        if p["ma_type"] not in ("simple", "exponential"):
            errs.append("ma_type must be 'simple' or 'exponential'")
    else:
        if p["lookback_days"] < 1:
            errs.append("lookback_days must be >= 1")
        if p["skip_days"] < 0:
            errs.append("skip_days must be >= 0")
        n_universe = len(value(doc["universe"]))
        if not 1 <= p["top_n"] <= n_universe:
            errs.append(f"top_n must be between 1 and the universe size ({n_universe})")
    for key in ("commission_bps", "slippage_bps"):
        v = value(doc["costs"][key])
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
            errs.append(f"costs.{key} must be a number >= 0")
    cr = value(doc["cash_rate_annual"])
    if cr != FROM_FILE and (not isinstance(cr, (int, float)) or isinstance(cr, bool)
                            or not -0.05 <= cr <= 0.25):
        errs.append("cash_rate_annual must be a number like 0.02 (= 2% per year) or \"from_file\"")
    req = doc["requirements"]
    if value(req["shorting"]) is True:
        errs.append("the strategy needs shorting; the engine is long-only")
    lev = value(req["leverage"])
    if isinstance(lev, (int, float)) and not isinstance(lev, bool) and lev > 1:
        errs.append("the strategy needs leverage > 1; the engine does not support leverage")
    return errs


def load_strategy(path: str) -> Strategy:
    with open(path) as f:
        try:
            doc = json.load(f)
        except json.JSONDecodeError as e:
            raise StrategyError(f"{path} is not valid JSON: {e}")
    return Strategy(doc=doc, path=path, sha256=file_sha256(path))


def check_runnable(strategy: Strategy, allow_unconfirmed: bool = False) -> None:
    errs = runnable_errors(strategy.doc)
    if not allow_unconfirmed and not strategy.confirmed:
        errs.append("confirmation.confirmed_by_user is false: the user must confirm the "
                    "extracted rules before any backtest")
    if errs:
        raise StrategyError("cannot run strategy:\n  - " + "\n  - ".join(errs))
