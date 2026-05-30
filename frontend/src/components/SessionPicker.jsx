import { useState } from "react";
import { deleteSession } from "../api";
import LLMPicker from "./LLMPicker";

export default function SessionPicker({ sessions, llms, defaultLlmId, onSelect, onCreate, onDeleted }) {
  sessions = sessions.filter((s) => s.n_messages > 0);
  const [selectedLlm, setSelectedLlm] = useState(defaultLlmId);
  const [loading, setLoading] = useState(false);

  async function handleNew() {
    setLoading(true);
    await onCreate(selectedLlm);
    setLoading(false);
  }

  async function handleDelete(e, id) {
    e.stopPropagation();
    await deleteSession(id);
    onDeleted(id);
  }

  function fmt(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    return d.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", year: "numeric" })
      + " " + d.toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
  }

  function llmLabel(id) {
    const llm = llms.find((l) => l.id === id);
    return llm ? `${llm.provider} · ${llm.label}` : id;
  }

  return (
    <div className="session-picker">
      <div className="picker-box wide">
        <h1>SM Builder</h1>
        <p className="picker-subtitle">Costruisci modelli semantici Power BI con l'aiuto dell'AI.</p>

        <div className="picker-columns">
          {/* Left: LLM selection */}
          <div className="picker-left">
            <LLMPicker llms={llms} selected={selectedLlm} onSelect={setSelectedLlm} />
            <button className="new-session-btn" onClick={handleNew} disabled={loading}>
              {loading ? "Creazione…" : "+ Nuova sessione"}
            </button>
          </div>

          {/* Right: existing sessions */}
          <div className="picker-right">
            <h2>Sessioni recenti</h2>
            {sessions.length === 0 && (
              <p className="empty-hint">Nessuna sessione precedente.</p>
            )}
            <ul className="session-list">
              {sessions.map((s) => (
                <li key={s.id} className="session-item" onClick={() => onSelect(s.id)}>
                  <div className="session-info">
                    <span className="session-title">{s.title}</span>
                    <span className="session-meta">
                      {fmt(s.updated_at)} · {s.n_messages} msg · {s.n_tables} tabelle
                    </span>
                    <span className="session-llm">{llmLabel(s.llm_id)}</span>
                  </div>
                  <button className="delete-btn" onClick={(e) => handleDelete(e, s.id)} title="Elimina">🗑</button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
