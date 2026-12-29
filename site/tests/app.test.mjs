// Node tests for the pure helpers of site/js/app.mjs: CSV building, snapshot comparison
// logic and German formatting. The module touches the DOM only inside its functions, so
// importing it here is safe.
import { test } from "node:test";
import assert from "node:assert/strict";
import { csvString, exportCsv, topMap, compareDays, daysInTop, dayAt, medianOf, topTrend,
  fmtInt, fmtDec, signed, fmtSilver, pct, count, trendDays, needsReturnRefresh } from "../js/app.mjs";

test("KK filter, active denominator and exact-level comparison", () => {
  const days = [{ date: "2026-12-10", aw_top: [], kk_top: [
    ["a", 9, "A", "X", "g", 2], ["b", 8, "B", "Y", "h", 1]],
    specs_active: {"A/X": 4, "B/Y": 5, "UNBEKANNT/UNBEKANNT": 1},
    spec_by_level: {"A/X": {2: 4}, "B/Y": {1: 1, 2: 4}} }];
  const opts = {metric: "kk", bracket: 10, guild: "g", kind: "spec"};
  const [a] = topTrend(days, opts).rows;
  assert.deepEqual([a.key, a.n, a.pct_active, a.factor, a.matchedFactor], ["A/X", 1, 40, 2.5, 2]);
  assert.equal(topTrend(days, {...opts, metric: "aw"}).rows.length, 0);
  assert.equal(topTrend(days, {kind: "spec", knownOnly: true}).rows[0].pct, 55.6);
  assert.deepEqual(trendDays(days, opts), [{date: "2026-12-10", key: "A/X", n: 1, pct: 100, lvl: 2}]);
});

test("tab returns do not reload fresh or uninitialized data", () => {
  assert.equal(needsReturnRefresh(0, 900), false);
  assert.equal(needsReturnRefresh(100, 700), false);
  assert.equal(needsReturnRefresh(100, 701), true);
});

test("csvString builds an Excel friendly UTF-8 file", () => {
  const s = csvString(["Tag", "Wert"], [
    [null, 123],
    [1.5, new Date(Date.UTC(2026, 11, 29, 12))],
    ["x;y", 'a"b'],
    ["Zeile\nUmbruch", "ok"],
  ]);
  assert.equal(s.charCodeAt(0), 0xfeff);  // BOM so Excel reads UTF-8
  assert.deepEqual(s.slice(1).split("\r\n"), [
    "Tag;Wert",
    ";123",
    "1,5;2026-12-29",  // decimal comma, ISO date
    '"x;y";"a""b"',  // ; and " quoted with doubled inner quotes
    '"Zeile\nUmbruch";ok',
  ]);
});

test("CSV escapes formula text, keeps signed numbers and uses the Berlin day", () => {
  const csv = csvString(["=x", "Wert"], [
    [" \t+1", -1.5], ["-2", "@x"], ["\u200b=1;2", new Date("2026-07-01T22:00:00Z")],
  ]);
  assert.equal(csv, "\ufeff'=x;Wert\r\n' \t+1;-1,5\r\n'-2;'@x\r\n\"'\u200b=1;2\";2026-07-02");
});

test("exportCsv returns the CSV text in node (no document)", () => {
  const headers = ["A", "B"], rows = [["b", 1], [null, 1.5]];
  assert.equal(exportCsv("x.csv", headers, rows), csvString(headers, rows));
});

test("topMap ranks in list order and keeps the first duplicate", () => {
  const m = topMap([["b", 2, "K", "S", "G", 2], ["a", 1, "K", "S", "G", 1], ["b", 9], ["", 5], [null, 6]]);
  assert.equal(m.size, 2);
  assert.deepEqual([...m.keys()], ["b", "a"]);
  assert.equal(m.get("b").rank, 1);
  assert.equal(m.get("b").value, 2);  // first entry wins
  assert.deepEqual(m.get("a"), { login: "a", rank: 2, value: 1, cls: "K", spec: "S", guild: "G", lvl: 1 });
});

