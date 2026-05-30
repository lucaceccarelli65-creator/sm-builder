"""
Token/cost tracker for all LLM providers.
- Groq: tracks daily token usage against free limit
- Anthropic/OpenAI/Azure: tracks session cost (pay-per-use)
Persists to disk; daily Groq counters reset automatically.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

DAILY_LIMITS = {
    "groq/llama-3.3-70b-versatile": 100_000,
    "groq/llama-3.1-8b-instant":    500_000,
}

# Cost per 1K tokens (input, output) in USD
COST_PER_1K = {
    "anthropic/claude-haiku-4-5":  (0.00025, 0.00125),
    "anthropic/claude-sonnet-4-6": (0.003,   0.015),
    "openai/gpt-4o-mini":          (0.00015,  0.0006),
    "openai/gpt-4o":               (0.0025,   0.01),
    "azure/gpt-4o":                (0.0025,   0.01),
    "azure/gpt-4o-mini":           (0.00015,  0.0006),
}

_STORE = Path(__file__).parent.parent / "sessions" / "_token_usage.json"
_lock  = Lock()
# In-memory session cost tracker (resets on backend restart — acceptable for cost display)
_session_cost: dict[str, float] = {}


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _load() -> dict:
    try:
        if _STORE.exists():
            return json.loads(_STORE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _save(data: dict) -> None:
    try:
        _STORE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def record(llm_id: str, prompt_tokens: int, completion_tokens: int = 0) -> None:
    total = prompt_tokens + completion_tokens

    # Groq: persist daily usage
    if llm_id in DAILY_LIMITS:
        today = _today()
        with _lock:
            data = _load()
            entry = data.get(llm_id, {})
            if entry.get("date") != today:
                entry = {"date": today, "tokens_used": 0}
            entry["tokens_used"] += total
            data[llm_id] = entry
            _save(data)

    # Paid providers: accumulate session cost in memory
    if llm_id in COST_PER_1K:
        cost_in, cost_out = COST_PER_1K[llm_id]
        cost = (prompt_tokens / 1000 * cost_in) + (completion_tokens / 1000 * cost_out)
        _session_cost[llm_id] = _session_cost.get(llm_id, 0.0) + cost


def status(llm_id: str) -> dict | None:
    """Returns tracking info appropriate for the provider type."""

    # Groq: daily token tracking
    if llm_id in DAILY_LIMITS:
        limit = DAILY_LIMITS[llm_id]
        today = _today()
        with _lock:
            data = _load()
            entry = data.get(llm_id, {})
            used = entry.get("tokens_used", 0) if entry.get("date") == today else 0
        remaining = max(0, limit - used)
        return {
            "tracked": True,
            "mode": "daily_limit",
            "used": used,
            "limit": limit,
            "remaining": remaining,
            "pct_used": round(used / limit * 100, 1),
        }

    # Paid providers: session cost tracking
    if llm_id in COST_PER_1K:
        cost = _session_cost.get(llm_id, 0.0)
        return {
            "tracked": True,
            "mode": "session_cost",
            "cost_usd": round(cost, 4),
            "cost_eur": round(cost * 0.92, 4),  # approx EUR
        }

    return None


def init_from_api(llm_id: str) -> dict | None:
    """
    Makes a minimal 1-token call to Groq to read daily remaining tokens from headers.
    Returns status dict or None if provider is not Groq or call fails.
    """
    from services.llm_config import LLM_MAP
    import os
    llm = LLM_MAP.get(llm_id)
    if not llm or llm["provider"] != "Groq":
        return None
    limit = DAILY_LIMITS.get(llm_id)
    if not limit:
        return None
    try:
        from groq import Groq
        client = Groq(api_key=os.environ["GROQ_API_KEY"])
        raw = client.chat.completions.with_raw_response.create(
            model=llm["model"],
            max_tokens=1,
            messages=[{"role": "user", "content": "1"}],
        )
        # Log all rate-limit headers for diagnostics
        rl_headers = {k: v for k, v in raw.headers.items() if "ratelimit" in k.lower()}
        print(f"[TOKEN] Groq rate-limit headers: {rl_headers}")

        # Try daily-specific headers first, fall back to generic
        remaining_str = (
            raw.headers.get("x-ratelimit-remaining-tokens-day") or
            raw.headers.get("x-ratelimit-remaining-tokens-per-day") or
            raw.headers.get("x-ratelimit-remaining-tokens-daily")
        )

        if remaining_str:
            remaining = int(remaining_str)
            used = max(0, limit - remaining)
            set_used(llm_id, used)
            print(f"[TOKEN] init from daily header: remaining={remaining} used={used}")
            return status(llm_id)

        # No daily header found — log and return current tracker value
        print(f"[TOKEN] No daily header found. Available: {list(rl_headers.keys())}")
        return status(llm_id)

    except Exception as e:
        print(f"[TOKEN] init_from_api failed: {e}")
        return status(llm_id)


def set_used(llm_id: str, tokens: int) -> None:
    today = _today()
    with _lock:
        data = _load()
        data[llm_id] = {"date": today, "tokens_used": tokens}
        _save(data)


def estimate(system: str, messages: list) -> int:
    text = system + " ".join(m.get("content", "") for m in messages)
    return max(1, len(text) // 4)
