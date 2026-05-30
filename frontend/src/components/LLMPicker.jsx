function Stars({ n, max = 5 }) {
  return (
    <span className="stars">
      {Array.from({ length: max }, (_, i) => (
        <span key={i} className={i < n ? "star on" : "star off"}>★</span>
      ))}
    </span>
  );
}

export default function LLMPicker({ llms, selected, onSelect }) {
  const byProvider = llms.reduce((acc, llm) => {
    acc[llm.provider] = acc[llm.provider] || [];
    acc[llm.provider].push(llm);
    return acc;
  }, {});

  return (
    <div className="llm-picker">
      <h2>Scegli il modello AI</h2>
      <p className="llm-picker-sub">Il modello verrà usato per tutta la sessione.</p>

      {Object.entries(byProvider).map(([provider, models]) => (
        <div key={provider} className="llm-provider-group">
          <div className="llm-provider-label">{provider}</div>
          {models.map((llm) => (
            <div
              key={llm.id}
              className={`llm-card ${selected === llm.id ? "selected" : ""}`}
              onClick={() => onSelect(llm.id)}
            >
              <div className="llm-card-top">
                <span className="llm-label">{llm.provider} — {llm.label}</span>
                <span className={`llm-cost ${llm.cost_per_session === 0 ? "free" : "paid"}`}>
                  {llm.cost_label}
                </span>
              </div>
              <div className="llm-card-mid">
                <span className="llm-stat">Qualità <Stars n={llm.quality} /></span>
                <span className="llm-stat">Velocità <Stars n={llm.speed} /></span>
              </div>
              <div className="llm-note">{llm.note}</div>
              <div className="llm-detail">{llm.cost_detail}</div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
