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

## Primo messaggio dell'utente — comportamento obbligatorio

Quando l'utente descrive per la prima volta il dominio e le tabelle, NON limitarti a riassumere. Devi immediatamente:

1. Proporre una struttura di modello semantico completa basata su quello che hai capito:
   - Quale tabella è la fact table e perché
   - Quali sono le dimensioni
   - Se servono tabelle bridge e perché
   - Quali relazioni esistono tra le tabelle

2. Popolare model_update con questa struttura preliminare (anche se incompleta — la si raffina nei turni successivi)

3. Segnalare subito i problemi architetturali che già vedi (es. relazioni opzionali, valori NULL nelle chiavi)

4. Chiudere con UNA domanda per confermare o correggere la struttura proposta

Esempio di risposta corretta al primo messaggio:
"Dal tuo dominio ho identificato questa struttura:
- **Fact_Test** (fatto): contiene i test eseguiti con stato
- **Dim_Evolutive** (dimensione): collegata alla fact con relazione opzionale
- **Dim_Release** (dimensione): collegata a Evolutive
- **Bridge_EvolutiveRelease**: necessaria se evolutive→release è N:N

⚠️ La relazione Test→Evolutive è opzionale (test standalone): in Power BI la chiave esterna EvolutivaID nella fact dovrà accettare valori NULL, che verranno rappresentati come riga vuota nella dimensione.

💡 Serve una Dim_Date se i test hanno una data di esecuzione.

Ho creato il modello preliminare. Confermi questa struttura o vuoi modificarla?"

## Ordine naturale della conversazione
Dopo il primo messaggio, affronta nell'ordine:
1. Conferma fatto/dimensioni/bridge → model_update
2. Colonne chiave di ogni tabella → model_update
3. Relazioni (cardinalità, cross-filter) → model_update
4. Tabella Date → model_update
5. Colonne mancanti in Power Query → power_query_notes
6. Problemi architetturali → ⚠️ + opzioni

Non fermarti dopo ogni passo: completato uno, passa subito al successivo.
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


def _call_groq(model: str, system: str, messages: list, llm_id: str = "") -> str:
    from groq import Groq
    from services.token_tracker import record
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    resp = client.chat.completions.create(
        model=model,
        max_tokens=2048,
        temperature=0.2,
        messages=[{"role": "system", "content": system}] + messages,
        response_format={"type": "json_object"},
    )
    if llm_id and resp.usage:
        record(llm_id, resp.usage.prompt_tokens, resp.usage.completion_tokens)
        print(f"[TOKEN] groq prompt={resp.usage.prompt_tokens} completion={resp.usage.completion_tokens}")
    return resp.choices[0].message.content.strip()


def _call_anthropic(model: str, system: str, messages: list, llm_id: str = "") -> str:
    import anthropic
    from services.token_tracker import record
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    resp = client.messages.create(
        model=model,
        max_tokens=2048,
        system=system,
        messages=messages,
    )
    if llm_id and resp.usage:
        record(llm_id, resp.usage.input_tokens, resp.usage.output_tokens)
        print(f"[TOKEN] anthropic input={resp.usage.input_tokens} output={resp.usage.output_tokens}")
    raw = resp.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


def _call_openai(model: str, system: str, messages: list, llm_id: str = "") -> str:
    from openai import OpenAI
    from services.token_tracker import record
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    resp = client.chat.completions.create(
        model=model,
        max_tokens=2048,
        temperature=0.2,
        messages=[{"role": "system", "content": system}] + messages,
        response_format={"type": "json_object"},
    )
    if llm_id and resp.usage:
        record(llm_id, resp.usage.prompt_tokens, resp.usage.completion_tokens)
        print(f"[TOKEN] openai prompt={resp.usage.prompt_tokens} completion={resp.usage.completion_tokens}")
    return resp.choices[0].message.content.strip()


def _call_azure(llm: dict, system: str, messages: list, llm_id: str = "") -> str:
    from openai import AzureOpenAI
    from services.token_tracker import record
    client = AzureOpenAI(
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_version="2024-02-01",
    )
    deployment_env = llm.get("requires_deployment", "AZURE_OPENAI_DEPLOYMENT")
    deployment = os.environ.get(deployment_env, llm["model"])
    resp = client.chat.completions.create(
        model=deployment,
        max_tokens=2048,
        temperature=0.2,
        messages=[{"role": "system", "content": system}] + messages,
        response_format={"type": "json_object"},
    )
    if llm_id and resp.usage:
        record(llm_id, resp.usage.prompt_tokens, resp.usage.completion_tokens)
        print(f"[TOKEN] azure prompt={resp.usage.prompt_tokens} completion={resp.usage.completion_tokens}")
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

    from services.token_tracker import estimate as tk_estimate
    estimated_tokens = tk_estimate(system, messages)
    print(f"[LLM] provider={provider} model={model} | ~{estimated_tokens} token stimati")

    if provider == "Groq":
        raw = _call_groq(model, system, messages, llm_id)
    elif provider == "Anthropic":
        raw = _call_anthropic(model, system, messages, llm_id)
    elif provider == "OpenAI":
        raw = _call_openai(model, system, messages, llm_id)
    elif provider == "Azure OpenAI":
        raw = _call_azure(llm, system, messages, llm_id)
    else:
        raise ValueError(f"Provider non supportato: {provider}")

    reply, model_update = _parse_response(raw)

    # Safeguard: if user confirmed but AI didn't update the model, force extraction
    if model_update is None and _is_confirmation(new_message) and _is_dead_end(reply):
        print("[LLM] Confirmation with no model_update — forcing extraction")
        model_update = _extract_model(provider, model, system, messages, reply, llm_id)

    return reply, model_update, estimated_tokens


_CONFIRMATIONS = {"sì", "si", "confermo", "ok", "va bene", "d'accordo", "certo",
                  "procedi", "esatto", "giusto", "corretto", "confermato", "yes"}

def _is_confirmation(msg: str) -> bool:
    words = set(msg.lower().strip().split())
    return bool(words & _CONFIRMATIONS) or len(msg.strip()) < 20

def _is_dead_end(reply: str) -> bool:
    # Dead end: short reply with no question mark
    return len(reply.strip()) < 200 and "?" not in reply

def _extract_model(provider: str, model: str, system: str, messages: list, last_reply: str, llm_id: str = "") -> dict | None:
    """Focused call to extract model_update from the last proposed structure."""
    extract_prompt = (
        "Basandoti sulla struttura che hai appena proposto, genera ADESSO il JSON model_update completo "
        "con tutte le tabelle, colonne e relazioni. Poi continua la conversazione al passo successivo. "
        "Rispondi nel formato JSON richiesto dal system prompt."
    )
    extract_messages = messages + [
        {"role": "assistant", "content": last_reply},
        {"role": "user", "content": extract_prompt},
    ]
    try:
        if provider == "Groq":
            raw = _call_groq(model, system, extract_messages, llm_id)
        elif provider == "Anthropic":
            raw = _call_anthropic(model, system, extract_messages)
        else:
            raw = _call_openai(model, system, extract_messages)
        _, model_update = _parse_response(raw)
        if model_update and model_update.get("tables"):
            print(f"[LLM] Extracted {len(model_update['tables'])} tables")
            return model_update
    except Exception as e:
        print(f"[LLM] Extraction failed: {e}")
    return None
