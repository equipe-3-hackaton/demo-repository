import { test } from "node:test";
import assert from "node:assert/strict";
import { euro, active, group } from "../src/format.mjs";
test("Coût inconnu distinct de zéro", () => {
  assert.equal(euro(null), "Inconnu");
  assert.equal(euro(0), "0 €");
});
test("Fin du suivi et filtres", () => {
  assert.ok(active("queued"));
  assert.ok(!active("needs_review"));
  assert.equal(group("failed"), "draft");
});
