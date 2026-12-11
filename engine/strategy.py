"""Load, validate and lock a strategy.json file.

Strategy families and their parameters are listed in PARAM_SPECS and explained in
STRATEGIES.md.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .jsonschema_lite import validate as schema_validate

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "schema", "strategy.json")

UNSPECIFIED = "unspecified"
FROM_FILE = "from_file"
ALL_IN_DATA = "all_in_data"
EW_UNIVERSE = "equal_weight_universe"
WINDOW_UNITS = ("trading_days", "weeks", "months")
POSITION_MODES = ("long_only", "long_short")

# Window lengths, counted in window_unit and converted to bars of the price data.
WINDOW_PARAMS = ("fast_window", "slow_window", "lookback_days", "skip_days", "window",
                 "hold_period", "vol_window", "vol_com", "holding_period",
                 "formation_period", "trading_period")

INT, NUM, BOOL, SYMBOLS = "int", "number", "bool", "symbols"

# type -> {"required": {name: kind}, "optional": {name: (kind, default)}}
# kind: INT, NUM, BOOL or a tuple of allowed text values.
PARAM_SPECS: Dict[str, dict] = {
    "ma_crossover": {
        "required": {"fast_window": INT, "slow_window": INT, "ma_type": ("simple", "exponential")},
        "optional": {"band": (NUM, 0.0), "hold_period": (INT, None),
                     "position_mode": (POSITION_MODES, "long_only")},
    },
    "breakout": {
        "required": {"window": INT},
        "optional": {"band": (NUM, 0.0), "hold_period": (INT, None),
                     "position_mode": (POSITION_MODES, "long_only")},
    },
    "momentum": {
        "required": {"lookback_days": INT, "skip_days": INT, "top_n": INT, "absolute_filter": BOOL},
        "optional": {},
    },
    "time_series_momentum": {
        "required": {"lookback_days": INT},
        "optional": {"skip_days": (INT, 0), "vol_target_annual": (NUM, None),
                     "vol_com": (INT, None), "position_mode": (POSITION_MODES, "long_short")},
    },
    "volatility_managed": {
        "required": {"vol_window": INT, "vol_target_annual": NUM},
        "optional": {"scaling": (("variance", "volatility"), "variance")},
    },
    "cross_sectional": {
        "required": {"signal": ("past_return", "nearness_to_high", "volatility", "residual_volatility"),
                     "lookback_days": INT, "direction": ("long_high", "long_low"),
                     "select": ("fraction", "count"), "select_value": NUM, "holding_period": INT},
        "optional": {"skip_days": (INT, 0), "position_mode": (POSITION_MODES, "long_short"),
                     "weighting": (("equal", "value"), "equal"), "overlap": (BOOL, False)},
    },
    "portfolio_spread": {
        "required": {"long": SYMBOLS},
        "optional": {"short": (SYMBOLS, None)},
    },
    "pairs": {
        "required": {"formation_period": INT, "trading_period": INT, "n_pairs": INT,
                     "entry_threshold_sd": NUM},
        "optional": {"overlap": (BOOL, False)},
    },
}
SUPPORTED_TYPES = tuple(PARAM_SPECS)
PANEL_TYPES = ("cross_sectional", "pairs")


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


def uses_shorts(stype: str, params: dict) -> bool:
    if stype == "pairs":
        return True
    if stype == "portfolio_spread":
        return bool(params.get("short"))
    if stype in ("ma_crossover", "breakout", "time_series_momentum", "cross_sectional"):
        default = PARAM_SPECS[stype]["optional"]["position_mode"][1]
        return params.get("position_mode", default) == "long_short"
    return False


def may_lever(stype: str, params: dict) -> bool:
    """Can this strategy want more than 100% gross exposure?"""
    if stype in ("volatility_managed", "pairs"):
        return True
    if stype == "time_series_momentum" and params.get("vol_target_annual") is not None:
        return True
    return stype in ("cross_sectional", "portfolio_spread") and uses_shorts(stype, params)


def default_max_gross(stype: str, params: dict) -> float:
    """$1 long + $1 short per $1 of capital for market-neutral long-short books."""
    if stype == "pairs" or (stype in ("cross_sectional", "portfolio_spread") and uses_shorts(stype, params)):
        return 2.0
    return 1.0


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
    def universe(self):
        """List of symbols, or 'all_in_data'."""
        v = value(self.doc["universe"])
        return v if v == ALL_IN_DATA else list(v)

    def universe_symbols(self, data_symbols: List[str]) -> List[str]:
        if self.universe == ALL_IN_DATA:
            return sorted(s for s in data_symbols if s != self.benchmark)
        return list(self.universe)

    @property
    def benchmark(self) -> str:
        return value(self.doc["benchmark"])

    @property
    def rebalance(self) -> str:
        return value(self.doc["rebalance"])

    def param(self, key: str) -> Any:
        return self.params()[key]

    def params(self) -> Dict[str, Any]:
        """Parameters with defaults filled in for optional ones."""
        p = {k: value(v) for k, v in self.doc["parameters"].items()}
        spec = PARAM_SPECS.get(self.type, {"optional": {}})
        for key, (_, default) in spec["optional"].items():
            p.setdefault(key, default)
        return p

    @property
    def is_panel(self) -> bool:
        return self.type in PANEL_TYPES or self.universe == ALL_IN_DATA

    @property
    def shorts(self) -> bool:
        return uses_shorts(self.type, self.params())

    @property
    def market_neutral(self) -> bool:
        """Long-short books judged against zero rather than buy-and-hold."""
        return self.type == "pairs" or (self.type in ("cross_sectional", "portfolio_spread") and self.shorts)

    def constraint(self, key: str):
        c = self.doc.get("constraints", {})
        return value(c[key]) if key in c else None

    @property
    def max_gross(self) -> float:
        v = self.constraint("max_gross_leverage")
        return float(v) if v is not None else default_max_gross(self.type, self.params())

    @property
    def borrow_fee_bps(self) -> float:
        v = self.constraint("borrow_fee_bps_annual")
        return float(v) if v is not None else 0.0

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


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _check_kind(key: str, v, kind) -> Optional[str]:
    if kind == INT and not (isinstance(v, int) and not isinstance(v, bool)):
        return f"parameters.{key} must be a whole number, got {v!r}"
    if kind == NUM and not _is_num(v):
        return f"parameters.{key} must be a number, got {v!r}"
    if kind == BOOL and not isinstance(v, bool):
        return f"parameters.{key} must be true or false, got {v!r}"
    if kind == SYMBOLS and not (isinstance(v, list) and v and all(isinstance(x, str) and x for x in v)):
        return f"parameters.{key} must be a non-empty list of symbols, got {v!r}"
    if isinstance(kind, tuple) and v not in kind:
        return f"parameters.{key} must be one of {list(kind)}, got {v!r}"
    return None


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
    spec = PARAM_SPECS[stype]
    raw = {k: value(v) for k, v in doc["parameters"].items()}
    for key, kind in spec["required"].items():
        if key not in raw:
            errs.append(f"parameters.{key} is required for {stype}")
        elif raw[key] != UNSPECIFIED:
            e = _check_kind(key, raw[key], kind)
            if e:
                errs.append(e)
    for key, (kind, _) in spec["optional"].items():
        if key in raw and raw[key] not in (UNSPECIFIED, None):
            e = _check_kind(key, raw[key], kind)
            if e:
                errs.append(e)
    for key in raw:
        if key not in spec["required"] and key not in spec["optional"]:
            errs.append(f"parameters.{key} is not used by {stype}")
    if errs:
        return errs

    p = {k: (raw[k] if k in raw else d) for k, (_, d) in spec["optional"].items()}
    p.update({k: raw[k] for k in spec["required"]})
    universe = value(doc["universe"])
    n_universe = None if universe == ALL_IN_DATA else len(universe)

    def need(cond, msg):
        if not cond:
            errs.append(msg)

    if stype == "ma_crossover":
        need(p["fast_window"] >= 1 and p["slow_window"] >= 2, "fast_window must be >= 1 and slow_window >= 2")
        need(p["fast_window"] < p["slow_window"], "fast_window must be smaller than slow_window")
    if stype == "breakout":
        need(p["window"] >= 1, "window must be >= 1")
    if stype in ("ma_crossover", "breakout"):
        need(0 <= p["band"] < 0.5, "band must be between 0 and 0.5 (0.01 = 1%)")
        need(p["hold_period"] is None or p["hold_period"] >= 1, "hold_period must be >= 1 or absent")
    if stype == "momentum":
        need(p["lookback_days"] >= 1, "lookback_days must be >= 1")
        need(p["skip_days"] >= 0, "skip_days must be >= 0")
        need(n_universe is not None, "momentum needs an explicit list of symbols")
        if n_universe is not None:
            need(1 <= p["top_n"] <= n_universe, f"top_n must be between 1 and the universe size ({n_universe})")
    if stype == "time_series_momentum":
        need(p["lookback_days"] >= 1 and p["skip_days"] >= 0, "lookback_days >= 1 and skip_days >= 0")
        vt = p["vol_target_annual"]
        need(vt is None or 0 < vt <= 2, "vol_target_annual must be like 0.40 (= 40%) or absent")
        need(p["vol_com"] is None or p["vol_com"] >= 1, "vol_com must be >= 1")
    if stype == "volatility_managed":
        need(p["vol_window"] >= 2, "vol_window must be >= 2")
        need(0 < p["vol_target_annual"] <= 2, "vol_target_annual must be like 0.15 (= 15%)")
    if stype == "cross_sectional":
        need(p["lookback_days"] >= 1 and p["skip_days"] >= 0, "lookback_days >= 1 and skip_days >= 0")
        need(p["holding_period"] >= 1, "holding_period must be >= 1")
        if p["select"] == "fraction":
            need(0 < p["select_value"] <= 0.5, "select_value as a fraction must be in (0, 0.5], e.g. 0.1 for deciles")
        else:
            need(float(p["select_value"]).is_integer() and p["select_value"] >= 1,
                 "select_value as a count must be a whole number >= 1")
    if stype == "portfolio_spread":
        need(n_universe is not None, "portfolio_spread needs an explicit list of symbols")
        legs = list(p["long"]) + list(p["short"] or [])
        if n_universe is not None:
            need(all(s in universe for s in legs), "every long and short symbol must be in the universe")
        need(len(set(legs)) == len(legs), "a symbol cannot be in both legs, or twice in one leg")
    if stype == "pairs":
        need(p["formation_period"] >= 5 and p["trading_period"] >= 1, "formation_period >= 5 and trading_period >= 1")
        need(p["n_pairs"] >= 1, "n_pairs must be >= 1")
        need(p["entry_threshold_sd"] > 0, "entry_threshold_sd must be > 0")

    # benchmark / universe combinations
    if value(doc["benchmark"]) == EW_UNIVERSE and universe != ALL_IN_DATA and n_universe < 2:
        errs.append("equal_weight_universe benchmark needs at least 2 symbols")

    # portfolio constraints
    cons = {k: value(v) for k, v in doc.get("constraints", {}).items()}
    if may_lever(stype, p) and "max_gross_leverage" not in cons:
        errs.append("this strategy can use leverage: set constraints.max_gross_leverage (the paper's "
                    "limit, or a recorded assumption; 1 = no leverage)")
    if uses_shorts(stype, p) and "borrow_fee_bps_annual" not in cons:
        errs.append("this strategy sells short: set constraints.borrow_fee_bps_annual (yearly cost "
                    "of borrowing shares, in bps; 0 if you assume none)")
    mg = cons.get("max_gross_leverage")
    if mg is not None and (not _is_num(mg) or not 0 < mg <= 10):
        errs.append("constraints.max_gross_leverage must be a number between 0 and 10")
    bf = cons.get("borrow_fee_bps_annual")
    if bf is not None and (not _is_num(bf) or bf < 0):
        errs.append("constraints.borrow_fee_bps_annual must be a number >= 0")

    for key in ("commission_bps", "slippage_bps"):
        v = value(doc["costs"][key])
        if not _is_num(v) or v < 0:
            errs.append(f"costs.{key} must be a number >= 0")
    cr = value(doc["cash_rate_annual"])
    if cr != FROM_FILE and (not _is_num(cr) or not -0.05 <= cr <= 0.25):
        errs.append("cash_rate_annual must be a number like 0.02 (= 2% per year) or \"from_file\"")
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
