import { useState } from "react";
import { deleteSession } from "../api";

export default function SessionPicker({ sessions, onSelect, onCreate, onDeleted }) {
  sessions = sessions.filter((s) => s.n_messages > 0);
  const [loading, setLoading] = useState(false);

  async function handleNew() {
    setLoading(true);
    await onCreate();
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

  return (
    <div className="session-picker">
      <div className="picker-box">
        <h1>SM Builder</h1>
        <p className="picker-subtitle">Seleziona una sessione esistente o iniziane una nuova.</p>

        <button className="new-session-btn" onClick={handleNew} disabled={loading}>
          {loading ? "Creazione…" : "+ Nuova sessione"}
        </button>

        {sessions.length > 0 && (
          <>
            <h2>Sessioni recenti</h2>
            <ul className="session-list">
              {sessions.map((s) => (
                <li key={s.id} className="session-item" onClick={() => onSelect(s.id)}>
                  <div className="session-info">
                    <span className="session-title">{s.title}</span>
                    <span className="session-meta">
                      {fmt(s.updated_at)} &nbsp;·&nbsp;
                      {s.n_messages} messaggi &nbsp;·&nbsp;
                      {s.n_tables} tabelle
                      {s.files.length > 0 && ` · ${s.files.join(", ")}`}
                    </span>
                  </div>
                  <button
                    className="delete-btn"
                    onClick={(e) => handleDelete(e, s.id)}
                    title="Elimina sessione"
                  >
                    🗑
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </div>
  );
}
