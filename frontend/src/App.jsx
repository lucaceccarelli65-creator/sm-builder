import { useEffect, useState } from "react";
import Chat from "./components/Chat";
import FileUpload from "./components/FileUpload";
import ModelPanel from "./components/ModelPanel";
import SessionPicker from "./components/SessionPicker";
import { createSession, getSession, listSessions } from "./api";
import "./App.css";

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [sessions, setSessions] = useState(null); // null = loading
  const [initialHistory, setInitialHistory] = useState([]);
  const [model, setModel] = useState({
    tables: [],
    relationships: [],
    power_query_notes: [],
  });

  useEffect(() => {
    listSessions().then(setSessions);
  }, []);

  async function handleCreate() {
    const id = await createSession();
    setInitialHistory([]);
    setModel({ tables: [], relationships: [], power_query_notes: [] });
    setSessionId(id);
  }

  async function handleSelect(id) {
    const data = await getSession(id);
    setInitialHistory(data.history || []);
    setModel(data.model || { tables: [], relationships: [], power_query_notes: [] });
    setSessionId(id);
  }

  function handleDeleted(id) {
    setSessions((prev) => prev.filter((s) => s.id !== id));
  }

  // Loading
  if (sessions === null) {
    return <div className="loading-screen">Caricamento…</div>;
  }

  // Session picker
  if (!sessionId) {
    return (
      <SessionPicker
        sessions={sessions}
        onSelect={handleSelect}
        onCreate={handleCreate}
        onDeleted={handleDeleted}
      />
    );
  }

  // App principale
  return (
    <div className="app">
      <header className="app-header">
        <h1>SM Builder</h1>
        <FileUpload sessionId={sessionId} onUploaded={() => {}} />
        <button className="back-btn" onClick={() => { setSessionId(null); listSessions().then(setSessions); }}>
          ← Sessioni
        </button>
      </header>

      <main className="app-body">
        <Chat sessionId={sessionId} initialHistory={initialHistory} onModelUpdate={setModel} />
        <ModelPanel model={model} sessionId={sessionId} />
      </main>
    </div>
  );
}

export default App;
