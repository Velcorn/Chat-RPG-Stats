import { test } from "node:test";
import assert from "node:assert/strict";
import { oddsBins, wilson } from "../js/odds.mjs";

test("exact boundaries go right; nearly 100 percent is not rounded up", () => {
  const odds = { points: [.69, .7, .8, .99999, 1, 1.025, 1.05, 1.2, 1.4].map((x) => [x, 1, "A"]), casualties: [] };
  assert.deepEqual(oddsBins(odds, "", 5).map((r) => r.n), [1, 1, 1, 1, 2, 1, 1, 1]);
  assert.equal(oddsBins(odds, "", 2.5).find((r) => r.ratio === 1.025).label, "102,5–<105 %");
  for (const step of [2.5, 5, 10, 20]) {
    assert.equal(oddsBins(odds, "", step).reduce((n, r) => n + r.n, 0), 9);
  }
});

test("boss selection pools only participants of documented victories", () => {
  const odds = { points: [[1, 1, "A"], [1, 1, "B"], [1, 0, "A"], [1, 1, "A"], [1, 1, "A"]],
    casualties: [[1, 2], [4, 4], null, [1, 8], null] };
  const [a] = oddsBins(odds, "A", 5);
  assert.deepEqual([a.n, a.wins, a.losses, a.rate, a.fallen], [4, 3, 1, 75, 20]);
  assert.equal(oddsBins(odds, "", 5)[0].n, 5);
  assert.equal(oddsBins({points: [[1, 0, "A"]], casualties: [null]}, "", 5)[0].fallen, null);
});

test("Wilson intervals retain uncertainty for unanimous samples", () => {
  assert.ok(Math.abs(wilson(3, 3)[0] - 43.85) < .02);
  assert.ok(wilson(50, 50)[0] > 92);
  assert.ok(wilson(0, 5)[1] > 43);
});
