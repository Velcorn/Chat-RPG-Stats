// The Season 1 talent trees per class, written by hand from the game's talent pages: every talent
// with its ranks, cost, effects and the one specialization that sees it (spec null: both).
// Krieger and Priester show 10 or 12 of their talents per specialization.
// Row n opens with 5 * (n - 1) points spent in the class.

import { el, card, seg, count, classLabel, specLabel } from "./app.mjs";

export const TALENT_TREES = {
  KRIEGER: { desc: "Stärke, Ausdauer und Rüstung - mit Keystones für Schutz und Waffen.", rows: [
    [{ name: "Eiserner Wille", ranks: 5, cost: 1, keystone: false, effects: ["+3 Ausdauer.", "+6 Ausdauer.", "+9 Ausdauer.", "+12 Ausdauer.", "+15 Ausdauer."], spec: null }, { name: "Kraftprotz", ranks: 3, cost: 1, keystone: false, effects: ["+3 Stärke.", "+6 Stärke.", "+9 Stärke."], spec: null }],
    [{ name: "Schildhieb", ranks: 3, cost: 1, keystone: false, effects: ["+2 Stärke, +1 Rüstung.", "+4 Stärke, +2 Rüstung.", "+6 Stärke, +3 Rüstung."], spec: null }, { name: "Drachenschild", ranks: 3, cost: 1, keystone: false, effects: ["+4 Rüstung im Bosskampf.", "+8 Rüstung im Bosskampf.", "+12 Rüstung im Bosskampf."], spec: "SCHUTZ" }, { name: "Henkershieb", ranks: 3, cost: 1, keystone: false, effects: ["+4 Stärke im Bosskampf.", "+8 Stärke im Bosskampf.", "+12 Stärke im Bosskampf."], spec: "WAFFEN" }],
    [{ name: "Berserker", ranks: 1, cost: 3, keystone: true, effects: ["+16 Stärke, -6 Ausdauer. Mehr Stärke, aber du fällst früher."], spec: "WAFFEN" }, { name: "Panzer", ranks: 1, cost: 3, keystone: true, effects: ["-6 Stärke, +11 Rüstung. Du hältst mehr aus, teilst aber weniger aus."], spec: null }, { name: "Gegenschlag", ranks: 1, cost: 3, keystone: true, effects: ["+3 Rüstung. Als Schutz teilst du 82 % aus statt 60 %."], spec: "SCHUTZ" }, { name: "Zähigkeit", ranks: 3, cost: 1, keystone: false, effects: ["+1 Stärke, +1 Ausdauer, +1 Rüstung.", "+2 Stärke, +2 Ausdauer, +2 Rüstung.", "+3 Stärke, +3 Ausdauer, +3 Rüstung."], spec: null }],
    [{ name: "Torwache", ranks: 3, cost: 1, keystone: false, effects: ["+5 Rüstung in Abenteuern und bei Überfällen.", "+10 Rüstung in Abenteuern und bei Überfällen.", "+15 Rüstung in Abenteuern und bei Überfällen."], spec: "SCHUTZ" }, { name: "Streifzug", ranks: 3, cost: 1, keystone: false, effects: ["+5 Stärke in Abenteuern und bei Überfällen.", "+10 Stärke in Abenteuern und bei Überfällen.", "+15 Stärke in Abenteuern und bei Überfällen."], spec: "WAFFEN" }],
    [{ name: "Wächter", ranks: 1, cost: 3, keystone: true, effects: ["+3 Rüstung. Als Schutz schützt du die Gruppe 155 % so stark, teilst aber nur 40 % aus statt 60 %."], spec: "SCHUTZ" }, { name: "Klingenmeister", ranks: 1, cost: 3, keystone: true, effects: ["+4 Stärke. Als Waffen teilst du 103 % aus statt 100 %."], spec: "WAFFEN" }, { name: "Fels in der Brandung", ranks: 1, cost: 3, keystone: true, effects: ["+3 Rüstung. Dazu nutzt sich deine Ausrüstung im Bosskampf nur halb so stark ab."], spec: null }],
  ] },
  SCHURKE: { desc: "Beweglichkeit und Ausdauer - Gift, Finten und Klingen.", rows: [
    [{ name: "Giftklinge", ranks: 5, cost: 1, keystone: false, effects: ["+3 Beweglichkeit.", "+6 Beweglichkeit.", "+9 Beweglichkeit.", "+12 Beweglichkeit.", "+15 Beweglichkeit."], spec: null }, { name: "Schattenschritt", ranks: 3, cost: 1, keystone: false, effects: ["+3 Ausdauer.", "+6 Ausdauer.", "+9 Ausdauer."], spec: null }],
    [{ name: "Hinterhalt", ranks: 3, cost: 1, keystone: false, effects: ["+2 Beweglichkeit, +1 Ausdauer.", "+4 Beweglichkeit, +2 Ausdauer.", "+6 Beweglichkeit, +3 Ausdauer."], spec: null }, { name: "Meuchelmord", ranks: 3, cost: 1, keystone: false, effects: ["+4 Beweglichkeit im Bosskampf.", "+8 Beweglichkeit im Bosskampf.", "+12 Beweglichkeit im Bosskampf."], spec: null }],
    [{ name: "Kaltblütig", ranks: 1, cost: 3, keystone: true, effects: ["+16 Beweglichkeit, -6 Ausdauer. Mehr Beweglichkeit, aber du fällst früher."], spec: null }, { name: "Ausweichen", ranks: 1, cost: 3, keystone: true, effects: ["-3 Beweglichkeit, +10 Ausdauer. Du hältst mehr aus, teilst aber weniger aus."], spec: null }, { name: "Wachsamkeit", ranks: 3, cost: 1, keystone: false, effects: ["+1 Beweglichkeit, +1 Ausdauer, +1 Rüstung.", "+2 Beweglichkeit, +2 Ausdauer, +2 Rüstung.", "+3 Beweglichkeit, +3 Ausdauer, +3 Rüstung."], spec: null }],
    [{ name: "Beutezug", ranks: 3, cost: 1, keystone: false, effects: ["+5 Beweglichkeit in Abenteuern und bei Überfällen.", "+10 Beweglichkeit in Abenteuern und bei Überfällen.", "+15 Beweglichkeit in Abenteuern und bei Überfällen."], spec: null }],
    [{ name: "Klingentanz", ranks: 1, cost: 3, keystone: true, effects: ["+4 Beweglichkeit. Du teilst 103 % aus statt 100 %."], spec: null }, { name: "Diebesglück", ranks: 1, cost: 3, keystone: true, effects: ["+3 Beweglichkeit. Dazu ein Siegel mehr nach jedem Bosssieg."], spec: null }],
  ] },
  JAEGER: { desc: "Beweglichkeit und Ausdauer - Pfeile, Fallen und der Begleiter.", rows: [
    [{ name: "Adlerauge", ranks: 5, cost: 1, keystone: false, effects: ["+3 Beweglichkeit.", "+6 Beweglichkeit.", "+9 Beweglichkeit.", "+12 Beweglichkeit.", "+15 Beweglichkeit."], spec: null }, { name: "Wildnishärte", ranks: 3, cost: 1, keystone: false, effects: ["+3 Ausdauer.", "+6 Ausdauer.", "+9 Ausdauer."], spec: null }],
    [{ name: "Tiergefährte", ranks: 3, cost: 1, keystone: false, effects: ["+2 Beweglichkeit, +1 Rüstung.", "+4 Beweglichkeit, +2 Rüstung.", "+6 Beweglichkeit, +3 Rüstung."], spec: null }, { name: "Bestienjäger", ranks: 3, cost: 1, keystone: false, effects: ["+4 Beweglichkeit im Bosskampf.", "+8 Beweglichkeit im Bosskampf.", "+12 Beweglichkeit im Bosskampf."], spec: null }],
    [{ name: "Scharfschütze", ranks: 1, cost: 3, keystone: true, effects: ["+16 Beweglichkeit, -6 Ausdauer. Mehr Beweglichkeit, aber du fällst früher."], spec: null }, { name: "Fallensteller", ranks: 1, cost: 3, keystone: true, effects: ["-3 Beweglichkeit, +10 Ausdauer. Du hältst mehr aus, teilst aber weniger aus."], spec: null }, { name: "Spurenlesen", ranks: 3, cost: 1, keystone: false, effects: ["+1 Beweglichkeit, +1 Ausdauer, +1 Rüstung.", "+2 Beweglichkeit, +2 Ausdauer, +2 Rüstung.", "+3 Beweglichkeit, +3 Ausdauer, +3 Rüstung."], spec: null }],
    [{ name: "Fernschuss", ranks: 3, cost: 1, keystone: false, effects: ["+5 Beweglichkeit in Abenteuern und bei Überfällen.", "+10 Beweglichkeit in Abenteuern und bei Überfällen.", "+15 Beweglichkeit in Abenteuern und bei Überfällen."], spec: null }],
    [{ name: "Meisterschütze", ranks: 1, cost: 3, keystone: true, effects: ["+4 Beweglichkeit. Du teilst 103 % aus statt 100 %."], spec: null }, { name: "Fährtensucher", ranks: 1, cost: 3, keystone: true, effects: ["+3 Beweglichkeit. Dazu 10 % mehr Erfahrung aus Kämpfen."], spec: null }],
  ] },
  MAGIER: { desc: "Intelligenz und Ausdauer - Feuer und Frost.", rows: [
    [{ name: "Arkane Macht", ranks: 5, cost: 1, keystone: false, effects: ["+3 Intelligenz.", "+6 Intelligenz.", "+9 Intelligenz.", "+12 Intelligenz.", "+15 Intelligenz."], spec: null }, { name: "Manaschild", ranks: 3, cost: 1, keystone: false, effects: ["+3 Ausdauer.", "+6 Ausdauer.", "+9 Ausdauer."], spec: null }],
    [{ name: "Feuerball", ranks: 3, cost: 1, keystone: false, effects: ["+2 Intelligenz, +1 Ausdauer.", "+4 Intelligenz, +2 Ausdauer.", "+6 Intelligenz, +3 Ausdauer."], spec: null }, { name: "Drachenfeuer", ranks: 3, cost: 1, keystone: false, effects: ["+4 Intelligenz im Bosskampf.", "+8 Intelligenz im Bosskampf.", "+12 Intelligenz im Bosskampf."], spec: null }],
    [{ name: "Pyromant", ranks: 1, cost: 3, keystone: true, effects: ["+16 Intelligenz, -6 Ausdauer. Mehr Intelligenz, aber du fällst früher."], spec: null }, { name: "Eisblock", ranks: 1, cost: 3, keystone: true, effects: ["-3 Intelligenz, +10 Ausdauer. Du hältst mehr aus, teilst aber weniger aus."], spec: null }, { name: "Konzentration", ranks: 3, cost: 1, keystone: false, effects: ["+1 Intelligenz, +1 Ausdauer, +1 Rüstung.", "+2 Intelligenz, +2 Ausdauer, +2 Rüstung.", "+3 Intelligenz, +3 Ausdauer, +3 Rüstung."], spec: null }],
    [{ name: "Flächenbrand", ranks: 3, cost: 1, keystone: false, effects: ["+5 Intelligenz in Abenteuern und bei Überfällen.", "+10 Intelligenz in Abenteuern und bei Überfällen.", "+15 Intelligenz in Abenteuern und bei Überfällen."], spec: null }],
    [{ name: "Erzmagier", ranks: 1, cost: 3, keystone: true, effects: ["+4 Intelligenz. Du teilst 103 % aus statt 100 %."], spec: null }, { name: "Zeitkrümmung", ranks: 1, cost: 3, keystone: true, effects: ["+3 Intelligenz. Dazu nutzt sich deine Ausrüstung im Bosskampf nur halb so stark ab."], spec: null }],
  ] },
  PRIESTER: { desc: "Intelligenz und Ausdauer - mit Keystones für Heilig und Schatten.", rows: [
    [{ name: "Gebet", ranks: 5, cost: 1, keystone: false, effects: ["+3 Intelligenz.", "+6 Intelligenz.", "+9 Intelligenz.", "+12 Intelligenz.", "+15 Intelligenz."], spec: null }, { name: "Glaubensstärke", ranks: 3, cost: 1, keystone: false, effects: ["+3 Ausdauer.", "+6 Ausdauer.", "+9 Ausdauer."], spec: null }],
    [{ name: "Feldscher", ranks: 3, cost: 1, keystone: false, effects: ["+2 Intelligenz, +1 Rüstung.", "+4 Intelligenz, +2 Rüstung.", "+6 Intelligenz, +3 Rüstung."], spec: null }, { name: "Schattenwort", ranks: 3, cost: 1, keystone: false, effects: ["Als Heiliger gehen 10 % mehr deiner Intelligenz in Schaden statt in Heilung.", "Als Heiliger gehen 20 % mehr deiner Intelligenz in Schaden statt in Heilung.", "Als Heiliger gehen 30,0 % mehr deiner Intelligenz in Schaden statt in Heilung."], spec: "HEILIG" }, { name: "Lichtschild", ranks: 3, cost: 1, keystone: false, effects: ["+4 Intelligenz im Bosskampf.", "+8 Intelligenz im Bosskampf.", "+12 Intelligenz im Bosskampf."], spec: null }],
    [{ name: "Inbrunst", ranks: 1, cost: 3, keystone: true, effects: ["+16 Intelligenz, -6 Ausdauer. Mehr Intelligenz, aber du fällst früher."], spec: null }, { name: "Feldlazarett", ranks: 1, cost: 3, keystone: true, effects: ["+3 Intelligenz. Als Heiliger heilst du 125 %, verstärkst aber nur 96 %."], spec: "HEILIG" }, { name: "Schattenschleier", ranks: 1, cost: 3, keystone: true, effects: ["-3 Intelligenz, +10 Ausdauer."], spec: "SCHATTEN" }, { name: "Andacht", ranks: 3, cost: 1, keystone: false, effects: ["+1 Intelligenz, +1 Ausdauer, +1 Rüstung.", "+2 Intelligenz, +2 Ausdauer, +2 Rüstung.", "+3 Intelligenz, +3 Ausdauer, +3 Rüstung."], spec: null }],
    [{ name: "Pilgerschaft", ranks: 3, cost: 1, keystone: false, effects: ["+5 Intelligenz in Abenteuern und bei Überfällen.", "+10 Intelligenz in Abenteuern und bei Überfällen.", "+15 Intelligenz in Abenteuern und bei Überfällen."], spec: null }],
    [{ name: "Märtyrer", ranks: 1, cost: 3, keystone: true, effects: ["+3 Intelligenz. Als Heiliger verstärkst du die Gruppe 124 %, teilst selbst aber nur noch 70 % aus."], spec: "HEILIG" }, { name: "Kampfprediger", ranks: 1, cost: 3, keystone: true, effects: ["+9 Intelligenz. Als Heiliger gehen 50 % deiner Intelligenz in Schaden statt 30 %."], spec: "HEILIG" }, { name: "Heiliger", ranks: 1, cost: 3, keystone: true, effects: ["+3 Intelligenz. Dazu 10 % mehr Erfahrung aus Kämpfen."], spec: null }, { name: "Schattengestalt", ranks: 1, cost: 3, keystone: true, effects: ["+4 Intelligenz. Du teilst 103 % aus statt 100 %."], spec: "SCHATTEN" }],
  ] },
};