test("compareDays keeps the newer order, counts entries and exits", () => {
  const r = compareDays([["a", 1], ["b", 2], ["c", 3]], [["b", 5], ["c", 6], ["d", 7]]);
  assert.deepEqual(r.rows.map((x) => x.login), ["b", "c", "d"]);
  assert.equal(r.rows[0].prev_rank, 2);
  assert.equal(r.rows[0].delta, 1);  // climbed from rank 2 to 1
  assert.deepEqual([r.rows[1].prev_rank, r.rows[1].delta], [3, 1]);  // climbed from rank 3 to 2
  const d = r.rows[2];
  assert.equal(d.entry, true);
  assert.equal(d.prev_rank, null);
  assert.equal(d.delta, null);
  assert.equal(r.entries, 1);
  assert.deepEqual(r.exits.map((x) => [x.login, x.rank, x.exit]), [["a", 1, true]]);
  assert.equal(r.exits[0].now_rank, null);
});

test("daysInTop counts only days with the login in the list, up to `to`", () => {
  const days = [
    { date: "2026-12-20", aw_top: [["a", 1]], kk_top: [] },
    { date: "2026-12-21", aw_top: [], kk_top: [["a", 1]] },
    { date: "2026-12-22", aw_top: [["a", 1], ["b", 2]], kk_top: [["b", 1]] },
    { date: "2026-12-23", aw_top: [["a", 1]], kk_top: [] },
  ];
  assert.equal(daysInTop(days, "aw", "a"), 3);
  assert.equal(daysInTop(days, "aw", "a", "2026-12-22"), 2);  // later days stay out
  assert.equal(daysInTop(days, "kk", "a"), 1);
  assert.equal(daysInTop(days, "kk", "b"), 1);
});

test("dayAt returns the last day at or before the date", () => {
  const days = [{ date: "2026-12-20" }, { date: "2026-12-22" }];
  assert.equal(dayAt(days, "2026-12-19"), null);  // data starts later
  assert.equal(dayAt(days, "2026-12-21"), days[0]);
  assert.equal(dayAt(days, "2026-12-23"), days[1]);
});

test("medianOf", () => {
  assert.equal(medianOf([3, 1, 2]), 2);
  assert.equal(medianOf([1, 2, 3, 4]), 2.5);
  assert.equal(medianOf([]), null);
});

// A synthetic day entry; a top row is [login, value, cls, spec, guild, lvl].
const day = (date, over = {}) => ({ date, aw_top: [], kk_top: [], classes_active: {}, specs_active: {},
  cls_by_level: {}, guild_counts: {}, ...over });

test("topTrend active class share", () => {
  const days = [
    day("2026-12-22", { classes_active: { KRIEGER: 3, MAGIER: 3 } }),
    day("2026-12-29", { classes_active: { KRIEGER: 8, MAGIER: 4 }, cls_by_level: { KRIEGER: { "10": 1, "20": 1 } } }),
  ];
  const t = topTrend(days, { metric: "aw", bracket: null, span: 7, kind: "class" });
  assert.equal(t.now, "2026-12-29");
  assert.equal(t.then, "2026-12-22");  // the day at or before now - 7 days
  assert.deepEqual(t.rows.map((r) => r.key), ["KRIEGER", "MAGIER"]);  // by n desc
  const kri = t.rows[0];
  assert.equal(kri.n, 8);
  assert.equal(kri.pct, 66.7);  // 8 of 12
  assert.deepEqual([kri.n_then, kri.pct_then, kri.pp], [3, 50, 16.7]);
  assert.equal(kri.lvl, 15);  // median of the counted levels: [10, 20]
  assert.equal(kri.guilds, null);
});

test("topTrend season span compares against the first day", () => {
  const t = topTrend([day("2026-12-10", { classes_active: { KRIEGER: 1 } }), day("2026-12-29", { classes_active: { KRIEGER: 3 } })],
    { bracket: null, span: "season", kind: "class" });
  assert.equal(t.then, "2026-12-10");
  assert.deepEqual([t.rows[0].n, t.rows[0].n_then], [3, 1]);
});

