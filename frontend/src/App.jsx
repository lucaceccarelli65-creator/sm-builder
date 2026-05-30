import { useEffect, useState } from "react";
import Chat from "./components/Chat";
import FileUpload from "./components/FileUpload";
import ModelPanel from "./components/ModelPanel";
import SessionPicker from "./components/SessionPicker";
import { createSession, getSession, listSessions, listLLMs, updateSessionLlm } from "./api";
import "./App.css";

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [sessionLlm, setSessionLlm] = useState("");
  const [sessions, setSessions] = useState(null);
  const [llms, setLlms] = useState([]);
  const [initialHistory, setInitialHistory] = useState([]);
  const [model, setModel] = useState({ tables: [], relationships: [], power_query_notes: [] });

  useEffect(() => {
    Promise.all([listSessions(), listLLMs()]).then(([s, l]) => {
      setSessions(s);
      setLlms(l);
    });
  }, []);

  async function handleCreate(llmId) {
    const id = await createSession("", llmId);
    setInitialHistory([]);
    setSessionLlm(llmId);
    setModel({ tables: [], relationships: [], power_query_notes: [] });
    setSessionId(id);
  }

  async function handleSelect(id) {
    const data = await getSession(id);
    setInitialHistory(data.history || []);
    setSessionLlm(data.llm_id || "");
    setModel(data.model || { tables: [], relationships: [], power_query_notes: [] });
    setSessionId(id);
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
  const llmBadge = currentLlm ? `${currentLlm.provider} · ${currentLlm.label}` : "";

  async function handleLlmChange(e) {
    const newId = e.target.value;
    await updateSessionLlm(sessionId, newId);
    setSessionLlm(newId);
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
        <FileUpload sessionId={sessionId} onUploaded={() => {}} />
        <button className="back-btn" onClick={handleBack}>← Sessioni</button>
      </header>

      <main className="app-body">
        <Chat sessionId={sessionId} initialHistory={initialHistory} onModelUpdate={setModel} />
        <ModelPanel model={model} sessionId={sessionId} />
      </main>
    </div>
  );
}

export default App;
