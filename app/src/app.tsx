import { useAgent } from "agents/react";
import { useAgentChat } from "@cloudflare/ai-chat/react";
import type { ChatAgent } from "./server";

export default function App() {
  const agent = useAgent<ChatAgent>({ agent: "ChatAgent" });
  const { messages } = useAgentChat({ agent });
  return (
    <main>
      <h1>Web Attack Triage</h1>
      <section aria-label="Chat">
        {messages.map((message) => (
          <article key={message.id}>
            {message.parts.map((part, i) =>
              part.type === "text" ? <pre key={i}>{part.text}</pre> : null
            )}
          </article>
        ))}
      </section>
      <label htmlFor="requests">Web request logs</label>
      <textarea id="requests" rows={6} disabled placeholder="Scoring is not connected yet." />
    </main>
  );
}
