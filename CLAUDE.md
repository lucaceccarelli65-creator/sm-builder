# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project: SM Builder

Web application that guides users through building a Power BI semantic model (`.bim` format) via AI-assisted conversation. Users describe their data domain; the AI proposes star-schema structures, identifies relationships, flags architectural issues, and generates the `.bim` file.

## Commands

### Start everything
```powershell
.\start.ps1   # opens two PowerShell windows: backend on :8000, frontend on :5173
```

### Backend only
```powershell
cd backend
python -m uvicorn main:app --port 8000
```

### Frontend only
```powershell
cd frontend
npm run dev
```

### Install dependencies
```powershell
cd backend; pip install -r requirements.txt
cd frontend; npm install
```

## Architecture

**Backend** (`backend/`) — FastAPI, Python 3.11, no database.

- `main.py` — all REST endpoints. Sessions, chat, file upload, export, token status.
- `services/claude_service.py` — LLM dispatch (Groq/Anthropic/OpenAI/Azure). Contains the system prompt. Returns `(reply, model_update, estimated_tokens)`. Has a safeguard: if the AI sends a short confirmation without `model_update`, a second focused call extracts the model.
- `services/llm_config.py` — catalog of available LLMs with pricing metadata. `LLM_CATALOG` drives the picker UI via `/api/llms`.
- `services/token_tracker.py` — persistent token/cost tracker. Groq: daily limit tracked in `sessions/_token_usage.json`, calibrated to `limit` on 429. Paid providers: in-memory session cost from actual usage.
- `services/session_manager.py` — CRUD on `sessions/<uuid>.json`. Each file contains history, files analysis, model JSON, and `llm_id`.
- `services/bim_generator.py` — converts the model JSON to `.bim` format (Power BI tabular JSON, compatibilityLevel 1550).
- `services/excel_analyzer.py` — reads Excel files and returns column schema + cardinality.

**Frontend** (`frontend/src/`) — React 18 + Vite, no state management library.

- `App.jsx` — top-level state: `sessionId`, `sessionLlm`, `tokenStatus`, `model`. Owns `initCounter()` (fetches token status on session open/LLM change).
- `components/Chat.jsx` — two-step send: pressing Enter shows a confirmation bar with token/cost estimate; clicking Confirm fires the API call. Disabled when Groq tokens < 800.
- `components/ModelPanel.jsx` — right panel showing tables/relationships/Power Query notes. Derived columns (`derived: true`) shown with yellow highlight and ⚙️ icon.
- `components/ModelDiagram.jsx` — pure SVG star-schema diagram. Fact tables centered, dimensions placed radially with collision resolution. No external diagram library.
- `components/SessionPicker.jsx` + `LLMPicker.jsx` — session selection screen shown on app open.

## Key data flow

```
User message → Chat.jsx (estimate tokens) → confirm → api.js → POST /chat
  → main.py → claude_service.chat() → LLM API
  → parse JSON reply + model_update
  → safeguard if model_update is null after confirmation
  → session_manager (persist history + model)
  → token_tracker.record()
  → ChatResponse (reply, model_state, estimated_tokens, token_status)
  → Chat.jsx updates messages + App.jsx updates model panel + token counter
```

## Session JSON structure
```json
{
  "id": "uuid",
  "title": "auto-set from first user message",
  "llm_id": "groq/llama-3.3-70b-versatile",
  "history": [{"role": "user|assistant", "content": "..."}],
  "files": {"filename.xlsx": {/* excel_analyzer output */}},
  "model": {
    "tables": [{"name": "", "type": "fact|dimension|bridge", "columns": [...]}],
    "relationships": [{"from_table": "", "from_column": "", "to_table": "", "to_column": "", "cardinality": "", "cross_filter": ""}],
    "power_query_notes": ["..."]
  }
}
```

## LLM system prompt
Located in `claude_service.py` as `SYSTEM_PROMPT`. Key rules encoded in the prompt:
- Always propose concrete options (A/B/C), never open-ended questions
- Populate `model_update` immediately on user confirmation — never say "I will update"
- On first user message: immediately propose a full preliminary structure
- Mark non-native columns with `derived: true` + Power Query M code
- Best practices enforced: star schema, no snowflake, N:N → bridge, Dim_Date if dates present

## Important constraints
- **No `--reload`** on uvicorn — it caused session loss as file changes triggered restarts
- Sessions in `backend/sessions/` are gitignored — never committed
- Groq free tier: 100k tokens/day shared across sessions, resets midnight UTC
- The `.bim` output uses placeholder Excel paths (`""`) — user must set real paths in Tabular Editor
