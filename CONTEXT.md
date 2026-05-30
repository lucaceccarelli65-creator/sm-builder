# SM Builder — Contesto del progetto

## Scopo
Web application che guida l'utente nella costruzione di un **modello semantico Power BI** (formato `.bim`) attraverso una conversazione interattiva con un AI, con supporto al caricamento di file Excel come sorgente dati.

## Stack tecnologico
| Layer | Tecnologia |
|---|---|
| Backend | Python 3.11 + FastAPI + Uvicorn |
| Frontend | React 18 + Vite |
| LLM | Multi-provider: Groq, Anthropic, OpenAI, Azure OpenAI |
| Excel parsing | pandas + openpyxl |
| Output | File `.bim` (JSON — formato tabulare Power BI) |
| Persistenza | File JSON locali (`backend/sessions/`) |

## Architettura

```
sm-builder/
├── backend/
│   ├── main.py                    # FastAPI — endpoint REST
│   ├── .env                       # API keys (non versionato)
│   ├── .env.example               # Template chiavi
│   ├── requirements.txt
│   ├── sessions/                  # Sessioni + tracker token (non versionati)
│   ├── models/
│   │   └── schema.py              # Modelli Pydantic
│   └── services/
│       ├── claude_service.py      # Chiamate LLM multi-provider + system prompt
│       ├── llm_config.py          # Catalogo LLM con costi e metadati
│       ├── token_tracker.py       # Tracker token/costo persistente per provider
│       ├── excel_analyzer.py      # Lettura schema + dati Excel
│       ├── session_manager.py     # CRUD sessioni su file JSON
│       └── bim_generator.py      # Generazione file .bim
├── frontend/
│   └── src/
│       ├── App.jsx                # Root — gestione sessioni e token status
│       ├── App.css
│       ├── api.js                 # Chiamate REST al backend
│       └── components/
│           ├── Chat.jsx           # Chat con conferma pre-invio e stima token
│           ├── FileUpload.jsx     # Upload file Excel
│           ├── ModelPanel.jsx     # Pannello modello + esporta .bim
│           ├── ModelDiagram.jsx   # Popup diagramma SVG interattivo
│           ├── SessionPicker.jsx  # Schermata selezione/ripresa sessione
│           └── LLMPicker.jsx      # Selezione LLM con costi e qualità
└── start.ps1                      # Avvio backend + frontend
```

## Endpoint API
| Metodo | Path | Descrizione |
|---|---|---|
| GET | `/api/llms` | Lista LLM disponibili con metadati e costi |
| GET | `/api/sessions` | Lista sessioni salvate |
| POST | `/api/sessions` | Crea nuova sessione (params: title, llm_id) |
| GET | `/api/sessions/{id}` | Dettaglio sessione (storia + modello) |
| PATCH | `/api/sessions/{id}/llm` | Cambia LLM di una sessione esistente |
| DELETE | `/api/sessions/{id}` | Elimina sessione |
| POST | `/api/sessions/{id}/files` | Carica file Excel |
| POST | `/api/sessions/{id}/chat` | Invia messaggio, riceve risposta AI + token_status |
| GET | `/api/sessions/{id}/model` | Modello semantico corrente |
| GET | `/api/sessions/{id}/export` | Download file `.bim` |
| GET | `/api/token-status/{llm_id}` | Token/costo corrente per provider |
| POST | `/api/token-init/{llm_id}` | Init tracker Groq con chiamata minima (legge header daily) |

## Provider LLM supportati
| Provider | Modelli | Tipo costo |
|---|---|---|
| Groq | llama-3.3-70b-versatile, llama-3.1-8b-instant | Gratuito (100k token/giorno) |
| Anthropic | claude-haiku-4-5, claude-sonnet-4-6 | Pay-per-use (~€0.02-0.20/sessione) |
| OpenAI | gpt-4o-mini, gpt-4o | Pay-per-use (~€0.01-0.08/sessione) |
| Azure OpenAI | gpt-4o, gpt-4o-mini | Pay-per-use (stesso pricing OpenAI) |

## Gestione token e costi
- **Groq**: tracker persistente su `sessions/_token_usage.json`, calibrato automaticamente dopo ogni errore 429 (imposta used=limit). Sotto 800 token rimanenti il pulsante Invia viene disabilitato.
- **Anthropic/OpenAI/Azure**: tracker costo sessione in memoria, mostra `~€X.XXXX` nell'header.
- **Stima pre-invio**: prima di ogni chiamata viene mostrata la stima token (e costo per provider pay-per-use) con pulsanti Conferma/Annulla.
- **Inizializzazione Groq**: all'apertura di sessione viene fatta una chiamata minima per leggere gli header daily di Groq.

## Flusso conversazionale (LLM)
1. L'utente descrive le tabelle del suo dominio
2. L'AI propone subito una struttura preliminare (fatto/dimensioni/bridge) con model_update
3. Per ogni scelta architetturale propone 2-3 opzioni concrete con pro/contro
4. L'utente sceglie — il modello viene aggiornato immediatamente
5. L'AI segnala proattivamente problemi (N:N, snowflake, role-playing, integrità referenziale)
6. Le colonne non native sono marcate come `derived: true` con istruzioni Power Query
7. Al termine si esporta il file `.bim` importabile via Tabular Editor

## Comportamento LLM — regole principali
- Propone sempre soluzioni concrete, mai domande aperte
- Aggiorna `model_update` immediatamente dopo ogni conferma
- Safeguard backend: se l'AI risponde con conferma breve senza model_update, viene fatta una seconda chiamata per estrarre il modello
- Invia solo gli ultimi 6 messaggi per ottimizzare i token
- Contesto Excel compatto (no esempi, no nulli) per ridurre token

## Persistenza sessioni
- Ogni sessione è un file JSON in `backend/sessions/<uuid>.json`
- Contiene: storia conversazione, analisi file Excel, modello semantico, llm_id scelto
- Il titolo viene impostato automaticamente dal primo messaggio dell'utente
- Le sessioni sopravvivono ai riavvii del backend

## Repository GitHub
- URL: https://github.com/lucaceccarelli65-creator/sm-builder
- Branch principale: `main`
- `.env` e `backend/sessions/` sono in `.gitignore`

### Workflow Git
```powershell
cd "C:\Users\186511\OneDrive\Documenti\AI\sm-builder"
git add .
git commit -m "descrizione modifica"
git push
```

## Avvio in locale
```powershell
# 1. Configurare backend/.env con le API key dei provider scelti
# 2. Eseguire:
cd "C:\Users\186511\OneDrive\Documenti\AI\sm-builder"
.\start.ps1
# 3. Aprire http://localhost:5173
```

## Chiavi API richieste (solo per i provider scelti)
```
GROQ_API_KEY=...
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://...openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_DEPLOYMENT_MINI=gpt-4o-mini
```

## Limiti noti
- Groq piano gratuito: 100.000 token/giorno condivisi tra sessioni (reset mezzanotte UTC)
- Il tracker token Groq è persistente su file ma viene calibrato solo dopo errori 429
- Le sessioni sono locali — non adatto a deploy multi-utente senza un DB
- Il file `.bim` generato usa path Excel placeholder da aggiornare in Tabular Editor

## TODO / sviluppi futuri
- Misure DAX generate automaticamente
- Gerarchie (Anno → Trimestre → Mese)
- Ruoli di sicurezza (RLS)
- Deploy su server condiviso con autenticazione
