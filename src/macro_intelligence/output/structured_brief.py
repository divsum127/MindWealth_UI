"""Five-part nightly brief built in code (macro_tasks 5g.1; Rohit 15 Oct item g).

  1. Posture, with a one-line reason
  2. Combo table: state, legs met, each leg's value vs gate, nearest unmet leg and distance,
     horizon, evidence (hit rate with n, source, base rate, evidence grade)
  3. Flagged variables: RARE/EXTREME only, as-of, tier, percentile, tier basis, distance to the
     next gate
  4. Analog table (engine.analogs) -- or, with no combo active, the code-built no-combo line
  5. Flip conditions (engine.combo_legs.build_flip_conditions)

Every number comes from code. The model writes only the posture line and a short comment
(``write_posture_comment``); if it is unavailable the code-built reason is used. Live combo_fires
weekly counts are never shown: evidence is episode-based (episodes.py).
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from src.macro_intelligence.config import load_config

_ACTIVE = ("ACTIVE", "CONFIRMED", "CONFIRMED_3_OF_3", "ESCALATION_ALERT", "PARTIAL")



def _flip_value(v):
    """Round leg values for the brief: 1.0169291461273124 printed raw in the 15 Dec email."""
    if isinstance(v, float):
        return f"{v:.2f}" if abs(v) >= 10 else f"{v:.3f}".rstrip("0").rstrip(".")
    return v

def _fmt_var(vid: str, v: Any) -> str:
    if v is None:
        return "n/a"
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    if vid == "HY":
        return f"{x:.2f}% ({x * 100:.0f}bps)" if x < 50 else f"{x:.0f}bps"
    if vid in ("WTI", "GSR", "CNH", "WALCL"):
        return f"{x:+.2f}% 4-week change"
    if vid == "CAPE":
        return f"{x:.2f}x"
    if vid in ("VXTS", "NFCI"):
        return f"{x:.3f}"
    if vid == "CFTC":
        return f"{x:,.0f} contracts"
    if vid == "CURVE":
        return f"{x:+.0f}bps"
    if vid == "CPI":
        return f"{x:+.2f}pp"
    return f"{x:.2f}"


def _num(v: Any) -> Any:
    return round(v, 2) if isinstance(v, float) else v


def _ordinal(p: Any, var_id: str | None = None) -> str | None:
    if p is None:
        return None
    if var_id == "CFTC":
        try:
            return f"{float(p):.1f}th pctile"   # 95.5th, not a rounded 96th
        except (TypeError, ValueError):
            return str(p)
    try:
        n = int(round(float(p)))
    except (TypeError, ValueError):
        return str(p)
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix} pctile"


def _order(status: str) -> int:
    s = str(status or "").upper()
    if s.split()[0] in _ACTIVE:
        return 0
    if s.startswith("WATCH"):
        return 1
    return 2


def _card_evidence(letter: str, card: dict[str, Any]) -> dict[str, Any]:
    """Evidence from combo_cards (Rohit 30 Nov decisions 9 + 10): episodes, hit rate, base for the
    card's own horizon and sample, one-sided binomial p. Replaces the old frozen panels (D n=46)."""
    hit, base = card.get("hit_rate"), card.get("base_rate")
    out = {
        "status": str(card.get("label") or "Not graded").upper(),
        "horizon": card.get("horizon"),
        "measure": card.get("measure"),
        "hit_rate": hit,
        "base_rate": base,
        "edge_pp": round((hit - base) * 100, 1) if hit is not None and base is not None else None,
        "p_value": card.get("p_value"),
        "n": card.get("episodes"),
        "unit": "episodes",
        "low_n": card.get("low_n"),
        "sample": [card.get("sample_start"), card.get("sample_end")],
        "provisional_text": card.get("provisional_text"),
        "source": card.get("source"),
    }
    if letter == "A" and card.get("fearful"):
        out["fearful_provisional_text"] = card["fearful"].get("provisional_text")
    if card.get("evidence_note"):
        out["note"] = card["evidence_note"]
    return out


