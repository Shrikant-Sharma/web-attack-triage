const hour = 3_600_000;
const utcDay = (now: number) => Math.floor(now / (24 * hour)) * 24 * hour;
const dailyLimit = 8_000;

export function initialize(sql: SqlStorage) {
  sql.exec(`CREATE TABLE IF NOT EXISTS reservations (
    id TEXT PRIMARY KEY, visitor TEXT, at_ms INTEGER NOT NULL, cost INTEGER NOT NULL
  )`);
  sql.exec("CREATE INDEX IF NOT EXISTS recent ON reservations(at_ms)");
}

// The cookie opens a visitor's runs, so the shared counter only gets a fingerprint of it.
export async function fingerprint(visitor: string) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(visitor));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}

// The limits look at the current UTC day and the last hour. Nothing older is kept.
export function forget(sql: SqlStorage, now: number) {
  sql.exec("DELETE FROM reservations WHERE at_ms < ?", Math.min(utcDay(now), now - hour));
}

// An hour into the next UTC day none of today's rows is needed.
export const forgetAt = (now: number) => utcDay(now) + 25 * hour;

export function reserve(sql: SqlStorage, visitor: string, cost: number, key: string, now: number) {
  if (!visitor || !key || !Number.isFinite(cost) || cost <= 0 || cost > dailyLimit) return false;
  forget(sql, now);
  // The tests and the reservation are one atomic write. A workflow replay or
  // an ambiguous network failure must never spend the allowance twice.
  return sql.exec(`INSERT OR IGNORE INTO reservations (id, visitor, at_ms, cost)
    SELECT ?, ?, ?, ?
    WHERE (SELECT COALESCE(SUM(cost), 0) FROM reservations WHERE at_ms >= ?) <= ?
      AND (SELECT COUNT(*) FROM reservations WHERE at_ms > ? AND visitor = ?) < 10
    RETURNING 1`, "run:" + key, visitor, now, Math.ceil(cost), utcDay(now),
    dailyLimit - Math.ceil(cost), now - hour, visitor).toArray().length === 1;
}

export function exhaust(sql: SqlStorage, now: number) {
  // Other uses of the same Cloudflare account can consume the free allocation.
  sql.exec("INSERT OR IGNORE INTO reservations VALUES (?, NULL, ?, ?)",
    "stop:" + utcDay(now), now, dailyLimit);
}
