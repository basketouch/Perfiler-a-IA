import { useState, useRef, useEffect } from "react";
import { Send, MessageSquare } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { api } from "../api/client.js";

function TypingIndicator() {
  return (
    <div className="message assistant">
      <div className="typing-indicator">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
    </div>
  );
}

function SourceChip({ source }) {
  const label = source.page_num
    ? `${source.document_title} — pág. ${source.page_num}`
    : source.document_title;
  return <span className="source-chip">📄 {label}</span>;
}

function Message({ msg }) {
  if (msg.role === "user") {
    return (
      <div className="message user">
        <div className="message-bubble">{msg.content}</div>
      </div>
    );
  }
  return (
    <div className="message assistant">
      <div className="message-bubble">
        <ReactMarkdown>{msg.content}</ReactMarkdown>
      </div>
      {msg.sources?.length > 0 && (
        <div className="sources-list">
          {msg.sources.map((s, i) => (
            <SourceChip key={i} source={s} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  async function sendMessage() {
    const question = input.trim();
    if (!question || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setInput("");
    setLoading(true);

    try {
      const res = await api.chat(question);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.answer, sources: res.sources },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${err.message}`, sources: [] },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="chat-page">
      <div className="chat-header">
        <MessageSquare size={18} color="#4f9cf9" />
        <div>
          <h1>Asistente Técnico</h1>
          <p>Consulta catálogos, fichas técnicas y normativas</p>
        </div>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-chat">
            <MessageSquare size={40} strokeWidth={1} />
            <h2>¿En qué puedo ayudarte?</h2>
            <p>Pregunta sobre productos, medidas, referencias o instalación</p>
          </div>
        )}

        {messages.map((msg, i) => (
          <Message key={i} msg={msg} />
        ))}

        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>

      <div className="chat-input-area">
        <div className="chat-input-row">
          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Escribe tu pregunta… (Enter para enviar)"
            disabled={loading}
          />
          <button className="send-btn" onClick={sendMessage} disabled={loading || !input.trim()}>
            <Send size={15} />
            Enviar
          </button>
        </div>
      </div>
    </div>
  );
}
