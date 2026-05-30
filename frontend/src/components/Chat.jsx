import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { sendMessage, getTokenStatus } from "../api";

const WELCOME = {
  role: "assistant",
  content:
    "Ciao! Sono pronto ad aiutarti a costruire il tuo modello semantico per Power BI.\n\nPuoi cominciare **descrivendo il dominio** e le tabelle principali che vuoi includere nel modello, oppure **carica un file Excel** usando il pulsante in alto.",
};

const COST_PER_1K = {
  "anthropic/claude-haiku-4-5":  [0.00025, 0.00125],
  "anthropic/claude-sonnet-4-6": [0.003,   0.015],
  "openai/gpt-4o-mini":          [0.00015,  0.0006],
  "openai/gpt-4o":               [0.0025,   0.01],
  "azure/gpt-4o":                [0.0025,   0.01],
  "azure/gpt-4o-mini":           [0.00015,  0.0006],
};

function estimateTokens(text) {
  return Math.round(text.length / 4) + 800;
}

function estimateCost(tokens, llmId) {
  const pricing = COST_PER_1K[llmId];
  if (!pricing) return null;
  // Assume 80% input, 20% output for estimate
  const inputTokens  = tokens * 0.8;
  const outputTokens = tokens * 0.2;
  const costUsd = (inputTokens / 1000) * pricing[0] + (outputTokens / 1000) * pricing[1];
  return (costUsd * 0.92).toFixed(4); // convert to EUR
}

export default function Chat({ sessionId, initialHistory, onModelUpdate, onTokenStatus, sessionLlm, disabled }) {
  const [messages, setMessages]     = useState(
    initialHistory?.length > 0 ? initialHistory : [WELCOME]
  );
  const [input, setInput]           = useState("");
  const [loading, setLoading]       = useState(false);
  const [pending, setPending]       = useState(null); // {text, estTokens}
  const bottomRef = useRef(null);

  useEffect(() => {
    setMessages(initialHistory?.length > 0 ? initialHistory : [WELCOME]);
    setPending(null);
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, pending]);

  function handleSend() {
    const text = input.trim();
    if (!text || loading || pending) return;
    const estTokens = estimateTokens(text);
    const estCost   = estimateCost(estTokens, sessionLlm);
    setPending({ text, estTokens, estCost });
  }

  async function handleConfirm() {
    if (!pending) return;
    const { text } = pending;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setPending(null);
    setLoading(true);
    try {
      const data = await sendMessage(sessionId, text);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
      if (data.model_state) onModelUpdate(data.model_state);
      if (data.token_status && onTokenStatus) onTokenStatus(data.token_status);
    } catch (err) {
      const errData = err?.response?.data || {};
      const msg = err?.response?.status === 429
        ? `⏳ ${errData.detail || "Limite giornaliero Groq esaurito. Riprova più tardi."}`
        : "❌ Errore di comunicazione con il server.";
      setMessages((prev) => [...prev, { role: "assistant", content: msg }]);
    } finally {
      setLoading(false);
      setEstTokens(null);
      // Always re-fetch token status after any call to keep counter accurate
      if (sessionLlm && onTokenStatus) {
        getTokenStatus(sessionLlm).then((s) => { if (s?.tracked) onTokenStatus(s); });
      }
    }
  }

  function handleCancel() {
    setPending(null);
  }

  function handleKey(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
    if (e.key === "Escape") handleCancel();
  }

  return (
    <div className="chat">
      <div className="messages">
        {messages.map((m, i) => (
          <div key={i} className={`message ${m.role}`}>
            <ReactMarkdown>{m.content}</ReactMarkdown>
          </div>
        ))}
        {loading && (
          <div className="message assistant loading">
            <span className="dot" /><span className="dot" /><span className="dot" />
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Token confirmation bar */}
      {pending && (
        <div className="token-confirm">
          <span className="token-confirm-info">
            Stima consumo: <strong>~{pending.estTokens.toLocaleString()} token</strong>
            {pending.estCost && <span className="est-cost"> · ~€{pending.estCost}</span>}
          </span>
          <div className="token-confirm-actions">
            <button className="btn-cancel" onClick={handleCancel}>✕ Annulla</button>
            <button className="btn-confirm" onClick={handleConfirm}>✓ Invia</button>
          </div>
        </div>
      )}

      {disabled && (
        <div className="tokens-exhausted-bar">
          ⏳ Token Groq esauriti — cambia LLM o attendi il reset del limite giornaliero (mezzanotte UTC)
        </div>
      )}

      <div className="input-row">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder={disabled ? "Token esauriti — cambia LLM per continuare" : "Descrivi le tue tabelle o rispondi alle domande… (Invio per anteprima, Esc per annullare)"}
          rows={2}
          disabled={loading || !!pending || disabled}
        />
        <button onClick={handleSend} disabled={loading || !input.trim() || !!pending || disabled}>
          Invia
        </button>
      </div>
    </div>
  );
}
