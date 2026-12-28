import { routeAgentRequest } from "agents";
import { AIChatAgent } from "@cloudflare/ai-chat";

import weights from "./weights.bin";
import model from "./model.json";
import { createScorer } from "./score";

export class ChatAgent extends AIChatAgent<Env> {
  // No public method or remote call is needed for local scoring.
  static readonly scoreRequest = createScorer(new Int8Array(weights), model);

  maxPersistedMessages = 100;

  async onChatMessage() {
    // Keep input disabled until the scoring workflow can handle it.
    return new Response("Scoring is not connected yet.", { status: 503 });
  }
}

export default {
  async fetch(request: Request, env: Env) {
    return (
      (await routeAgentRequest(request, env)) ||
      new Response("Not found", { status: 404 })
    );
  }
} satisfies ExportedHandler<Env>;