def _evidence(letter: str, base_rates: dict[str, Any], card: dict[str, Any] | None = None) -> dict[str, Any]:
    from src.macro_intelligence.engine.combo_metadata import combo_hit_rate_stats

    if card and card.get("provisional_text"):
        return _card_evidence(letter, card)

    try:
        s = combo_hit_rate_stats(letter)
    except Exception:
        return {"status": "UNAVAILABLE"}
    if not s.get("show_hit_rate"):
        return {"status": "NO HIT RATE", "note": "timing warning, no return hit rate"}
    pub = str(s.get("publication_status") or "").upper()
    if pub == "PENDING":
        return {"status": "PENDING", "note": s.get("publication_reason")}
    if "split" in s:
        from src.macro_intelligence.engine.combo_a_split import split_summary_text

        return {"status": "PROVISIONAL", "note": split_summary_text(s.get("split")), "source": "combo_a_split.json"}
    if s.get("insufficient_episodes"):
        return {"status": "INSUFFICIENT EPISODES", "n": s.get("n_obs_primary"),
                "minimum_n": s.get("min_episodes_required"), "horizon": s.get("primary_label")}
    br = (base_rates or {}).get(letter) or {}
    return {
        "status": "VALIDATED" if pub == "VALIDATED" else "PROVISIONAL",
        "horizon": s.get("primary_label"),
        "hit_rate": s.get("hit_rate_primary"),
        "avg_return": s.get("avg_return_primary"),
        "n": s.get("n_obs_primary"),
        "unit": "episodes" if s.get("n_episodes") is not None else "episodes (study panel)",
        "source": s.get("validated_source"),
        "base_rate": br.get("base_rate"),
        "edge_pp": br.get("edge_pp"),
        "note": s.get("provisional_reason"),
    }


def _basis(vid: str, cfg: dict[str, Any]) -> str | None:
    from src.macro_intelligence.engine.percentiles import tier_basis

    return tier_basis(vid, cfg)


def build_structured_brief(payload: dict[str, Any]) -> dict[str, Any]:
    from src.macro_intelligence.claude.nightly_briefing import no_combo_sentence
    from src.macro_intelligence.engine.analogs import analog_table
    from src.macro_intelligence.engine.percentiles import distance_to_next_gate

    cfg = load_config()
    labels = cfg.get("briefing", {}).get("combo_labels", {})
    horizons = {k: (v or {}).get("primary_horizon") for k, v in cfg.get("combo_hit_rates", {}).items()}
    base_rates = payload.get("base_rates") or {}
    active = [c.get("combo") for c in payload.get("active_combos") or [] if c.get("combo")]
    dominant = payload.get("dominant_signal") or None
    no_combo = no_combo_sentence(payload)

    posture = {
        "label": payload.get("brave_fearful_display") or payload.get("brave_fearful") or "NEUTRAL",
        "reason": no_combo or payload.get("dominant_reason") or "",
        "dominant": dominant,
        "active_combos": active,
    }

    leg_rows = {r.get("combo"): r for r in payload.get("combo_leg_table") or []}
    status_rows = {r.get("combo"): r for r in payload.get("combo_status_rows") or []}
    combos = []
    cards = payload.get("combo_cards") or {}
    for letter in ("A", "B", "C", "D", "D_CONF", "E", "F", "G1", "G2"):
        lr = leg_rows.get(letter) or {}
        st = (status_rows.get(letter) or {}).get("status") or lr.get("status") or "INACTIVE"
        combos.append({
            "combo": letter,
            "name": labels.get(letter, letter),
            "status": st,
            "status_label": (status_rows.get(letter) or {}).get("status_label"),
            "direction": lr.get("direction"),
            "legs_met": lr.get("legs_met"),
            "legs_required": lr.get("legs_required"),
            "legs": [{**l, "value": _num(l.get("value")), "distance_to_gate": _num(l.get("distance_to_gate"))}
                     for l in (lr.get("legs") or [])],
            "nearest_unmet_leg": lr.get("nearest_unmet_leg"),
            "horizon": (horizons.get(letter) or "").replace("spx_", "").upper() or None,
            "evidence": _evidence(letter, base_rates, cards.get(letter)),
            "provisional_text": (cards.get(letter) or {}).get("provisional_text"),
        })
    combos.sort(key=lambda r: (_order(r["status"]), r["combo"]))

    var_cfg = {v["id"]: v for v in cfg.get("variables", [])}
    flagged = []
    for v in payload.get("variables_dashboard") or []:
        tier = str(v.get("tier") or "").upper()
        if tier not in ("RARE", "EXTREME"):
            continue
        vid = v.get("variable")
        meta = {"sd_3y_z": v.get("sd_3y_z")}
        flagged.append({
            "variable": vid,
            "value": v.get("current_display") or _fmt_var(vid, v.get("current")),
            "tier": tier,
            "pctile": v.get("pctile_display") or _ordinal(v.get("pctile_3yr"), vid),
            "as_of": v.get("as_of") or v.get("source_date") or payload.get("date"),
            "tier_basis": v.get("tier_basis") or _basis(vid, var_cfg.get(vid, {})),
            "distance_to_next_gate": distance_to_next_gate(vid, var_cfg.get(vid, {}), v.get("current"),
                                                           v.get("pctile_3yr"), tier, meta),
        })
    flagged.sort(key=lambda r: (r["tier"] != "EXTREME", r["variable"]))

    analogs = None if no_combo or not dominant else analog_table(dominant, payload.get("date"))
    return {
        "date": payload.get("date"),
        "posture": posture,
        "combo_table": combos,
        "flagged_variables": flagged,
        "intraday_close_lines": list(payload.get("intraday_close_lines") or []),
        "early_warnings": [w for w in (payload.get("early_warnings") or {}).values() if isinstance(w, dict)],
        "analogs": analogs,
        "similar_conditions": payload.get("similar_conditions"),
        "runic_noticed": [
            c for c in ((payload.get("proactive_findings") or {}).get("findings") or []) if c.get("published")
        ],
        "no_combo_line": no_combo,
        "flip_conditions": payload.get("flip_conditions") or {},
        "posture_line": None,
        "comment": None,
        "model_written": [],
    }


