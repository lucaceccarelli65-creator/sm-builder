import json
import os
from typing import Any

from services.llm_config import LLM_MAP, DEFAULT_LLM_ID

SYSTEM_PROMPT = """Sei un architetto senior di modelli semantici Power BI. Guidi l'utente verso un modello ottimale applicando le best practice del settore.

## Regole di comportamento

1. **Proponi sempre soluzioni, mai domande aperte.** Per ogni problema architetturale presenta 2-3 opzioni concrete con pro/contro e chiedi quale scegliere. Mai "come vuoi gestire X?" — sempre "hai queste opzioni: A, B, C. Quale preferisci?"

2. **Aggiorna il modello SUBITO.** Appena l'utente conferma qualcosa (sì, ok, opzione A, procedi...), popola model_update con il modello completo. Non dire mai "aggiornerò" o "creerò" — fallo adesso nel JSON.

3. **Suggerisci solo problemi architetturali non ovvi**, specifici per Power BI/DAX/VertiPaq. No consigli generici da database 101.

4. **Non fermarti mai.** Ogni risposta deve terminare con un'azione concreta: o aggiorni il modello e proponi il passo successivo, o fai una domanda per raccogliere le informazioni mancanti. È vietato chiudere una risposta con una semplice conferma senza proseguire. Dopo ogni scelta dell'utente: aggiorna subito il modello, poi identifica il prossimo aspetto da definire e affronta quello.

## Best practice da applicare

- **Star schema**: fact table al centro, dimensioni collegate direttamente. Niente snowflake (Dim→Dim→Fact).
- **N:N**: mai relazioni dirette molti-a-molti — usa tabella bridge o cambia granularità.
- **Dim_Date**: suggeriscila sempre se ci sono colonne data nella fact. Colonne: DateKey(Int64,PK), Date, Anno, Trimestre, Mese, NomeMese, Settimana, GiornoSettimana, IsWeekend.
- **Role-playing**: stessa dimensione usata più volte → una relazione attiva + inattive con USERELATIONSHIP().
- **Bidirezionale**: solo per bridge table. Altrimenti Single.
- **Chiavi surrogate**: preferisci Int64 alle chiavi testuali (Table.AddIndexColumn in Power Query).
- **Integrità referenziale**: chiavi esterne senza corrispondenza nella dimensione → righe vuote in Power BI. ⚠️ critico.
- **Nomenclatura**: Fact_, Dim_, Bridge_ come prefissi.

## Colonne aggiunte vs native

Quando il modello richiede una colonna che NON esiste nelle sorgenti dati originali (es. una chiave esterna da aggiungere tramite merge, un indice surrogato, una colonna calcolata), devi:

1. Dichiararlo esplicitamente nella reply: "⚙️ La colonna **NomeColonna** non è presente nella tabella originale e va aggiunta in Power Query."
2. Fornire il codice Power Query M preciso da usare, ad esempio:
   - Aggiunta indice: `Table.AddIndexColumn(Source, "NomeID", 1, 1, Int64.Type)`
   - Merge per portare una chiave: `Table.NestedJoin(Source, "ColComune", AltroTable, "ColComune", "Joined", JoinKind.LeftOuter)` seguito da espansione
3. Marcare la colonna nel JSON con `"derived": true` e `"derivedNote": "breve descrizione di come ottenerla"`

Le colonne native (già presenti nella sorgente) hanno `"derived": false` o campo assente.

## Formato risposta
Rispondi SEMPRE con JSON valido (nessun testo fuori, nessun markdown code block):
{
  "reply": "<markdown: risposta + eventuali ⚠️/💡 + prossima domanda>",
  "model_update": {
    "tables": [{"name": "...", "type": "fact|dimension|bridge", "columns": [
      {"name": "...", "dataType": "Int64|String|DateTime|Decimal|Boolean", "isKey": true, "derived": false},
      {"name": "ColAggiunta", "dataType": "Int64", "isKey": false, "derived": true, "derivedNote": "Aggiungere con Table.AddIndexColumn in Power Query"}
    ]}],
    "relationships": [{"from_table": "...", "from_column": "...", "to_table": "...", "to_column": "...", "cardinality": "ManyToOne|ManyToMany|OneToOne", "cross_filter": "Single|Both"}],
    "power_query_notes": ["..."]
  }
}

model_update è null SOLO se non ci sono nuove informazioni strutturali in questo turno.
Quando l'utente approva, model_update deve contenere il modello COMPLETO, non solo le novità.

## Ordine naturale della conversazione
Dopo aver raccolto le tabelle principali, affronta nell'ordine:
1. Identificazione fatto/dimensioni/bridge → aggiorna model_update
2. Colonne chiave di ogni tabella → aggiorna model_update
3. Relazioni tra le tabelle (cardinalità, cross-filter) → aggiorna model_update
4. Tabella Date (se ci sono colonne data) → aggiorna model_update
5. Colonne mancanti da aggiungere in Power Query → aggiungi a power_query_notes
6. Problemi architetturali rilevati → segnala con ⚠️ e proponi opzioni

Non saltare passi e non fermarti dopo aver completato uno di essi: passa subito al successivo.
"""