// The page's own labels for a row without points yet and the two spec classes.
const TALENT_TITLE = { 0: "Ab Anfang" };
const TALENT_SPECS = { KRIEGER: ["SCHUTZ", "WAFFEN"], PRIESTER: ["HEILIG", "SCHATTEN"] };

function talentCell(t, inSpec) {
  const { name, ranks, cost, keystone, effects, spec } = t;
  const effect = ranks === 1 ? effects[0] : `${effects[0].replace(/\.$/, "")} je Rang, am Ende ${effects[ranks - 1].replace(/\.$/, "")}.`;
  return el("div", { class: keystone ? "tl key" : "tl", title: effects.map((f, i) => `Rang ${i + 1}: ${f}`).join("\n") },
    el("div", { class: "tn" }, el("b", {}, name), el("span", { class: "tc" }, `${spec && !inSpec ? `nur ${specLabel(spec)} | ` : ""}${keystone ? "Keystone | " : ""}${cost} ${cost === 1 ? "Punkt" : "Punkte"} | ${count(ranks, "Rang", "Ränge")}`)),
    el("div", { class: "te" }, effect));
}

export function viewTalents() {
  const box = el("div");
  let cls = Object.keys(TALENT_TREES)[0];
  const tree = (title, desc, rows, spec) => card(title, ...(desc ? [el("p", { class: "note" }, desc)] : []),
    ...rows.map((talents, i) => [i, talents.filter((t) => !spec || t.spec == null || t.spec === spec)]).filter(([, ts]) => ts.length).map(([i, ts]) =>
      el("div", { class: "trow" }, el("div", { class: "tg" }, `Reihe ${i + 1}`, el("small", {}, i ? `ab ${5 * i} Punkten` : TALENT_TITLE[0])),
        el("div", { class: "tcells" }, ...ts.map((t) => talentCell(t, !!spec))))));
  const show = () => {
    const { desc, rows } = TALENT_TREES[cls];
    const specs = TALENT_SPECS[cls] || [];
    box.replaceChildren(...(specs.length ? specs.map((k, n) => tree(`${classLabel(cls)} - ${specLabel(k)}`, n ? "" : desc, rows, k)) : [tree(classLabel(cls), desc, rows, "")]),
      el("p", { class: "note" }, "Jede Reihe öffnet sich, wenn du in der Klasse 5 Punkte mehr verteilt hast. Keystones kosten 3 Punkte, alle anderen 1 Punkt je Rang. Fahre über ein Talent, um alle Ränge zu sehen." + (specs.length ? " Talente, die beide Spezialisierungen sehen, stehen in beiden Bäumen." : "")));
  };
  show();
  return [el("div", { class: "head" }, el("h1", {}, "Talentbäume"),
    seg(Object.keys(TALENT_TREES).map((k) => [k, classLabel(k)]), cls, (k) => { cls = k; show(); })), box];
}
