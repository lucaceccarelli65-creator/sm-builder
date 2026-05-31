# CLAUDE.md

Questo file fornisce contesto al modello AI (Claude Code, Claude AI, o qualsiasi altro LLM) per lavorare su questo repository.

## Progetto: SM Builder

Web application che guida l'utente nella costruzione di un **modello semantico Power BI** (formato `.bim`) attraverso una conversazione interattiva con un AI. L'utente descrive le tabelle del suo dominio; l'AI propone strutture star-schema, identifica relazioni, segnala problemi architetturali e genera il file `.bim` esportabile in Power BI via Tabular Editor.

## Avvio rapido

```powershell
# Avvia backend (:8000) e frontend (:5173) in due finestre PowerShell separate
.\start.ps1   # backend: http://localhost:8000 · app: http://localhost:5173

# Solo backend
cd backend
python -m uvicorn main:app --port 8000

# Solo frontend (disponibile su http://localhost:5173)
cd frontend
npm run dev

# Installazione dipendenze
cd backend; pip install -r requirements.txt
cd frontend; npm install
```

**IMPORTANTE: non usare `--reload`** con uvicorn — causa il riavvio del backend ad ogni modifica di file nelle `sessions/`, perdendo le sessioni in memoria.

## Architettura

### Backend (`backend/`) — FastAPI, Python 3.11, nessun database

| File | Responsabilità |
|---|---|
| `main.py` | Tutti gli endpoint REST |
| `services/claude_service.py` | Dispatch LLM + system prompt AI. Ritorna `(reply, model_update, estimated_tokens)`. Contiene un safeguard: se l'AI risponde con conferma breve senza `model_update`, viene fatta una seconda chiamata per estrarre il modello |
| `services/llm_config.py` | Catalogo LLM con metadati e prezzi. Alimenta il picker UI via `/api/llms` |
| `services/token_tracker.py` | Tracker token/costo persistente. Groq: limite giornaliero su file `sessions/_token_usage.json`, calibrato a `limit` su errore 429. Provider pay-per-use: costo sessione in memoria |
| `services/session_manager.py` | CRUD su `sessions/<uuid>.json` |
| `services/bim_generator.py` | Converte il modello JSON in formato `.bim` (Power BI tabular, compatibilityLevel 1550) |
| `services/excel_analyzer.py` | Legge file Excel e ritorna schema colonne + cardinalità |

### Frontend (`frontend/src/`) — React 18 + Vite, nessun state manager

| File | Responsabilità |
|---|---|
| `App.jsx` | Stato globale: `sessionId`, `sessionLlm`, `tokenStatus`, `model`. Gestisce `initCounter()` all'apertura/cambio sessione |
| `components/Chat.jsx` | Invio in due fasi: Invio → barra conferma con stima token/costo → Conferma → chiamata API. Disabilitato quando token Groq < 800 |
| `components/ModelPanel.jsx` | Pannello destro con tabelle/relazioni/note Power Query. Colonne derivate (`derived: true`) evidenziate in giallo con icona ⚙️ |
| `components/ModelDiagram.jsx` | Diagramma SVG puro a stella. Fact table al centro, dimensioni disposte radialmente con collision detection. Nessuna libreria esterna |
| `components/SessionPicker.jsx` | Schermata di selezione sessione con LLMPicker integrato |
| `components/LLMPicker.jsx` | Selezione LLM con stelle qualità/velocità e costo per sessione |

## Endpoint API

| Metodo | Path | Descrizione |
|---|---|---|
| GET | `/api/llms` | Catalogo LLM disponibili |
| GET | `/api/sessions` | Lista sessioni salvate |
| POST | `/api/sessions` | Crea sessione (params: `title`, `llm_id`) |
| GET | `/api/sessions/{id}` | Dettaglio sessione (storia + modello) |
| PATCH | `/api/sessions/{id}/llm` | Cambia LLM di una sessione esistente |
| DELETE | `/api/sessions/{id}` | Elimina sessione |
| POST | `/api/sessions/{id}/files` | Carica file Excel |
| POST | `/api/sessions/{id}/chat` | Invia messaggio → risposta AI + `token_status` |
| GET | `/api/sessions/{id}/export` | Download file `.bim` |
| GET | `/api/token-status/{llm_id}` | Token/costo corrente per provider |
| POST | `/api/token-init/{llm_id}` | Inizializza tracker Groq con chiamata minima |