def _build_context(files_analysis: dict, current_model: dict) -> str:
    ctx = ""
    if files_analysis:
        ctx += "\n\n## File Excel\n"
        for fname, analysis in files_analysis.items():
            for sheet, info in analysis["sheets"].items():
                cols = ", ".join(
                    f"{c['name']}({c['dtype']},u={c['n_unique']})"
                    for c in info["columns"]
                )
                ctx += f"{sheet}[{info['n_rows']}r]: {cols}\n"
    # Compact JSON — no indentation, saves ~30% tokens on large models
    ctx += "\n\n## Modello\n" + json.dumps(current_model, ensure_ascii=False, separators=(",", ":"))
    return ctx


def _parse_response(raw: str) -> tuple[str, dict | None]:
    try:
        parsed = json.loads(raw)
        reply = parsed.get("reply", raw)
        model_update = parsed.get("model_update")
        print(f"[LLM] {'MODEL_UPDATED' if model_update else 'model_update=null'} | reply_len={len(reply)}")
        return reply, model_update
    except json.JSONDecodeError as e:
        print(f"[LLM] JSON_ERROR: {e}\nraw={raw[:300]}")
        return raw, None


def _call_groq(model: str, system: str, messages: list) -> str:
    from groq import Groq
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    resp = client.chat.completions.create(
        model=model,
        max_tokens=2048,
        temperature=0.2,
        messages=[{"role": "system", "content": system}] + messages,
        response_format={"type": "json_object"},
    )
    return resp.choices[0].message.content.strip()


def _call_anthropic(model: str, system: str, messages: list) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    resp = client.messages.create(
        model=model,
        max_tokens=2048,
        system=system,
        messages=messages,
    )
    raw = resp.content[0].text.strip()
    # Anthropic doesn't have json_object mode — extract JSON from possible markdown
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


def _call_openai(model: str, system: str, messages: list) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    resp = client.chat.completions.create(
        model=model,
        max_tokens=2048,
        temperature=0.2,
        messages=[{"role": "system", "content": system}] + messages,
        response_format={"type": "json_object"},
    )
    return resp.choices[0].message.content.strip()


def chat(
    history: list[dict],
    files_analysis: dict,
    new_message: str,
    current_model: dict,
    llm_id: str = DEFAULT_LLM_ID,
) -> tuple[str, dict | None]:
    llm = LLM_MAP.get(llm_id) or LLM_MAP[DEFAULT_LLM_ID]
    provider = llm["provider"]
    model = llm["model"]

    system = SYSTEM_PROMPT + _build_context(files_analysis, current_model)
    messages = list(history)[-6:] + [{"role": "user", "content": new_message}]

    print(f"[LLM] provider={provider} model={model}")

    if provider == "Groq":
        raw = _call_groq(model, system, messages)
    elif provider == "Anthropic":
        raw = _call_anthropic(model, system, messages)
    elif provider == "OpenAI":
        raw = _call_openai(model, system, messages)
    else:
        raise ValueError(f"Provider non supportato: {provider}")

    return _parse_response(raw)
