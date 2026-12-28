import { DurableObject } from "cloudflare:workers";
import { initialize, reserve, exhaust } from "./budget";

export class ExplanationQuota extends DurableObject<Env> {
  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    initialize(ctx.storage.sql);
  }

  async reserve(visitor: string, cost: number, key: string): Promise<boolean> {
    return reserve(this.ctx.storage.sql, visitor, cost, key, Date.now());
  }

  async exhaust(): Promise<void> {
    exhaust(this.ctx.storage.sql, Date.now());
  }
}
