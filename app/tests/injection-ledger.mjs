// The ledger records the reservation before the network call. Only a confirmed
// refusal is safe to try again. Leave ambiguous submissions alone across days.
export function ledger(log, day) {
  const saved = new Map(log.map(row => [row.key, row]));
  let used = 0, stop = false;
  for (const [key, row] of saved) {
    if (row.date === day) {
      used += row.cost;
      if (row.limited) stop = true;
    } else if (row.date < day && row.limited && !row.done) {
      saved.delete(key);
    }
  }
  return {saved, used, stop};
}
