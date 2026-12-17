"""On-demand research jobs (Rohit 21 Oct 2026): caps, persistence, scoring path. No network."""

from __future__ import annotations

import sys
import types

import pytest

from src.conviction_engine import agent_dims, on_demand_research as odr


@pytest.fixture()
def env(tmp_path, monkeypatch):
    store: dict[str, dict] = {
        "AMD": {"ticker": "AMD", "quote_type": "EQUITY", "asset_type": "EQUITY", "company_name": "Advanced Micro Devices",
                "agent_dim_provenance": {d: {"source": "agent"} for d in odr.DIMENSIONS} | {"ceo_quality": {"source": "not_run"}}},
    }
    monkeypatch.setattr(odr, "JOBS_DIR", tmp_path / "jobs")
    monkeypatch.setattr(odr, "SPEND_LEDGER", tmp_path / "spend.jsonl")
    monkeypatch.setattr(odr, "load_record", lambda t, *a, **k: dict(store[t]) if t in store else None)
    monkeypatch.setattr(odr, "save_record", lambda r, *a, **k: store.__setitem__(r["ticker"], r))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("TAVILY_API_KEY", "x")
    calls: dict[str, list] = {"recalc": []}

    def fake_ceo(ticker, company):
        # Like the real agent: usage reaches the tally, but the returned dict drops it.
        agent_dims._USAGE_LOCAL.calls.append(
            ("claude-opus-5-5", {"input_tokens": 20_000, "output_tokens": 4_000, "web_search_requests": 3})
        )
        return {"score_0_10": 9, "confidence": 0.85, "rationale": "Lisa Su CEO since Oct 2014", "sources": ["https://ir.amd.com"]}

    monkeypatch.setattr(agent_dims, "compute_ceo_quality_agent", fake_ceo)

    import src.conviction_engine.engine as engine

    def fake_recalc(symbol, overrides=None, trigger="manual", **_):
        calls["recalc"].append((symbol, overrides, trigger))
        rec = {**store[symbol], "bq_components": {"ceo_quality": 2.0}, "conviction_score": 1.0,
               "agent_dim_provenance": {"ceo_quality": {"source": "agent"}}}
        store[symbol] = rec
        return rec

    monkeypatch.setattr(engine, "full_recalculation", fake_recalc)

    class FakeTavily:
        def __init__(self, api_key):
            pass

        def search(self, query, **kw):
            return {"answer": "AMD FCF was $7.1B TTM", "results": [{"title": "10-Q", "url": "https://sec.gov/x"}]}

    monkeypatch.setitem(sys.modules, "tavily", types.SimpleNamespace(TavilyClient=FakeTavily))
    return store, calls


def test_dimension_job_scores_and_records_spend(env):
    store, calls = env
    job = odr.start_research("AMD", dimensions=["all_not_run"], run_async=False)
    assert job["status"] == "done"
    assert job["dimensions"] == ["ceo_quality"]  # the other four already ran, so not re-bought
    symbol, overrides, trigger = calls["recalc"][0]
    assert trigger == "on_demand_research"
    assert overrides["ceo_quality_detail"]["_on_demand"]["job_id"] == job["job_id"]
    assert job["results"]["ceo_quality"]["bq_score"] == 2.0
    assert 0 < job["spent_usd"] == pytest.approx(odr.spent_today(odr.SPEND_LEDGER))


def test_field_job_is_context_only(env):
    store, calls = env
    job = odr.start_research("AMD", fields=["fcf"], run_async=False)
    assert job["status"] == "done" and not calls["recalc"]
    ctx = store["AMD"]["fd_research_context"]["fcf"]
    assert ctx["scored"] is False and ctx["sources"][0]["url"] == "https://sec.gov/x"


def test_caps_and_validation(env, monkeypatch):
    with pytest.raises(odr.ResearchError):
        odr.start_research("AMD", dimensions=["bogus"])
    with pytest.raises(odr.ResearchError) as e:
        odr.start_research("NOPE", dimensions=["ceo_quality"])
    assert e.value.status_code == 404
    monkeypatch.setattr(odr, "DAILY_USD_CAP", 0.01)
    with pytest.raises(odr.ResearchError) as e:
        odr.start_research("AMD", dimensions=["ceo_quality"])
    assert e.value.status_code == 429
    monkeypatch.setattr(odr, "DAILY_USD_CAP", 100.0)
    monkeypatch.setattr(odr, "JOB_USD_CAP", 0.5)
    with pytest.raises(odr.ResearchError):
        odr.start_research("AMD", dimensions=list(odr.DIMENSIONS))
