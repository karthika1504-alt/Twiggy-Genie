import React, { useState } from "react";

const SUGGESTIONS = [
  "Order something spicy under 300 that arrives in 30 minutes",
  "Get me a light Jain lunch",
  "Suggest high-rated desserts under 150",
  "What's in my cart?",
];

export default function ChatPanel({
  messages,
  sending,
  onSend,
  onReset,
  onAddDish,
  onConfirmPending,
  onCancelPending,
}) {
  const [text, setText] = useState("");
  const [hvAck, setHvAck] = useState(false);

  const submit = (e) => {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    onSend(trimmed);
    setText("");
  };

  return (
    <section className="chat-panel">
      <div className="chat-header">
        <div>
          <h2>Twiggy Genie Assistant</h2>
          <p className="muted small">Powered by Gemini AI · Strict allergen, Jain & confirmation guardrails</p>
        </div>
        <button className="btn btn-ghost btn-sm" onClick={onReset}>New Chat</button>
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-empty">
            <p>Ask me in natural language to find safe dishes, check ETAs, manage your cart, or prepare an order.</p>
            <div className="suggestion-chips">
              {SUGGESTIONS.map((s) => (
                <button key={s} type="button" className="chip" onClick={() => onSend(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, idx) => (
          <div key={idx} className={`msg msg-${m.role}`}>
            <div className="msg-bubble">
              <p style={{ whiteSpace: "pre-wrap" }}>{m.text}</p>

              {m.error && <div className="banner banner-error small">{m.error}</div>}
              {m.securityWarnings?.map((w, wi) => (
                <div key={wi} className="banner banner-warn small">{w}</div>
              ))}

              {m.toolCalls?.length > 0 && (
                <div className="tool-trace">
                  {m.toolCalls.map((tc, ti) => (
                    <span key={ti} className={`tag ${tc.status === "error" ? "tag-allergen" : ""}`}>
                      {tc.tool} ({tc.summary || tc.status})
                    </span>
                  ))}
                </div>
              )}

              {m.recommendations?.length > 0 && (
                <div className="rec-list">
                  {m.recommendations.slice(0, 5).map((d) => (
                    <div key={d.id} className="rec-card">
                      <div>
                        <strong>{d.name}</strong> <span className="muted small">({d.id})</span>
                        <div className="muted small">
                          {d.restaurant_name} · ₹{d.price} · ETA ~{d.eta_minutes}m · {d.veg_type}
                          {d.jain_friendly ? " · Jain" : ""}
                        </div>
                      </div>
                      <button className="btn btn-primary btn-sm" onClick={() => onAddDish(d)}>
                        + Add
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {m.pendingOrder && m.pendingOrder.status === "pending_confirmation" && (
                <div className="confirm-box compact">
                  <strong>Pending Order {m.pendingOrder.id} — ₹{m.pendingOrder.total_amount}</strong>
                  <p className="muted small">
                    {m.pendingOrder.restaurant_name} · ETA ~{m.pendingOrder.eta_minutes} min
                  </p>
                  {m.pendingOrder.requires_high_value_confirmation && (
                    <label className="hv-check small">
                      <input
                        type="checkbox"
                        checked={hvAck}
                        onChange={(e) => setHvAck(e.target.checked)}
                      />
                      Confirm high-value order (₹{m.pendingOrder.total_amount})
                    </label>
                  )}
                  <div className="btn-row">
                    <button
                      className="btn btn-primary btn-sm"
                      disabled={m.pendingOrder.requires_high_value_confirmation && !hvAck}
                      onClick={() => onConfirmPending(m.pendingOrder, hvAck)}
                    >
                      Explicitly Confirm Order
                    </button>
                    <button className="btn btn-secondary btn-sm" onClick={() => onCancelPending(m.pendingOrder)}>
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        {sending && <div className="msg msg-assistant"><div className="msg-bubble muted">Thinking with Gemini...</div></div>}
      </div>

      <form className="chat-input" onSubmit={submit}>
        <input
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask for spicy veg under ₹300, Jain lunch, allergy-safe food..."
          disabled={sending}
        />
        <button className="btn btn-primary" type="submit" disabled={sending || !text.trim()}>
          Send
        </button>
      </form>
    </section>
  );
}
