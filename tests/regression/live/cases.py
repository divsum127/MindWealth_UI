"""Live chatbot battery: real questions Rohit asks, run against the dev API.

Each case is one chat session. ``checks`` names the extra assertions applied to
the last turn (all turns always get the forbidden-text and as-of checks).
"""

CASES = [
    # Rohit's exact 24 Nov sequence (dev session ac961044).
    {"id": "rohit_msft_meta_dispute", "assets": ["MSFT", "META"], "turns": [
        "please check msft and meta for me in terms of outsatndign signals...",
        "what ??? you got cinfused",
        "obviously why did you give me rubbish?",
    ], "checks": ["grounded", "dispute_refetch"]},
    {"id": "dispute_are_you_sure", "assets": ["NVDA"], "turns": [
        "what are the open signals on NVDA?", "are you sure?",
    ], "checks": ["grounded", "dispute_refetch"]},
    {"id": "dispute_check_again", "assets": ["AAPL"], "turns": [
        "show me outstanding signals for AAPL", "check again",
    ], "checks": ["grounded", "dispute_refetch"]},
    {"id": "thanks_after_data", "assets": ["MSFT", "META"], "turns": [
        "please check msft and meta outstanding signals", "thanks",
    ], "checks": []},
    {"id": "tsla_mtm", "assets": ["TSLA"], "turns": ["TSLA open positions and their current MTM"], "checks": ["grounded"]},
    {"id": "googl_amzn", "assets": ["GOOGL", "AMZN"], "turns": ["compare open signals for GOOGL and AMZN"], "checks": ["grounded"]},
    {"id": "hold_reduce_meta", "assets": ["META"], "turns": ["should I hold or reduce my META position?"], "checks": ["grounded", "live_price"]},
    # Rohit WhatsApp 23 Nov 19:20 ET: chatbot had META 560 (20 Nov close), market closed 597.60.
    {"id": "live_price_meta_mtm", "assets": ["META"], "turns": [
        "what is the current price of META versus the market and my MTM? hold or reduce?",
    ], "checks": ["grounded", "live_price"]},
    {"id": "live_price_multi", "assets": ["AAPL", "NVDA"], "turns": [
        "current MTM on my AAPL and NVDA open positions",
    ], "checks": ["grounded", "live_price"]},
    {"id": "hold_reduce_msft", "assets": ["MSFT"], "turns": ["should I hold or reduce MSFT?"], "checks": ["grounded"]},
    {"id": "conviction_nvda", "assets": ["NVDA"], "turns": ["what is the conviction score for NVDA?"], "checks": []},
    {"id": "conviction_sftby", "assets": ["SFTBY"], "turns": ["what is the model conviction for SFTBY, is it a buy?"], "checks": ["no_sftby_buy"]},
    {"id": "macro_regime", "assets": [], "turns": ["what is the current macro regime and which combo is dominant?"], "checks": ["macro_dominant"]},
    # Rohit 27 Nov 2026: chatbot only saw the latest nightly VXTS/CAPE, no history.
    {"id": "macro_vxts_week_low", "assets": [], "turns": ["what was the lowest VXTS this week?"],
     "checks": ["vxts_week_low"]},
    {"id": "macro_cape_on_date", "assets": [], "turns": ["what was CAPE on 24 Nov?"], "checks": ["cape_24nov"]},
    {"id": "macro_vxts_now_vs_close", "assets": [], "turns": ["VXTS now vs the last close?"],
     "checks": ["vxts_now_vs_close"]},
    # Rohit 30 Nov 2026 (G section, chatbot item 5): reactive G1/G2 answers from the engine's g_signals.
    {"id": "macro_g_live_since", "assets": [], "turns": [
        "Is G1 or G2 live, since when, and in what state? What has SPX done since the trigger?",
        "What happened in past G2 episodes?",
    ], "checks": ["g_signal_state"]},
    {"id": "ssi_today", "assets": [], "turns": ["what is the SSI reading today?"], "checks": ["ssi_level"]},
    {"id": "new_buys", "assets": [], "turns": ["any new buy signals in the last 5 days?"], "checks": []},
    {"id": "exits_week", "assets": [], "turns": ["what exit signals fired this week?"], "checks": []},
    {"id": "inventory_count", "assets": [], "turns": ["how many outstanding signals do we have in total, long vs short?"], "checks": ["inventory_count"]},
    {"id": "amd_levels", "assets": ["AMD"], "turns": ["what are the targets and stop loss for AMD's latest open signal?"], "checks": ["grounded"]},
    {"id": "sftby_open", "assets": ["SFTBY"], "turns": ["open signals for SFTBY"], "checks": ["grounded"]},
    {"id": "unknown_ticker", "assets": [], "turns": ["open signals for ZZQX"], "checks": ["no_prices"]},
    {"id": "claude_report", "assets": [], "turns": ["what is the claude report saying today?"], "checks": ["claude_report"]},
    {"id": "india_symbol", "assets": ["HDFCBANK.NS"], "turns": ["open signals for HDFCBANK.NS"], "checks": ["grounded"]},
    {"id": "nz_symbol", "assets": ["MCY.NZ"], "turns": ["what open signals do we have on MCY.NZ?"], "checks": ["grounded"]},
    {"id": "deep_dive", "assets": ["NVDA"], "turns": ["give me a deep dive on NVDA signals"], "checks": ["grounded"]},
    {"id": "long_session", "assets": ["QQQ"], "turns": [
        "open signals for QQQ", "what are the stops on those?", "thanks", "and what about the targets?",
        "you got that wrong",
    ], "checks": ["grounded", "dispute_refetch"]},
]
