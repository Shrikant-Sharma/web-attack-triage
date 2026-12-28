import { DurableObject } from "cloudflare:workers";
import { exhaust, fingerprint, forget, forgetAt, initialize, reserve } from "./budget";

export class ExplanationQuota extends DurableObject<Env> {
  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    initialize(ctx.storage.sql);
  }

  async reserve(visitor: string, cost: number, key: string): Promise<boolean> {
    if (!visitor) return false;
    const mark = await fingerprint(visitor);
    await this.ctx.storage.setAlarm(forgetAt(Date.now()));
    return reserve(this.ctx.storage.sql, mark, cost, key, Date.now());
  }

  async exhaust(): Promise<void> {
    exhaust(this.ctx.storage.sql, Date.now());
  }

  // The rows go even if nobody comes back.
  async alarm(): Promise<void> {
    forget(this.ctx.storage.sql, Date.now());
  }
}