## Provider LLM supportati

| Provider | ID | Costo |
|---|---|---|
| Groq | `groq/llama-3.3-70b-versatile` | Gratuito (100k token/giorno, reset mezzanotte UTC) |
| Groq | `groq/llama-3.1-8b-instant` | Gratuito (limite più alto, qualità inferiore — sconsigliato) |
| Anthropic | `anthropic/claude-haiku-4-5` | ~€0.02/sessione |
| Anthropic | `anthropic/claude-sonnet-4-6` | ~€0.20/sessione |
| OpenAI | `openai/gpt-4o-mini` | ~€0.01/sessione |
| OpenAI | `openai/gpt-4o` | ~€0.08/sessione |
| Azure OpenAI | `azure/gpt-4o` | ~€0.08/sessione |
| Azure OpenAI | `azure/gpt-4o-mini` | ~€0.01/sessione |

## Chiavi API (`backend/.env`)

```
GROQ_API_KEY=...
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://...openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_DEPLOYMENT_MINI=gpt-4o-mini
```

## Struttura sessione JSON

```json
{
  "id": "uuid",
  "title": "impostato automaticamente dal primo messaggio utente",
  "llm_id": "groq/llama-3.3-70b-versatile",
  "history": [{"role": "user|assistant", "content": "..."}],
  "files": {"nome.xlsx": {"sheets": {"Foglio1": {"n_rows": 100, "columns": [...]}}}},
  "model": {
    "tables": [{"name": "", "type": "fact|dimension|bridge", "columns": [
      {"name": "", "dataType": "Int64|String|DateTime|Decimal|Boolean", "isKey": true, "derived": false}
    ]}],
    "relationships": [{"from_table": "", "from_column": "", "to_table": "", "to_column": "", "cardinality": "ManyToOne|ManyToMany|OneToOne", "cross_filter": "Single|Both"}],
    "power_query_notes": ["..."]
  }
}
```

## System prompt (in `claude_service.py`)

Regole principali codificate nel prompt:
- Proporre sempre opzioni concrete (A/B/C), mai domande aperte
- Popolare `model_update` immediatamente alla conferma dell'utente
- Al primo messaggio: proporre subito una struttura completa con `model_update`
- Marcare colonne non native con `derived: true` + codice Power Query M
- Best practice applicate: star schema, no snowflake, N:N → bridge, Dim_Date se ci sono date

## Flusso dati principale

```
Utente → Chat.jsx (stima token) → conferma → api.js → POST /chat
  → main.py → claude_service.chat() → API LLM
  → parse JSON (reply + model_update)
  → safeguard se model_update è null dopo conferma
  → session_manager (persiste storia + modello)
  → token_tracker.record()
  → ChatResponse → aggiorna chat + pannello modello + counter token
```

## Repository GitHub

- URL: https://github.com/lucaceccarelli65-creator/sm-builder
- Branch: `main`
- `.env` e `backend/sessions/` sono in `.gitignore`

```powershell
# Workflow git (usare PowerShell dove gh è autenticato)
cd "C:\Users\186511\OneDrive\Documenti\AI\sm-builder"
git add .
git commit -m "descrizione"
git push
```

## Vincoli importanti

- `backend/sessions/` non viene committato — contiene dati utente e chiavi calibrate
- Il file `.bim` generato usa path Excel placeholder (`""`) da aggiornare in Tabular Editor
- Il tracker token Groq si calibra solo dopo errori 429 o chiamate di inizializzazione
- Storia LLM troncata agli ultimi 6 messaggi per contenere i token; il modello corrente è sempre nel system prompt

## TODO / sviluppi futuri

- Misure DAX generate automaticamente
- Gerarchie (Anno → Trimestre → Mese)
- Ruoli di sicurezza (RLS)
- Deploy su server condiviso con autenticazione