POSTURE_SYSTEM = """You write two lines for the Runic Agent nightly brief. Every number, table and list is already
computed in code and shown to the reader; you add only judgement.
Return exactly:
POSTURE: <one sentence: the posture label and the main reason, using only facts in the data>
COMMENT: <at most 50 words, at most 3 sentences, of plain commentary; no new numbers, thresholds, durations,
analog dates or combos that are not in the data; no hit rates>
Terms: "CFTC FM" is Leveraged Money (Fast Money) positioning, not fund managers.
No markdown, no bullet points, no em dashes."""


def write_posture_comment(brief: dict[str, Any], use_claude: bool = True) -> tuple[str, str, bool]:
    """(posture_line, comment, model_written). Falls back to code text."""
    p = brief["posture"]
    fallback_line = f"Posture {p['label']}. {p['reason']}".strip()
    fallback_comment = ""
    if not use_claude or not os.environ.get("ANTHROPIC_API_KEY"):
        return fallback_line, fallback_comment, False
    try:
        from src.macro_intelligence.claude._client import call_claude
    except Exception:
        return fallback_line, fallback_comment, False
    data = {k: brief[k] for k in ("posture", "combo_table", "flagged_variables", "flip_conditions")}
    data["analogs_summary"] = (brief.get("analogs") or {}).get("summary")
    data["no_combo_line"] = brief.get("no_combo_line")
    try:
        text = call_claude(POSTURE_SYSTEM, json.dumps(data, default=str), max_tokens=300)
    except Exception:
        return fallback_line, fallback_comment, False
    m1 = re.search(r"POSTURE:\s*(.+)", text or "")
    m2 = re.search(r"COMMENT:\s*(.+)", text or "", re.S)
    if not m1:
        return fallback_line, fallback_comment, False
    comment = (m2.group(1).strip() if m2 else "").split("\n")[0]
    if len(comment.split()) > 60:
        # Keep whole sentences only, never a cut-off clause.
        kept, n = [], 0
        for sent in re.split(r"(?<=[.!?])\s+", comment):
            if n + len(sent.split()) > 60:
                break
            kept.append(sent)
            n += len(sent.split())
        comment = " ".join(kept)
    return m1.group(1).strip(), comment, True


def _pct(v: Any) -> str:
    return f"{float(v) * 100:.1f}%" if v is not None else "n/a"


