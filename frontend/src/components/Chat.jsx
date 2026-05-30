import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { sendMessage } from "../api";

const WELCOME = {
  role: "assistant",
  content:
    "Ciao! Sono pronto ad aiutarti a costruire il tuo modello semantico per Power BI.\n\nPuoi cominciare **descrivendo il dominio** e le tabelle principali che vuoi includere nel modello, oppure **carica un file Excel** usando il pulsante in alto.",
};

export default function Chat({ sessionId, initialHistory, onModelUpdate }) {
  const [messages, setMessages] = useState(
    initialHistory && initialHistory.length > 0 ? initialHistory : [WELCOME]
  );
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  // When switching session, reset messages
  useEffect(() => {
    setMessages(initialHistory && initialHistory.length > 0 ? initialHistory : [WELCOME]);
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function handleSend() {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);
    try {
      const data = await sendMessage(sessionId, text);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
      if (data.model_state) onModelUpdate(data.model_state);
    } catch (err) {
      const detail = err?.response?.data?.detail;
      const msg = err?.response?.status === 429
        ? `⏳ ${detail || "Limite giornaliero Groq esaurito. Riprova più tardi."}`
        : "❌ Errore di comunicazione con il server.";
      setMessages((prev) => [...prev, { role: "assistant", content: msg }]);
    } finally {
      setLoading(false);
    }
  }

  function handleKey(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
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

      <div className="input-row">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Descrivi le tue tabelle o rispondi alle domande… (Invio per inviare)"
          rows={2}
          disabled={loading}
        />
        <button onClick={handleSend} disabled={loading || !input.trim()}>
          Invia
        </button>
      </div>
    </div>
  );
}
