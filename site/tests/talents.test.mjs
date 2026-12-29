// Pure data checks on the hand-written talent trees: shape, ranks, costs, specs, names.

import { test } from "node:test";
import assert from "node:assert/strict";
import { TALENT_TREES } from "../js/talents.mjs";
import { CLASS_LABELS, SPEC_LABELS } from "../js/app.mjs";

test("talent trees cover exactly the known classes with a description and rows", () => {
  assert.deepEqual(Object.keys(TALENT_TREES).sort(), Object.keys(CLASS_LABELS).sort());
  for (const tree of Object.values(TALENT_TREES)) {
    assert.ok(tree.desc.trim().length > 0);
    assert.ok(tree.rows.length >= 4);
    for (const row of tree.rows) assert.ok(row.length > 0);
  }
});

test("every talent has ranks matching its effects and a cost of 1 or 3", () => {
  for (const { rows } of Object.values(TALENT_TREES)) {
    for (const talents of rows) {
      for (const t of talents) {
        assert.ok(t.name.trim().length > 0);
        assert.ok(Number.isInteger(t.ranks) && t.ranks >= 1);
        assert.equal(t.effects.length, t.ranks);
        for (const f of t.effects) assert.ok(f.trim().length > 0);
        assert.equal(t.cost, t.keystone ? 3 : 1);
        assert.equal(typeof t.keystone, "boolean");
      }
    }
  }
});

test("spec is null or a known specialization", () => {
  for (const { rows } of Object.values(TALENT_TREES)) {
    for (const talents of rows) {
      for (const t of talents) {
        if (t.spec === null) continue;
        assert.ok(Object.hasOwn(SPEC_LABELS, t.spec), `unknown spec ${t.spec} on ${t.name}`);
      }
    }
  }
});

test("talent names are unique within a class", () => {
  for (const { rows } of Object.values(TALENT_TREES)) {
    const names = rows.flat().map((t) => t.name);
    assert.equal(new Set(names).size, names.length);
  }
});

test("every class has a keystone; the two spec classes see both specs", () => {
  for (const [cls, { rows }] of Object.entries(TALENT_TREES)) {
    const all = rows.flat();
    assert.ok(all.some((t) => t.keystone), `${cls} has no keystone`);
    for (const spec of t_specs(cls)) assert.ok(all.some((t) => t.spec === spec), `${cls} misses ${spec}`);
  }
});

function t_specs(cls) {
  return cls === "KRIEGER" ? ["SCHUTZ", "WAFFEN"] : cls === "PRIESTER" ? ["HEILIG", "SCHATTEN"] : [];
}
