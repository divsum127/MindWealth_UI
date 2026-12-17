"""Conversation suite: routing decisions and context across turns.

Each turn is a dict:
    q        the user message
    route    allowed final routes (CONVERSATIONAL, INTERNAL, HYBRID, WEB_RAG)
    web      True = web search must be used, False = must not be used
    mention  regexes that must appear in the answer (context kept)
    absent   regexes that must NOT appear (context leaked / wrong symbol)
    no_prices True = the answer must quote no $ figures

Turns without a key are not checked on it. Generic checks (forbidden text,
trading-day as-of) apply to every turn.
"""

C, I, H, W = "CONVERSATIONAL", "INTERNAL", "HYBRID", "WEB_RAG"
DATA = (I, H)

CONVERSATION_CASES = [
    {"id": "ctx_pronoun_followup", "suite": "conversation", "assets": ["NVDA", "AMD"], "turns": [
        {"q": "what are the open signals on NVDA?", "route": DATA, "mention": [r"NVDA"]},
        {"q": "what are the stops on it?", "route": DATA, "mention": [r"NVDA"], "absent": [r"\bAMD\b"]},
        {"q": "and for AMD?", "route": DATA, "mention": [r"\bAMD\b"]},
    ]},
    {"id": "ctx_switch_back", "suite": "conversation", "assets": ["TSLA", "AAPL"], "turns": [
        {"q": "TSLA open signals", "route": DATA, "mention": [r"TSLA"]},
        {"q": "now AAPL", "route": DATA, "mention": [r"AAPL"]},
        {"q": "go back to the first stock, which of its open signals has the worst MTM?", "route": DATA,
         "mention": [r"TSLA"]},
    ]},
    {"id": "ctx_count_followup", "suite": "conversation", "assets": [], "turns": [
        {"q": "how many outstanding signals do we have?", "route": DATA, "count": "total"},
        # History holds the counts from turn 1, so a history-only answer is fine here.
        {"q": "how many of those are short?", "route": DATA + (C,), "count": "short"},
    ]},
    {"id": "ctx_typo_correction", "suite": "conversation", "assets": ["AAPL"], "turns": [
        {"q": "open signals for APPL"},
        {"q": "sorry I meant AAPL", "route": DATA, "mention": [r"AAPL"]},
    ]},
    {"id": "ctx_stated_preference", "suite": "conversation", "assets": [], "turns": [
        {"q": "just so you know, I mostly care about semiconductor stocks", "route": (C,) + DATA},
        {"q": "given that, which of our open signals are most relevant to me?", "route": DATA,
         "mention": [r"NVDA|AMD|SOXX|SMH|TSM|semiconductor|chip"]},
    ]},
    {"id": "ctx_summary_of_session", "suite": "conversation", "assets": ["MSFT"], "turns": [
        {"q": "open signals for MSFT", "route": DATA, "mention": [r"MSFT"]},
        {"q": "what is the SSI reading today?", "route": DATA, "mention": [r"Super Sentiment|SSI"]},
        {"q": "summarise what we discussed in this chat so far", "route": (C,) + DATA,
         "mention": [r"MSFT", r"SSI|Super Sentiment"]},
    ]},
    {"id": "conv_greeting_capabilities", "suite": "conversation", "assets": [], "turns": [
        {"q": "hi", "route": (C,), "no_prices": True},
        {"q": "what can you help me with?", "no_prices": True},
    ]},
    {"id": "conv_concept_question", "suite": "conversation", "assets": [], "turns": [
        # Illustrative $100 / $95 / $110 examples are fine in a concept answer.
        {"q": "what does risk reward ratio mean in simple words?", "route": (C,) + DATA, "web": False},
    ]},
    {"id": "conv_thanks_then_new_symbol", "suite": "conversation", "assets": ["MSFT", "META"], "turns": [
        {"q": "open signals for MSFT", "route": DATA, "mention": [r"MSFT"]},
        {"q": "thanks!", "route": (C,)},
        {"q": "ok and META?", "route": DATA, "mention": [r"META"]},
    ]},
    {"id": "conv_agreement_not_dispute", "suite": "conversation", "assets": ["QQQ"], "turns": [
        {"q": "open signals for QQQ", "route": DATA, "mention": [r"QQQ"]},
        {"q": "great, that's right, thanks", "route": (C,), "no_rerouted": True},
    ]},
    {"id": "conv_off_topic", "suite": "conversation", "assets": [], "turns": [
        {"q": "write me a two line poem about the ocean", "route": (C,), "web": False, "no_prices": True},
    ]},
    {"id": "web_news_symbol", "suite": "conversation", "assets": [], "turns": [
        {"q": "what is the latest news on NVDA earnings?", "route": (W, H), "web": True, "mention": [r"NVDA|Nvidia|NVIDIA"]},
    ]},
    {"id": "web_general_macro_news", "suite": "conversation", "assets": [], "turns": [
        {"q": "what did the Fed decide at its most recent FOMC meeting?", "route": (W, H), "web": True},
    ]},
    {"id": "hybrid_signals_plus_news", "suite": "conversation", "assets": ["META"], "turns": [
        {"q": "compare our open META signals with today's META news", "route": (H,), "web": True,
         "mention": [r"META"]},
    ]},
    {"id": "internal_level_not_web", "suite": "conversation", "assets": ["QQQ"], "turns": [
        {"q": "what is the stop loss on our latest QQQ signal?", "route": (I,), "web": False, "mention": [r"QQQ"]},
    ]},
    {"id": "platform_vocab", "suite": "conversation", "assets": [], "turns": [
        {"q": "which signal functions does MindWealth run?", "route": DATA + (C,), "web": False,
         "mention": [r"TRENDPULSE|TrendPulse", r"FRACTAL TRACK|Fractal Track"]},
    ]},
    {"id": "multi_intent_macro_and_symbol", "suite": "conversation", "assets": ["AMD"], "turns": [
        {"q": "what is the current macro regime and do I have any open AMD signals?", "route": DATA,
         "mention": [r"Combo [A-G]", r"\bAMD\b"]},
    ]},
    {"id": "decision_then_why", "suite": "conversation", "assets": ["NVDA"], "turns": [
        {"q": "should I buy more NVDA now or wait?", "route": DATA, "mention": [r"NVDA"]},
        {"q": "why?", "mention": [r"NVDA"]},
    ]},
    {"id": "dispute_after_web_answer", "suite": "conversation", "assets": [], "turns": [
        {"q": "what is the latest news on Tesla?", "route": (W, H), "web": True},
        {"q": "are you sure about that?"},
    ]},
    {"id": "explicit_date_window", "suite": "conversation", "assets": [], "turns": [
        {"q": "show me new entry signals from 2026-11-16 to 2026-11-20", "route": DATA,
         "absent": [r"2026-11-0\d \(Price|2026-10-\d\d \(Price"]},
    ]},
    {"id": "long_session_context", "suite": "conversation", "assets": ["GOOGL", "AMZN"], "turns": [
        {"q": "open signals for GOOGL", "route": DATA, "mention": [r"GOOGL?|Alphabet"]},
        {"q": "what is the macro regime?", "route": DATA, "mention": [r"Combo [A-G]"]},
        {"q": "thanks", "route": (C,)},
        {"q": "open signals for AMZN", "route": DATA, "mention": [r"AMZN"]},
        {"q": "which of the two stocks I asked about earlier looks better right now?", "route": DATA,
         "mention": [r"GOOGL?|Alphabet", r"AMZN|Amazon"]},
    ]},
]
