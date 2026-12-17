"""On-demand research for one ticker (Rohit 21 Oct 2026).

"i shd be allowed to click Tavily and ask for it to be filled up / context provided from
a source. this is when using this platform as a terminal to investigate ideas."

Agent dimensions stay request-only (Rohit 24 Sep), so every stored record shows the five
agentic BQ lines as "not run". This module is the request: a user clicks on a dimension
or an unknown FD vote and one ticker is researched, with sources, under a USD cap.

Two kinds of request:

* **dimensions** — the existing Claude web-search agents in ``agent_dims`` (CEO quality,
  moat, macro tailwind, deal delay, reinvestment runway). Results are written to
  ``manual_overrides`` the same way a scheduled agent run would, tagged ``_on_demand``,
  and the record is rescored. They persist through nightly recalculation like any other
  agent result.
* **fields** — Tavily search for an FD vote's inputs (revenue, margins, FCF, EPS
  revisions, buybacks). Stored as cited context in ``fd_research_context`` and **not
  scored**: Tavily is research evidence, not a statement source (decision 19 Sep 2026).

A job runs in a background thread of the API process (calls take 30-90s each) and its
state lives in a JSON file, so the status endpoint can be polled.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..config_paths import CONVICTION_STORE_DIR
from .store import load_record, sanitize_ticker, save_record

logger = logging.getLogger(__name__)

JOBS_DIR = CONVICTION_STORE_DIR / "research_jobs"
SPEND_LEDGER = CONVICTION_STORE_DIR / "research_spend.jsonl"

# BQ dimension -> manual_overrides detail key, as in engine.AGENT_DIMENSION_DETAILS.
DIMENSIONS: dict[str, str] = {
    "ceo_quality": "ceo_quality_detail",
    "competitive_moat": "competitive_moat_detail",
    "macro_tailwind": "macro_tailwind_detail",
    "deal_delay_risk": "deal_delay_detail",
    "reinvestment_runway": "reinvestment_runway_detail",
}

FD_FIELDS: dict[str, str] = {
    "revenue": "quarterly revenue and year-over-year revenue growth for the last several quarters",
    "margins": "gross margin for the latest quarter and trailing twelve months versus a year earlier",
    "fcf": "free cash flow (operating cash flow minus capex) trailing twelve months versus the prior year",
    "eps_revisions": "analyst EPS estimate revisions for the current fiscal year",
    "buybacks": "share repurchases (buybacks) in the last twelve months and change in shares outstanding",
}

# USD per million tokens (input, output), as in scripts/conviction_agent_pilot.py.
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00)}
WEB_SEARCH_USD = 10.00 / 1000
# Worst case for one dimension call: 60k input, the full 16k output, eight searches.
WORST_CALL_TOKENS = (60_000, 16_000, 8)
TAVILY_CALL_USD = 0.016  # advanced search = 2 credits at ~$0.008

JOB_USD_CAP = float(os.environ.get("CONVICTION_RESEARCH_JOB_USD", "5"))
DAILY_USD_CAP = float(os.environ.get("CONVICTION_RESEARCH_DAILY_USD", "20"))
# A job whose thread died with the process (restart) stays "running" forever otherwise.
STALE_AFTER = timedelta(minutes=20)

_LOCK = threading.Lock()


class ResearchError(RuntimeError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def call_cost(model: str | None, usage: dict[str, Any] | None) -> float:
    usage = usage or {}
    price_in, price_out = PRICES.get(model or "", PRICES["claude-opus-5-5"])
    return (
        usage.get("input_tokens", 0) * price_in
        + usage.get("cache_creation_input_tokens", 0) * price_in * 1.25
        + usage.get("cache_read_input_tokens", 0) * price_in * 0.1
        + usage.get("output_tokens", 0) * price_out
    ) / 1_000_000 + usage.get("web_search_requests", 0) * WEB_SEARCH_USD


def worst_call_cost(model: str | None = None) -> float:
    tokens_in, tokens_out, searches = WORST_CALL_TOKENS
    return call_cost(model, {"input_tokens": tokens_in, "output_tokens": tokens_out, "web_search_requests": searches})


def _model() -> str:
    from .agent_dims import _DEFAULT_MODEL

    return _DEFAULT_MODEL


def spent_today(ledger: Path | None = None) -> float:
    path = ledger or SPEND_LEDGER
    if not path.exists():
        return 0.0
    today = date.today().isoformat()
    total = 0.0
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if str(row.get("at", "")).startswith(today):
            total += float(row.get("usd") or 0.0)
    return total


def _record_spend(job_id: str, ticker: str, item: str, usd: float) -> None:
    SPEND_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with SPEND_LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": _now(), "job_id": job_id, "ticker": ticker, "item": item, "usd": round(usd, 4)}) + "\n")


def estimate_usd(dimensions: list[str], fields: list[str]) -> dict[str, float]:
    """Worst case (what the caps check) and a typical figure (what the button shows)."""
    worst = len(dimensions) * worst_call_cost(_model()) + len(fields) * TAVILY_CALL_USD
    # Typical dimension call: ~25k input, ~6k output, four searches.
    typical_dim = call_cost(_model(), {"input_tokens": 25_000, "output_tokens": 6_000, "web_search_requests": 4})
    typical = len(dimensions) * typical_dim + len(fields) * TAVILY_CALL_USD
    return {"worst_case_usd": round(worst, 2), "typical_usd": round(typical, 2)}


def _job_path(job_id: str) -> Path:
    return JOBS_DIR / f"{job_id}.json"


def _save_job(job: dict[str, Any]) -> None:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    job["updated_at"] = _now()
    tmp = _job_path(job["job_id"]).with_suffix(".tmp")
    tmp.write_text(json.dumps(job, default=str, indent=1), encoding="utf-8")
    tmp.replace(_job_path(job["job_id"]))


def get_job(job_id: str) -> dict[str, Any] | None:
    if not job_id or not all(c.isalnum() or c == "-" for c in job_id):
        return None
    path = _job_path(job_id)
    if not path.exists():
        return None
    job = json.loads(path.read_text(encoding="utf-8"))
    if job.get("status") in ("queued", "running"):
        updated = datetime.fromisoformat(job.get("updated_at") or job["created_at"])
        if datetime.now(timezone.utc) - updated > STALE_AFTER:
            job["status"] = "failed"
            job["error"] = "job stopped (API restarted mid-run); start it again"
    return job


def _running_job_for(ticker: str) -> dict[str, Any] | None:
    if not JOBS_DIR.exists():
        return None
    for path in JOBS_DIR.glob("*.json"):
        try:
            job = get_job(path.stem)
        except (OSError, ValueError):
            continue
        if job and job.get("ticker") == ticker and job.get("status") in ("queued", "running"):
            return job
    return None


def start_research(
    ticker: str,
    *,
    dimensions: list[str] | None = None,
    fields: list[str] | None = None,
    requested_by: str | None = None,
    run_async: bool = True,
) -> dict[str, Any]:
    symbol = sanitize_ticker(ticker)
    record = load_record(symbol)
    if record is None:
        raise ResearchError(f"{symbol} is not in the conviction store; score it with lookup first", 404)
    from .scoring import is_equity_asset

    if not is_equity_asset(record, symbol)[0]:
        raise ResearchError(f"{symbol} is not an individual equity; the conviction engine does not score it")

    dims = list(dict.fromkeys(dimensions or []))
    if dims == ["all_not_run"]:
        prov = record.get("agent_dim_provenance") or {}
        dims = [d for d in DIMENSIONS if (prov.get(d) or {}).get("source") in (None, "not_run", "agent_failed")]
    unknown = [d for d in dims if d not in DIMENSIONS]
    if unknown:
        raise ResearchError(f"unknown dimension(s): {', '.join(unknown)}; allowed: {', '.join(DIMENSIONS)}")
    flds = list(dict.fromkeys(fields or []))
    bad = [f for f in flds if f not in FD_FIELDS]
    if bad:
        raise ResearchError(f"unknown field(s): {', '.join(bad)}; allowed: {', '.join(FD_FIELDS)}")
    if not dims and not flds:
        raise ResearchError("nothing to research: pass dimensions and/or fields")
    if dims and not os.environ.get("ANTHROPIC_API_KEY"):
        raise ResearchError("ANTHROPIC_API_KEY is not set on this server", 503)
    if flds and not os.environ.get("TAVILY_API_KEY"):
        raise ResearchError("TAVILY_API_KEY is not set on this server", 503)

    estimate = estimate_usd(dims, flds)
    with _LOCK:
        running = _running_job_for(symbol)
        if running:
            return running
        if estimate["worst_case_usd"] > JOB_USD_CAP:
            raise ResearchError(
                f"worst case ${estimate['worst_case_usd']:.2f} exceeds the per-request cap ${JOB_USD_CAP:.2f}; pick fewer dimensions"
            )
        today = spent_today()
        if today + estimate["worst_case_usd"] > DAILY_USD_CAP:
            raise ResearchError(
                f"daily research budget reached (${today:.2f} of ${DAILY_USD_CAP:.2f} spent today)", 429
            )
        job = {
            "job_id": uuid.uuid4().hex[:16],
            "ticker": symbol,
            "dimensions": dims,
            "fields": flds,
            "requested_by": requested_by,
            "status": "queued",
            "created_at": _now(),
            "estimate": estimate,
            "spent_usd": 0.0,
            "progress": [],
            "results": {},
            "error": None,
        }
        _save_job(job)

    if run_async:
        threading.Thread(target=_run_job, args=(job["job_id"],), daemon=True, name=f"research-{symbol}").start()
    else:
        _run_job(job["job_id"])
    return get_job(job["job_id"]) or job


def _run_dimension(dim: str, symbol: str, record: dict[str, Any]) -> dict[str, Any]:
    from . import agent_dims
    from .scoring import is_hardware_or_semiconductor_sector

    company = str(record.get("company_name") or record.get("long_name") or symbol)
    if dim == "ceo_quality":
        return agent_dims.compute_ceo_quality_agent(symbol, company)
    if dim == "competitive_moat":
        info = {"sector": record.get("sector"), "industry": record.get("industry")}
        return agent_dims.compute_competitive_moat_agent(
            symbol, company, is_hardware_sector=is_hardware_or_semiconductor_sector(info)
        )
    if dim == "macro_tailwind":
        return agent_dims.compute_macro_tailwind(symbol, company, str(record.get("business_type") or "unknown"))
    if dim == "deal_delay_risk":
        return agent_dims.compute_deal_delay_agent(symbol, company)
    from .tam_sourcing import fetch_revenue_backlog_xbrl

    try:
        backlog = fetch_revenue_backlog_xbrl(symbol)
    except Exception:
        backlog = None
    revenue = record.get("revenue_ttm") or record.get("fwd_revenue_stored")
    return agent_dims.compute_reinvestment_runway_agent(symbol, company, float(revenue) if revenue else None, backlog)


def tavily_field_context(symbol: str, company: str, field: str) -> dict[str, Any]:
    from tavily import TavilyClient

    query = f"{company} ({symbol}) {FD_FIELDS[field]}"
    client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    resp = client.search(query, search_depth="advanced", include_answer="advanced", max_results=5)
    sources = [
        {"title": r.get("title"), "url": r.get("url"), "published_date": r.get("published_date")}
        for r in (resp.get("results") or [])
        if r.get("url")
    ]
    return {
        "field": field,
        "query": query,
        "answer": (resp.get("answer") or "").strip() or None,
        "sources": sources,
        "fetched_at": _now(),
        "provider": "tavily",
        "scored": False,
    }


def _run_job(job_id: str) -> None:
    job = get_job(job_id)
    if job is None:
        return
    symbol = job["ticker"]
    job["status"] = "running"
    _save_job(job)
    try:
        record = load_record(symbol) or {}
        model = _model()
        overrides: dict[str, Any] = {}
        stamp = {"job_id": job_id, "requested_at": job["created_at"], "requested_by": job.get("requested_by")}

        for dim in job["dimensions"]:
            if job["spent_usd"] + worst_call_cost(model) > JOB_USD_CAP:
                job["progress"].append({"item": dim, "status": "skipped", "reason": "per-request cap"})
                continue
            job["progress"].append({"item": dim, "status": "running", "at": _now()})
            _save_job(job)
            from .agent_dims import drain_usage_tally, start_usage_tally

            start_usage_tally()
            detail = _run_dimension(dim, symbol, record) or {}
            calls = drain_usage_tally()
            usd = sum(call_cost(m, u) for m, u in calls)
            if calls and not detail.get("_api_usage"):
                detail["_api_model"], detail["_api_usage"] = calls[-1]
            job["spent_usd"] = round(job["spent_usd"] + usd, 4)
            _record_spend(job_id, symbol, dim, usd)
            detail["_on_demand"] = {**stamp, "usd": round(usd, 4)}
            overrides[DIMENSIONS[dim]] = detail
            if dim == "reinvestment_runway" and detail.get("tam_revenue_multiple") is not None:
                overrides["reinvestment_runway"] = detail["tam_revenue_multiple"]
            failed = detail.get("rationale") == "Agent unavailable"
            job["progress"][-1].update({"status": "failed" if failed else "done", "usd": round(usd, 4)})
            job["results"][dim] = {
                "score": detail.get("score_0_10", detail.get("score")),
                "confidence": detail.get("confidence"),
                "rationale": detail.get("rationale"),
                "sources": detail.get("sources") or [],
                "failed": failed,
            }
            _save_job(job)

        if overrides:
            from .engine import full_recalculation

            job["progress"].append({"item": "rescore", "status": "running", "at": _now()})
            _save_job(job)
            rescored = full_recalculation(symbol, overrides=overrides, trigger="on_demand_research")
            job["progress"][-1]["status"] = "done"
            prov = rescored.get("agent_dim_provenance") or {}
            for dim in job["dimensions"]:
                if dim in job["results"]:
                    job["results"][dim]["bq_score"] = (rescored.get("bq_components") or {}).get(dim)
                    job["results"][dim]["provenance"] = (prov.get(dim) or {}).get("source")
            job["record_after"] = {
                k: rescored.get(k) for k in ("bq_raw", "valuation_tax", "conviction_score", "fs_class", "fd_direction")
            }
            record = rescored

        if job["fields"]:
            company = str(record.get("company_name") or symbol)
            context = dict(record.get("fd_research_context") or {})
            for field in job["fields"]:
                job["progress"].append({"item": field, "status": "running", "at": _now()})
                _save_job(job)
                ctx = tavily_field_context(symbol, company, field)
                ctx["job_id"] = job_id
                context[field] = ctx
                job["spent_usd"] = round(job["spent_usd"] + TAVILY_CALL_USD, 4)
                _record_spend(job_id, symbol, f"tavily:{field}", TAVILY_CALL_USD)
                job["results"][field] = ctx
                job["progress"][-1]["status"] = "done"
                _save_job(job)
            latest = load_record(symbol) or record
            latest["fd_research_context"] = context
            save_record(latest)

        job["status"] = "done"
    except Exception as exc:  # the job file is the only place a background failure is visible
        logger.exception("on-demand research %s failed for %s", job_id, symbol)
        job["status"] = "failed"
        job["error"] = f"{type(exc).__name__}: {exc}"
    job["finished_at"] = _now()
    _save_job(job)