test("topTrend top bracket, spec kind", () => {
  const t = topTrend([day("2026-12-22", { aw_top: [["x", 9, "MAGIER", "FROST", "G1", 20], ["y", 8, "MAGIER", "FROST", "G1", 30]] }),
    day("2026-12-29", { aw_top: [["a", 9, "KRIEGER", "SCHUTZ", "G1", 10], ["b", 8, "MAGIER", null, "G1", 20],
      ["c", 7, "MAGIER", "FEUER", "G2", 30]] })], { metric: "aw", bracket: 2, span: 7, kind: "spec" });
  assert.equal(t.then, "2026-12-22");
  assert.deepEqual(t.rows.map((r) => r.key), ["KRIEGER/SCHUTZ", "MAGIER/UNBEKANNT", "MAGIER/FROST"]);  // n desc, then key asc
  const kri = t.rows[0];
  assert.equal(kri.n, 1);
  assert.equal(kri.pct, 50);
  assert.deepEqual([kri.n_then, kri.pct_then, kri.pp], [0, 0, 50]);  // the key is new: zero share on the then day
  assert.equal(kri.lvl, 10);  // median level of the key's rows in the bracket
  assert.equal(kri.guilds, 1);  // distinct guilds among the key's top rows
  assert.deepEqual([t.rows[1].n, t.rows[1].pct, t.rows[1].lvl, t.rows[1].guilds], [1, 50, 20, 1]);
  assert.deepEqual([t.rows[1].n_then, t.rows[1].pct_then, t.rows[1].pp], [0, 0, 50]);  // MAGIER/UNBEKANNT is new: zero share then
  assert.deepEqual([t.rows[2].n, t.rows[2].n_then, t.rows[2].pct_then, t.rows[2].pp], [0, 2, 100, -100]);  // vanished from the bracket
});

test("topTrend short data leaves then null but fills now", () => {
  const t1 = topTrend([day("2026-12-29", { classes_active: { KRIEGER: 2 } })], { span: 7, kind: "class" });
  assert.equal(t1.then, null);
  assert.deepEqual([t1.rows[0].n, t1.rows[0].pct], [2, 100]);
  assert.deepEqual([t1.rows[0].n_then, t1.rows[0].pct_then, t1.rows[0].pp], [null, null, null]);
  const t2 = topTrend([day("2026-12-29", { aw_top: [["a", 1, "K", "S", "G", 5]], classes_active: { KRIEGER: 1 } })],
    { span: 0, kind: "class" });
  assert.equal(t2.then, null);  // the then day is the now day
  assert.equal(t2.rows[0].n, 1);
});

test("topTrend class bracket uses UNBEKANNT and null level when unknown", () => {
  const t = topTrend([day("2026-12-29", { aw_top: [["a", 9, null, "S", "G", null], ["b", 8, "KRIEGER", "S", "G", null]] })],
    { bracket: 5, kind: "class" });
  assert.deepEqual(t.rows.map((r) => r.key), ["KRIEGER", "UNBEKANNT"]);
  assert.deepEqual([t.rows[0].n, t.rows[0].pct, t.rows[0].lvl], [1, 50, null]);
});

test("topTrend guild kind counts guilds and drops rows without one", () => {
  const days = [
    day("2026-12-22", { aw_top: [["a", 9, "K", "S", "G1", 9]] }),
    day("2026-12-29", { aw_top: [["a", 9, "K", "S", "G1", 9], ["b", 8, "M", "F", "G1", 8], ["c", 7, "M", "F", null, 7]],
      guild_counts: { G1: 3, G2: 1 } }),
  ];
  const top = topTrend(days, { metric: "aw", bracket: 3, span: 7, kind: "guild" });
  assert.deepEqual(top.rows.map((r) => [r.key, r.n, r.guilds, r.lvl]), [["G1", 2, null, null]]);
  const active = topTrend(days, { bracket: null, kind: "guild" });
  assert.deepEqual(active.rows.map((r) => [r.key, r.n, r.pct, r.guilds]), [["G1", 3, 75, null], ["G2", 1, 25, null]]);
});

test("German number formatting", () => {
  assert.equal(fmtInt(1234), "1.234");
  assert.equal(fmtDec(1.5), "1,5");
  assert.equal(signed(-3), "-3");
  assert.equal(signed(3), "+3");
  assert.equal(fmtSilver(null), "-");
  assert.equal(pct(1, 2), "50 %");
  assert.equal(pct(1, 0), "-");
  assert.equal(count(1, "Punkt", "Punkte"), "1 Punkt");
});