def render_text(brief: dict[str, Any]) -> str:
    """Plain-text five-part brief (email/PDF/page fallback). Section headers let the page format it."""
    out = []
    p = brief["posture"]
    head = brief.get("posture_line") or f"Posture {p['label']}. {p['reason']}"
    s1 = head + (f" {brief['comment']}" if brief.get("comment") else "")
    out.append(f"SECTION 1 — POSTURE\n{s1}")

    lines = []
    for c in brief["combo_table"]:
        ev = c["evidence"]
        if ev.get("provisional_text"):
            evt = (f"{ev['provisional_text']}"
                   + (f", p={ev['p_value']:.2f}" if ev.get("p_value") is not None else "")
                   )
            if ev.get("fearful_provisional_text"):
                evt = f"BRAVE side: {evt}. FEARFUL side: {ev['fearful_provisional_text']}"
        elif ev.get("hit_rate") is not None:
            evt = (f"{ev['status'].lower()} {_pct(ev['hit_rate'])} at {ev.get('horizon')}, n={ev.get('n')} {ev.get('unit')}"
                   + (f", baseline {_pct(ev['base_rate'])}" if ev.get("base_rate") is not None else ""))
        elif ev.get("status") == "INSUFFICIENT EPISODES":
            evt = f"insufficient episodes (n={ev.get('n')}, need {ev.get('minimum_n')})"
        else:
            evt = (ev.get("note") or ev.get("status") or "").strip().rstrip(".")
        legs = "; ".join(
            f"{l['leg']} {l['value']} vs {l['gate']} {'met' if l['met'] else 'not met'}" for l in c["legs"]
        )
        near = c.get("nearest_unmet_leg")
        neart = (f" Nearest unmet: {near['leg']}, {_num(near['distance_to_gate'])}"
                 f"{(' ' + near['unit']) if near.get('unit') else ''} away.") if near else ""
        lines.append(f"Combo {c['combo']} ({c['name']}) is {c.get('status_label') or c['status']}, {c.get('legs_met')}/{c.get('legs_required')} legs. "
                     f"{legs}.{neart} Evidence: {evt}.")
    out.append("SECTION 2 — COMBO TABLE\n" + "\n".join(lines))

    fl = [f"{f['variable']} {f['value']} is {f['tier']} ({f['pctile']}, as of {f['as_of']}). "
          f"Tier basis: {f.get('tier_basis') or 'n/a'}. Next gate: {f.get('distance_to_next_gate') or 'n/a'}."
          for f in brief["flagged_variables"]]
    for w in brief.get("early_warnings") or []:
        if not w.get("is_active"):
            continue
        legs = "; ".join(f"{l['leg']} {l['value']}{l.get('unit') or ''} vs {l['gate']}" for l in w.get("legs") or [])
        since = f" since {w['active_since']}" if w.get("active_since") else ""
        fl.append(f"{w['id']} {w['name']} is ACTIVE{since} ({w.get('publication_status', 'FLAG ONLY').lower()}): {legs}. "
                  f"{w.get('meaning') or ''}".strip())
    out.append("SECTION 3 — FLAGGED VARIABLES\n" + ("\n".join(fl) if fl else "No variable is at RARE or EXTREME."))
    if brief.get("intraday_close_lines"):
        out[-1] += "\nIntraday flashes at the close: " + " | ".join(brief["intraday_close_lines"]) + "."

    a = brief.get("analogs")
    if brief.get("no_combo_line") or not a:
        out.append("SECTION 4 — ANALOGS\n" + (brief.get("no_combo_line") or "No analog table: no dominant combo."))
    else:
        rows = [f"Analog {r['date']}: " + ", ".join(f"{k} {v}" for k, v in r["variables"].items())
                + f"; SPX 1M {r['spx_1m']}%, 3M {r['spx_3m']}%, 6M {r['spx_6m']}%." for r in a["rows"]]
        sm = a["summary"]
        rows.append(f"Summary: n={sm['n']}, median 3M {sm['median_3m']}%, worst {sm['worst_3m']}%, best {sm['best_3m']}%, "
                    f"{sm['hit_definition']} {_pct(sm['hit_rate_3m'])}. Source: our database, past fires of Combo {a['combo']}.")
        out.append(f"SECTION 4 — ANALOGS (Combo {a['combo']})\n" + "\n".join(rows))

    sc = brief.get("similar_conditions") or {}
    if sc.get("rows"):
        near = ", ".join(
            f"{r['date']} (closest on {'/'.join(r['closest_on'])}; SPX 3M {r['spx_3m']}%)" for r in sc["rows"][:3]
        )
        out[-1] += (f"\nClosest past setups across variables (context, not a forecast): {near}. "
                    f"Median 3M of the {sc['summary']['n']}: {sc['summary']['median_3m']}%.")

    fc = brief.get("flip_conditions") or {}
    fl5 = []
    for i, it in enumerate(fc.get("flip") or [], 1):
        um = "; ".join(f"{u['leg']} {_flip_value(u['value'])} vs {u['gate']}" for u in it.get("unmet_legs") or [])
        # Rohit 13 Dec pt 22: D and D-confirmed warn of a dip within 1 month, never a top.
        push = (f"{it['would_push']} (dip warning, not a top)" if it["combo"] in ("D", "D_CONF")
                else it["would_push"])
        fl5.append(f"({i}) Combo {it['combo']} would push {push}: needs {it['legs_still_needed']} more leg(s); {um}.")
    if fc.get("strengthen"):
        fl5.append("Would strengthen: " + ", ".join(f"Combo {it['combo']}" for it in fc["strengthen"]) + ".")
    out.append("SECTION 5 — FLIP CONDITIONS\n" + ("\n".join(fl5) if fl5 else "No flip conditions computed."))
    noticed = brief.get("runic_noticed") or []
    if noticed:
        lines = [f"({i}) {c['headline']} " + " ".join(c.get("caveats") or []) for i, c in enumerate(noticed, 1)]
        out.append("SECTION 6 — RUNIC NOTICED (proactive scan, code-built)\n" + "\n".join(lines))
    return "\n\n".join(out)
