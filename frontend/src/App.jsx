import { useEffect, useState } from "react";
import Chat from "./components/Chat";
import FileUpload from "./components/FileUpload";
import ModelPanel from "./components/ModelPanel";
import SessionPicker from "./components/SessionPicker";
import { createSession, getSession, listSessions, listLLMs, updateSessionLlm, getTokenStatus, initTokenStatus } from "./api";
import "./App.css";

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [sessionLlm, setSessionLlm] = useState("");
  const [sessions, setSessions] = useState(null);
  const [llms, setLlms] = useState([]);
  const [initialHistory, setInitialHistory] = useState([]);
  const [model, setModel] = useState({ tables: [], relationships: [], power_query_notes: [] });
  const [tokenStatus, setTokenStatus] = useState(null);

  useEffect(() => {
    Promise.all([listSessions(), listLLMs()]).then(([s, l]) => {
      setSessions(s);
      setLlms(l);
    });
  }, []);


  async function handleCreate(llmId) {
    const resolvedLlmId = llmId || llms[0]?.id || "";
    const id = await createSession("", resolvedLlmId);
    setInitialHistory([]);
    setSessionLlm(resolvedLlmId);
    setModel({ tables: [], relationships: [], power_query_notes: [] });
    setSessionId(id);
    initCounter(resolvedLlmId);
  }

  async function handleSelect(id) {
    const data = await getSession(id);
    setInitialHistory(data.history || []);
    const llmId = data.llm_id || llms[0]?.id || "";
    setSessionLlm(llmId);
    setModel(data.model || { tables: [], relationships: [], power_query_notes: [] });
    setSessionId(id);
    initCounter(llmId);
  }

  async function initCounter(llmId) {
    if (!llmId) return;
    const isGroq = llmId.startsWith("groq/");
    const fn = isGroq ? initTokenStatus : getTokenStatus;
    const s = await fn(llmId).catch(() => getTokenStatus(llmId).catch(() => null));
    if (s?.tracked) setTokenStatus(s);
  }

  function handleDeleted(id) {
    setSessions((prev) => prev.filter((s) => s.id !== id));
  }

  function handleBack() {
    setSessionId(null);
    listSessions().then(setSessions);
  }

  if (sessions === null) return <div className="loading-screen">Caricamento…</div>;

  if (!sessionId) {
    const defaultLlm = llms[0]?.id || "";
    return (
      <SessionPicker
        sessions={sessions}
        llms={llms}
        defaultLlmId={defaultLlm}
        onSelect={handleSelect}
        onCreate={handleCreate}
        onDeleted={handleDeleted}
      />
    );
  }

  const currentLlm = llms.find((l) => l.id === sessionLlm);
  const tokensExhausted = tokenStatus?.mode === "daily_limit" && tokenStatus?.remaining < 800;
  const llmBadge = currentLlm ? `${currentLlm.provider} · ${currentLlm.label}` : "";

  async function handleLlmChange(e) {
    const newId = e.target.value;
    await updateSessionLlm(sessionId, newId);
    setSessionLlm(newId);
    setTokenStatus(null);
    initCounter(newId);
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>SM Builder</h1>
        <select className="llm-select" value={sessionLlm} onChange={handleLlmChange} title="Cambia modello AI">
          {llms.map((l) => (
            <option key={l.id} value={l.id}>{l.provider} · {l.label} — {l.cost_label}</option>
          ))}
        </select>
        {tokenStatus?.tracked && tokenStatus.mode === "daily_limit" && (
          <span className={`token-status ${tokenStatus.pct_used > 80 ? "warn" : ""}`}>
            Token Groq: {tokenStatus.remaining.toLocaleString()} / {tokenStatus.limit.toLocaleString()} rimanenti ({tokenStatus.pct_used}% usati)
          </span>
        )}
        {tokenStatus?.tracked && tokenStatus.mode === "session_cost" && (
          <span className="token-status">
            Costo sessione: ~€{tokenStatus.cost_eur.toFixed(4)}
          </span>
        )}
        <FileUpload sessionId={sessionId} onUploaded={() => {}} />
        <button className="back-btn" onClick={handleBack}>← Sessioni</button>
      </header>

      <main className="app-body">
        <Chat sessionId={sessionId} initialHistory={initialHistory} onModelUpdate={setModel} onTokenStatus={setTokenStatus} sessionLlm={sessionLlm} disabled={tokensExhausted} />
        <ModelPanel model={model} sessionId={sessionId} />
      </main>
    </div>
  );
}

export default App;
