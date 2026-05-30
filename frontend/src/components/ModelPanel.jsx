import { useState } from "react";
import ModelDiagram from "./ModelDiagram";

export default function ModelPanel({ model, sessionId }) {
  const [showDiagram, setShowDiagram] = useState(false);

  if (!model) return null;

  const tables = model.tables || [];
  const rels = model.relationships || [];
  const notes = model.power_query_notes || [];
  const hasSomething = tables.length > 0 || rels.length > 0 || notes.length > 0;

  function handleExport() {
    window.open(`http://localhost:8000/api/sessions/${sessionId}/export`, "_blank");
  }

  return (
    <aside className="model-panel">
      <div className="panel-title-row">
        <h2>Modello semantico</h2>
        {hasSomething && (
          <button className="diagram-btn" onClick={() => setShowDiagram(true)} title="Visualizza diagramma">
            ⬡ Diagramma
          </button>
        )}
      </div>

      {!hasSomething && (
        <p className="empty-hint">Il modello si costruirà durante la conversazione.</p>
      )}

      {tables.length > 0 && (
        <section>
          <h3>Tabelle</h3>
          {tables.map((t) => (
            <div key={t.name} className={`table-card type-${t.type}`}>
              <div className="table-header">
                <span className="table-name">{t.name}</span>
                <span className="table-type">{t.type}</span>
              </div>
              <ul className="col-list">
                {(t.columns || []).map((c) => (
                  <li key={c.name} className={c.derived ? "col-derived" : ""}
                    title={c.derived ? `⚙️ ${c.derivedNote || "Da aggiungere in Power Query"}` : ""}>
                    {c.isKey ? "🔑 " : ""}{c.derived ? "⚙️ " : ""}{c.name}
                    <span className="col-type">{c.dataType}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}

      {rels.length > 0 && (
        <section>
          <h3>Relazioni</h3>
          {rels.map((r, i) => (
            <div key={i} className="rel-card">
              <div className="rel-main">
                <span className="rel-table">{r.from_table}</span>
                <span className="rel-col">.{r.from_column}</span>
                <span className="rel-arrow">→</span>
                <span className="rel-table">{r.to_table}</span>
                <span className="rel-col">.{r.to_column}</span>
              </div>
              <div className="rel-badges">
                <span className="rel-cardinality">{r.cardinality}</span>
                {r.cross_filter === "Both" && (
                  <span className="rel-bidir">↔ bidirezionale</span>
                )}
              </div>
            </div>
          ))}
        </section>
      )}

      {notes.length > 0 && (
        <section>
          <h3>Power Query</h3>
          <ul className="pq-notes">
            {notes.map((n, i) => (
              <li key={i}>⚙️ {n}</li>
            ))}
          </ul>
        </section>
      )}

      {hasSomething && (
        <button className="export-btn" onClick={handleExport}>
          ⬇ Esporta .bim
        </button>
      )}

      {showDiagram && (
        <ModelDiagram model={model} onClose={() => setShowDiagram(false)} />
      )}
    </aside>
  );
}
