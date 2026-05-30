"""
Catalogo degli LLM disponibili con metadati e costo stimato per sessione.
Costo per sessione = stima su ~2.000 token input + ~600 token output per messaggio, ~15 msg/sessione.
"""

LLM_CATALOG = [
    {
        "id": "groq/llama-3.3-70b-versatile",
        "provider": "Groq",
        "model": "llama-3.3-70b-versatile",
        "label": "Llama 3.3 70B",
        "quality": 3,          # 1-5
        "speed": 5,
        "cost_per_session": 0.0,
        "cost_label": "Gratuito",
        "cost_detail": "100.000 token/giorno — limite condiviso tra sessioni",
        "note": "Ottimo rapporto qualità/costo. Limite giornaliero può esaurirsi.",
        "requires_key": "GROQ_API_KEY",
    },
    {
        "id": "groq/llama-3.1-8b-instant",
        "provider": "Groq",
        "model": "llama-3.1-8b-instant",
        "label": "Llama 3.1 8B Instant",
        "quality": 2,
        "speed": 5,
        "cost_per_session": 0.0,
        "cost_label": "Gratuito",
        "cost_detail": "Limite più alto dell'8b ma contesto max 6.000 token/min",
        "note": "Più veloce ma qualità inferiore. Adatto per sessioni brevi.",
        "requires_key": "GROQ_API_KEY",
    },
    {
        "id": "anthropic/claude-haiku-4-5",
        "provider": "Anthropic",
        "model": "claude-haiku-4-5-20251001",
        "label": "Claude Haiku 4.5",
        "quality": 4,
        "speed": 5,
        "cost_per_session": 0.02,
        "cost_label": "~€0.02 / sessione",
        "cost_detail": "$0.00025/1K token input · $0.00125/1K token output",
        "note": "Rapido, economico, ottima qualità per modellazione strutturata.",
        "requires_key": "ANTHROPIC_API_KEY",
    },
    {
        "id": "anthropic/claude-sonnet-4-6",
        "provider": "Anthropic",
        "model": "claude-sonnet-4-6",
        "label": "Claude Sonnet 4.6",
        "quality": 5,
        "speed": 4,
        "cost_per_session": 0.20,
        "cost_label": "~€0.20 / sessione",
        "cost_detail": "$0.003/1K token input · $0.015/1K token output",
        "note": "Massima qualità. Raccomandato per modelli complessi.",
        "requires_key": "ANTHROPIC_API_KEY",
    },
    {
        "id": "openai/gpt-4o-mini",
        "provider": "OpenAI",
        "model": "gpt-4o-mini",
        "label": "GPT-4o Mini",
        "quality": 3,
        "speed": 5,
        "cost_per_session": 0.01,
        "cost_label": "~€0.01 / sessione",
        "cost_detail": "$0.00015/1K token input · $0.0006/1K token output",
        "note": "Economico e veloce. Buona alternativa a Llama.",
        "requires_key": "OPENAI_API_KEY",
    },
    {
        "id": "openai/gpt-4o",
        "provider": "OpenAI",
        "model": "gpt-4o",
        "label": "GPT-4o",
        "quality": 5,
        "speed": 3,
        "cost_per_session": 0.08,
        "cost_label": "~€0.08 / sessione",
        "cost_detail": "$0.0025/1K token input · $0.01/1K token output",
        "note": "Alta qualità, paragonabile a Claude Sonnet.",
        "requires_key": "OPENAI_API_KEY",
    },
]

LLM_MAP = {llm["id"]: llm for llm in LLM_CATALOG}
DEFAULT_LLM_ID = "groq/llama-3.3-70b-versatile"
