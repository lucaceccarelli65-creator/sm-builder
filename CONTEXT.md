# SM Builder — Contesto del progetto

## Scopo
Web application che guida l'utente nella costruzione di un **modello semantico Power BI** (formato `.bim`) attraverso una conversazione interattiva con un AI, con supporto al caricamento di file Excel come sorgente dati.

## Stack tecnologico
| Layer | Tecnologia |
|---|---|
| Backend | Python 3.11 + FastAPI + Uvicorn |
| Frontend | React 18 + Vite |
| LLM | Groq API — modello `llama-3.3-70b-versatile` |
| Excel parsing | pandas + openpyxl |
| Output | File `.bim` (JSON — formato tabulare Power BI) |
| Persistenza | File JSON locali (`backend/sessions/`) |

## Architettura

```
sm-builder/
├── backend/
│   ├── main.py                    # FastAPI — endpoint REST
│   ├── .env                       # GROQ_API_KEY (non versionato)
│   ├── requirements.txt
│   ├── sessions/                  # Sessioni salvate su disco (non versionate)
│   ├── models/
│   │   └── schema.py              # Modelli Pydantic
│   └── services/
│       ├── claude_service.py      # Chiamate LLM (Groq) + system prompt
│       ├── excel_analyzer.py      # Lettura schema + dati Excel
│       ├── session_manager.py     # CRUD sessioni su file JSON
│       └── bim_generator.py       # Generazione file .bim
├── frontend/
│   └── src/
│       ├── App.jsx                # Root — gestione sessioni
│       ├── App.css
│       ├── api.js                 # Chiamate REST al backend
│       └── components/
│           ├── Chat.jsx           # Interfaccia conversazionale
│           ├── FileUpload.jsx     # Upload file Excel
│           ├── ModelPanel.jsx     # Pannello modello + esporta .bim
│           ├── ModelDiagram.jsx   # Popup diagramma SVG interattivo
│           └── SessionPicker.jsx  # Schermata selezione/ripresa sessione
└── start.ps1                      # Avvio backend + frontend
```

## Endpoint API
| Metodo | Path | Descrizione |
|---|---|---|
| GET | `/api/sessions` | Lista sessioni salvate |
| POST | `/api/sessions` | Crea nuova sessione |
| GET | `/api/sessions/{id}` | Dettaglio sessione (storia + modello) |
| DELETE | `/api/sessions/{id}` | Elimina sessione |
| POST | `/api/sessions/{id}/files` | Carica file Excel |
| POST | `/api/sessions/{id}/chat` | Invia messaggio, riceve risposta AI + model_update |
| GET | `/api/sessions/{id}/model` | Modello semantico corrente |
| GET | `/api/sessions/{id}/export` | Download file `.bim` |

## Flusso conversazionale (LLM)
1. L'utente descrive le tabelle del suo dominio
2. L'AI identifica fatto/dimensioni/bridge, propone 2-3 opzioni concrete per ogni scelta architetturale
3. L'utente sceglie tra le opzioni proposte
4. Il modello semantico JSON viene aggiornato ad ogni turno confermato
5. L'AI segnala proattivamente problemi architetturali (N:N, snowflake, role-playing dimensions, ecc.)
6. Al termine si esporta il file `.bim` importabile in Power BI via Tabular Editor

## Comportamento LLM — regole principali
- **Propone sempre soluzioni concrete**, mai domande aperte
- Aggiorna `model_update` immediatamente quando l'utente conferma (non dice "lo farò")
- Segnala solo problemi architetturali non ovvi, specifici per Power BI/DAX/VertiPaq
- Usa ⚠️ per problemi e 💡 per suggerimenti
- Invia solo gli ultimi 10 messaggi a Groq per ottimizzare i token (il modello corrente è sempre nel system prompt)

## Persistenza sessioni
- Ogni sessione è un file JSON in `backend/sessions/<uuid>.json`
- Contiene: storia conversazione, analisi file Excel caricati, modello semantico corrente
- Il titolo della sessione viene impostato automaticamente dal primo messaggio dell'utente
- Le sessioni sopravvivono ai riavvii del backend

## Repository GitHub
- URL: https://github.com/lucaceccarelli65-creator/sm-builder
- Branch principale: `main`
- `.env` e `backend/sessions/` sono in `.gitignore` — non vengono mai committati

### Workflow Git
```powershell
# Aprire una PowerShell dove gh/git funzionano (quella usata per gh auth login)
cd "C:\Users\186511\OneDrive\Documenti\AI\sm-builder"
git add .
git commit -m "descrizione modifica"
git push
```

## Avvio in locale
```powershell
# 1. Inserire la GROQ_API_KEY in backend/.env
# 2. Eseguire:
cd "C:\Users\186511\OneDrive\Documenti\AI\sm-builder"
.\start.ps1
# 3. Aprire http://localhost:5173
```

## Limiti noti
- Groq piano gratuito: 100.000 token/giorno con `llama-3.3-70b-versatile`
- Le sessioni sono in memoria locale — non adatto a deploy multi-utente senza un DB
- Il file `.bim` generato usa path Excel placeholder (`""`) da aggiornare in Tabular Editor

## TODO / sviluppi futuri
- Misure DAX generate automaticamente
- Gerarchie (Anno → Trimestre → Mese)
- Ruoli di sicurezza (RLS)
- Deploy su server condiviso con autenticazione
