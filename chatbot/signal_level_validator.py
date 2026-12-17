"""
Validate target/stop ladder levels against signal direction and today price.
Used after SmartDataFetcher returns entry rows to flag stale or mislabeled levels.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .smart_data_fetcher import SYMBOL_SIGNAL_COMPOUND_COL

TARGET_COLUMN = (
    "Targets (Historic Rise or Fall to Pivot/Avg % Gain of Historic Winning trades/"
    "Function Specific Target/Horizontal/F-Stack 1/F-Stack 2/EMA 200) [$]"
)
STOP_COLUMN = (
    "Stop Loss (Recent Extrema/Horizontal/F-Stack 1/F-Stack 2/F-Track 1/F-Track 2/EMA 200) [$]"
)
TODAY_PRICE_COLUMN = "Today Trading Date/Price[$], Today Price vs Signal"
SIGNAL_OPEN_PRICE_COLUMN = "Signal Open Price"

LADDER_SLOT_LABELS = (
    "Pivot",
    "AvgGain",
    "FuncSpecific",
    "Horizontal",
    "FStack1",
    "FStack2",
    "EMA200",
)

# Stop Loss column order differs from Targets (see STOP_COLUMN header).
STOP_SLOT_LABELS = (
    "RecentExtrema",
    "Horizontal",
    "FStack1",
    "FStack2",
    "FTrack1",
    "FTrack2",
    "EMA200",
)

_STOP_SKIP = re.compile(
    r"no\s+(?:stop\s+loss|support|f-track|f-stack|target|ema)",
    re.I,
)
_NUMERIC = re.compile(r"(\d+(?:\.\d+)?)")


def _parse_direction(compound: str) -> Optional[str]:
    if ", Long," in compound:
        return "Long"
    if ", Short," in compound:
        return "Short"
    return None


def _parse_today_price(today_field: str) -> Optional[float]:
    if not today_field or not str(today_field).strip():
        return None
    m = re.search(r"\(Price:\s*([\d.]+)\)", str(today_field), re.I)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def _parse_ladder(raw: Any, labels: Tuple[str, ...] = LADDER_SLOT_LABELS) -> Dict[str, Optional[float]]:
    slots: Dict[str, Optional[float]] = {label: None for label in labels}
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return slots
    text = str(raw).strip()
    if not text:
        return slots
    parts = text.split("/")
    for i, label in enumerate(labels):
        if i >= len(parts):
            break
        part = parts[i].strip()
        if _STOP_SKIP.search(part):
            continue
        m = _NUMERIC.search(part)
        if m:
            try:
                slots[label] = float(m.group(1))
            except ValueError:
                pass
    return slots


def _parse_signal_price(compound: str) -> Optional[float]:
    m = re.search(r"\(Price:\s*([\d.]+)\)", str(compound or ""), re.I)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def _pct_move(level: float, base: float) -> Optional[float]:
    """Signed % move from base to level; None when base is unusable."""
    if not base or base <= 0:
        return None
    return (level - base) / base * 100.0


def _fmt_level(value: float) -> str:
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:.4f}".rstrip("0").rstrip(".")


def build_level_distance_lines(record: Dict[str, Any]) -> List[str]:
    """Precomputed % distance of every numeric target/stop vs today and signal price.

    The model must quote these instead of doing percent arithmetic itself; on
    6-7 digit prices (KRW, JPY, INR) it mis-scales (e.g. target-today / 100).
    """
    compound = str(record.get(SYMBOL_SIGNAL_COMPOUND_COL, ""))
    today = _parse_today_price(str(record.get(TODAY_PRICE_COLUMN, "")))
    signal = _parse_signal_price(compound)
    if today is None and signal is None:
        return []
    lines: List[str] = []
    for kind, col, labels in (
        ("Target", TARGET_COLUMN, LADDER_SLOT_LABELS),
        ("Stop", STOP_COLUMN, STOP_SLOT_LABELS),
    ):
        slots = _parse_ladder(record.get(col, ""), labels)
        for label in labels:
            level = slots.get(label)
            if level is None:
                continue
            parts = []
            vs_today = _pct_move(level, today) if today else None
            vs_signal = _pct_move(level, signal) if signal else None
            if vs_today is not None:
                parts.append(f"{vs_today:+.2f}% vs today ({_fmt_level(today)})")
            if vs_signal is not None:
                parts.append(f"{vs_signal:+.2f}% vs signal ({_fmt_level(signal)})")
            if parts:
                lines.append(f"{kind} {label} {_fmt_level(level)}: " + "; ".join(parts))
    return lines


def _first_numeric_stop(stop_slots: Dict[str, Optional[float]]) -> Optional[Tuple[str, float]]:
    for label in ("Pivot", "Horizontal", "FStack1", "FStack2", "EMA200", "AvgGain", "FuncSpecific"):
        val = stop_slots.get(label)
        if val is not None:
            return label, val
    return None


def validate_entry_record(record: Dict[str, Any]) -> List[str]:
    """Return human-readable warnings for one entry signal record."""
    warnings: List[str] = []
    compound = str(record.get(SYMBOL_SIGNAL_COMPOUND_COL, ""))
    direction = _parse_direction(compound)
    today_raw = record.get(TODAY_PRICE_COLUMN, "")
    today_price = _parse_today_price(str(today_raw))
    if today_price is None:
        return warnings

    stop_raw = record.get(STOP_COLUMN, "")
    stop_slots = _parse_ladder(stop_raw)
    first_stop = _first_numeric_stop(stop_slots)
    if first_stop:
        slot_name, stop_price = first_stop
        if direction == "Long" and stop_price >= today_price:
            warnings.append(
                f"Long signal: Recent/numeric stop ({slot_name}=${stop_price:.4f}) is at or above "
                f"today price (${today_price:.4f}) — treat as stale/breached, not active protection."
            )
        elif direction == "Short" and stop_price <= today_price:
            warnings.append(
                f"Short signal: stop ({slot_name}=${stop_price:.4f}) is at or below "
                f"today price (${today_price:.4f}) — likely stale or mislabeled."
            )

    target_raw = record.get(TARGET_COLUMN, "")
    target_slots = _parse_ladder(target_raw)
    ema_target = target_slots.get("EMA200")
    ema_stop = stop_slots.get("EMA200")
    if ema_target is not None and ema_stop is None:
        stop_text = str(stop_raw).lower()
        if "no ema 200 stop" in stop_text or "no ema 200 support" in stop_text:
            warnings.append(
                f"EMA 200 value ${ema_target:.4f} appears only under Targets — do not report it as "
                "an EMA 200 stop when Stop Loss column has no EMA 200 level."
            )

    return warnings


def build_entry_validation_section(df: pd.DataFrame) -> str:
    """Build a prompt appendix listing per-row target/stop consistency warnings."""
    if df is None or df.empty:
        return ""
    lines: List[str] = []
    for idx, row in df.iterrows():
        rec = row.to_dict()
        row_warnings = validate_entry_record(rec)
        if not row_warnings:
            continue
        sym = str(rec.get(SYMBOL_SIGNAL_COMPOUND_COL, f"row {idx}"))[:80]
        lines.append(f"- {sym}")
        for w in row_warnings:
            lines.append(f"  - {w}")
    out = ""
    if lines:
        out += (
            "=== SIGNAL LEVEL VALIDATION (auto-check) ===\n"
            "Use these warnings when citing stops/targets. Each bullet is one signal row.\n"
            + "\n".join(lines) + "\n"
        )
    dist_lines: List[str] = []
    for idx, row in df.iterrows():
        rec = row.to_dict()
        row_dist = build_level_distance_lines(rec)
        if not row_dist:
            continue
        sym = str(rec.get(SYMBOL_SIGNAL_COMPOUND_COL, f"row {idx}"))[:80]
        dist_lines.append(f"- {sym}")
        dist_lines.extend(f"  - {d}" for d in row_dist)
    if dist_lines:
        out += (
            "\n=== PRECOMPUTED LEVEL DISTANCES (exact; quote, never recompute) ===\n"
            "Signed % = (level - base) / base. Use these for every target % and stop/risk %.\n"
            + "\n".join(dist_lines) + "\n"
        )
    return out


EXIT_SIGNAL_COLUMN = "Exit Signal Date/Price[$]"
_EXIT_CELL = re.compile(r"(\d{4}-\d{2}-\d{2}).*?Price:\s*(-?\d+(?:\.\d+)?)")


def build_closed_trade_distance_lines(record: Dict[str, Any]) -> List[str]:
    """Precomputed % distances for a closed trade: vs signal price and vs exit price.

    Today's price says nothing about a closed trade, so it is never a base here.
    BDGI.TO DELTADRIFT 2026-10-26 got "stop 0.29% below entry" from a today-based
    field; vs signal the F-Stack 1 stop sat 1.49% below.
    """
    compound = str(record.get(SYMBOL_SIGNAL_COMPOUND_COL, ""))
    signal = _parse_signal_price(compound)
    m = _EXIT_CELL.search(str(record.get(EXIT_SIGNAL_COLUMN, "")))
    exit_price = float(m.group(2)) if m else None
    if signal is None:
        return []
    lines: List[str] = []
    if exit_price is not None:
        realized = _pct_move(exit_price, signal)
        if _parse_direction(compound) == "Short" and realized is not None:
            realized = -realized
        if realized is not None:
            lines.append(
                f"Realized: exit {_fmt_level(exit_price)} on {m.group(1)} = {realized:+.2f}% vs signal ({_fmt_level(signal)})"
            )
    for kind, col, labels in (
        ("Target", TARGET_COLUMN, LADDER_SLOT_LABELS),
        ("Stop", STOP_COLUMN, STOP_SLOT_LABELS),
    ):
        slots = _parse_ladder(record.get(col, ""), labels)
        for label in labels:
            level = slots.get(label)
            if level is None:
                continue
            parts = [f"{_pct_move(level, signal):+.2f}% vs signal ({_fmt_level(signal)})"]
            if exit_price:
                parts.append(f"{_pct_move(level, exit_price):+.2f}% vs exit ({_fmt_level(exit_price)})")
            lines.append(f"{kind} {label} {_fmt_level(level)}: " + "; ".join(parts))
    return lines


def build_closed_trade_section(df: pd.DataFrame) -> str:
    """Prompt appendix with precomputed distances for every closed (exit) row."""
    if df is None or df.empty:
        return ""
    out: List[str] = []
    for idx, row in df.iterrows():
        rec = row.to_dict()
        lines = build_closed_trade_distance_lines(rec)
        if not lines:
            continue
        out.append(f"- {str(rec.get(SYMBOL_SIGNAL_COMPOUND_COL, f'row {idx}'))[:80]} (CLOSED)")
        out.extend(f"  - {line}" for line in lines)
    if not out:
        return ""
    return (
        "=== PRECOMPUTED CLOSED-TRADE DISTANCES (exact; quote, never recompute) ===\n"
        "Signed % = (level - base) / base. Bases are the signal and exit prices only; "
        "today's price is not a base for a closed trade.\n" + "\n".join(out) + "\n"
    )
