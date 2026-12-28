import { LLAMA, exhausted, fallback, guard, inputFor, reserveCost, validate } from "./explain.ts";
import type { Outcome, Scored } from "./run";

export async function explain(env: Env, owner: string, instance: string, rows: Scored[]): Promise<Outcome> {
  if (!env.AI) return fallback(rows, "Live explanations are offline. Showing the marked evidence.");
  const quota = env.QUOTA.getByName("shared");
  const input = inputFor(rows);
  if (!await quota.reserve(owner, reserveCost(input), instance)) {
    return { explanations: [], note: exhausted };
  }
  try {
    const result = await env.AI.run(LLAMA, input) as {response?: unknown};
    const explanations = validate(rows, result.response);
    return explanations ? {explanations: guard(rows, explanations)} : fallback(rows);
  } catch (error) {
    // Do not put provider errors or request text into logs or the chat.
    if (/quota|neuron|limit|allocation|429|payment required/i.test(String(error))) {
      await quota.exhaust();
      return {explanations: [], note: exhausted};
    }
    return fallback(rows);
  }
}
