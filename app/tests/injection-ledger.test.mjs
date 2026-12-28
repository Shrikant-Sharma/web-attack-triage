import {test} from "node:test";
import assert from "node:assert/strict";
import {ledger} from "./injection-ledger.mjs";

test("only confirmed quota refusals can resume after the UTC reset", () => {
  const day = "2026-12-28";
  const entry = {date:day, cost:300};
  const log = [
    {...entry, key:"answered"}, {...entry, key:"answered", done:true, cost:52},
    {...entry, key:"unknown"}, {...entry, key:"refused", limited:true}
  ];
  const now = ledger(log, day);
  assert.equal(now.used, 652);
  assert.ok(now.stop);
  assert.ok(now.saved.has("refused"));
  const later = ledger(log, "2026-12-29");
  assert.equal(later.used, 0);
  assert.equal(later.stop, false);
  assert.deepEqual([...later.saved.keys()], ["answered", "unknown"]);
});
