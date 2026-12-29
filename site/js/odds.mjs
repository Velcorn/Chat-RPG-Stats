import { el, fmtDec, fmtInt, seg, table, csvButton } from "./app.mjs";

export function wilson(k, n, z = 1.96) {
  if (!n) return [0, 100];
  const p = k / n, d = 1 + z * z / n, c = p + z * z / (2 * n), e = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n));
  return [100 * Math.max(0, (c - e) / d), 100 * Math.min(1, (c + e) / d)];
}

// The same boundaries drive table, chart and export. Keep the unrounded ratios until display.
export function oddsBins(odds, boss, step) {
  const edges = step === 5 ? [70, 80, 85, 90, 95, 100, 105, 110, 115, 120, 130, 140]
    : step === 20 ? [80, 100, 120]
    : Array.from({ length: 60 / step + 1 }, (_, i) => 80 + i * step);
  if (step === 2.5 || step === 10) edges.unshift(70);
  const bins = [null, ...edges].map((lo, i) => {
    const hi = edges[i];
    const label = lo == null ? `unter ${fmtDec(hi)} %` : hi == null ? `ab ${fmtDec(lo)} %`
      : `${fmtDec(lo)}–<${fmtDec(hi)} %`;
    return { label, n: 0, wins: 0, sum: 0, dead: 0, people: 0 };
  });
  odds.points.forEach(([ratio, won, name], i) => {
    if (boss && name !== boss) return;
    const idx = edges.findIndex((v) => ratio < v / 100);
    const row = bins[idx < 0 ? edges.length : idx];
    row.n++;
    row.wins += won;
    row.sum += ratio;
    const detail = odds.casualties[i];
    if (won && detail) {
      row.dead += detail[0];
      row.people += detail[1];
    }
  });
  return bins.filter((r) => r.n).map((r) => ({
    ...r, losses: r.n - r.wins, ratio: r.sum / r.n, rate: 100 * r.wins / r.n,
    interval: wilson(r.wins, r.n), fallen: r.people ? 100 * r.dead / r.people : null,
  }));
}

const pc = (v) => v == null ? "–" : `${fmtDec(v)} %`;
const bounds = (r) => `${fmtDec(r.interval[0])}–${pc(r.interval[1])}`;

function draw(box, rows, curve, { sv, niceTicks, placeTip }) {
  const w = Math.max(250, box.clientWidth), h = 220;
  const values = [...rows.map((r) => r.ratio), ...curve.map(([ratio]) => ratio), 1];
  const lo = Math.min(...values) - .035, hi = Math.max(...values) + .035;
  const x = (ratio) => 47 + (ratio - lo) / (hi - lo) * (w - 73);
  const y = (v) => 182 - v * 1.63;
  const svg = sv("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": "Siegquote nach Anteil der Empfehlung. Werte in der Tabelle." });
  const axis = sv("g", { class: "axis" });
  for (const v of [0, 25, 50, 75, 100]) axis.append(
    sv("line", { x1: 43, x2: w - 12, y1: y(v), y2: y(v), class: "gridline" }),
    sv("text", { x: 37, y: y(v) + 4, "text-anchor": "end" }, `${v} %`));
  for (const v of niceTicks(lo * 100, hi * 100, Math.max(2, Math.floor(w / 88)))) {
    if (v / 100 >= lo && v / 100 <= hi) axis.append(
      sv("text", { x: x(v / 100), y: 210, "text-anchor": "middle" }, pc(v)));
  }
  svg.append(axis, sv("line", { x1: x(1), x2: x(1), y1: 8, y2: 194, class: "mark ref" }));
  if (curve.length) {
    const path = (points, col) => points.map((p) => `${x(p[0])},${y(p[col])}`).join(" ");
    svg.append(sv("polygon", { points: `${path(curve, 2)} ${path([...curve].reverse(), 3)}`, class: "band", opacity: .16 }),
      sv("polyline", { points: path(curve, 1), class: "line fit" }));
  }
  const tip = el("div", { class: "tip" });
  for (const r of rows) {
    const dot = sv("circle", { cx: x(r.ratio), cy: y(r.rate), r: Math.min(11, 2 + Math.sqrt(r.n)),
      class: "odot b0", tabindex: 0, "aria-label": `${r.label}: ${r.wins} von ${r.n} gewonnen` });
    const show = () => {
      tip.replaceChildren(el("strong", {}, `${r.label}: ${r.wins}/${r.n} Siege`),
        el("span", {}, `${pc(r.rate)} · 95 %-Intervall: ${bounds(r)}`));
      placeTip(tip, x(r.ratio), w);
    };
    for (const event of ["pointerenter", "focus"]) dot.addEventListener(event, show);
    for (const event of ["pointerleave", "blur"]) dot.addEventListener(event, () => { tip.style.display = "none"; });
    svg.append(dot);
  }
  box.replaceChildren(svg, tip);
}

export function oddsExplorer(odds, helpers) {
  const basis = odds.basis === "gg" ? "Gruppenausrüstung (inkl. Met und Tränken)" : "Ø Kampfkraft (ohne Kampfboni)";
  const body = el("div", { class: "grid" });
  let step = 5, boss = "", frame;
  function render() {
    const rows = oddsBins(odds, boss, step);
    const { curve, targets } = boss ? odds.bosses[boss] : odds.model;
    const n = rows.reduce((sum, r) => sum + r.n, 0);
    const chart = el("div", { class: "chart" });
    const columns = [
      { label: "Empfehlung", get: (r) => r.label },
      { label: "Kämpfe", num: true, get: (r) => fmtInt(r.n) },
      { label: "Siege", num: true, get: (r) => fmtInt(r.wins) },
      { label: "Niederlagen", num: true, get: (r) => fmtInt(r.losses) },
      { label: "Siegquote", num: true, get: (r) => pc(r.rate) },
      { label: "95 %-Intervall", num: true, get: bounds },
      { label: "Gefallen", num: true, title: "Anteil gefallener Teilnehmer in Siegen mit Bericht", get: (r) => pc(r.fallen) },
    ];
    const grid = table(columns, rows);
    grid.querySelectorAll("tbody tr").forEach((tr, i) => tr.classList.toggle("muted", rows[i].n < 5));
    const csv = csvButton(`siegquote-${step}.csv`, ["Boss", "Messwert", "Bereich", "Kämpfe", "Siege", "Niederlagen",
      "Siegquote (%)", "95 % unten", "95 % oben", "Gefallen (%)"], rows.map((r) =>
      [boss || "Alle Bosse", basis, r.label, r.n, r.wins, r.losses, ...[r.rate, ...r.interval, r.fallen].map((v) => v == null ? null : +v.toFixed(2))]));
    body.replaceChildren(
      el("div", { class: "head" }, el("strong", {}, `${n} Bosskämpfe · letzte 30 Tage`), csv),
      el("div", { class: "note" }, `${basis} in Prozent der Empfehlung. Die gestrichelte Linie markiert 100 %. Größere Punkte stehen für mehr Kämpfe.`),
      chart,
      el("div", { class: "note" }, curve.length ? "Linie: geschätzte Siegchance aus Einzelkämpfen. Band: näherungsweises 95 %-Konfidenzintervall."
        : "Keine belastbare Kurve. Benötigt werden mindestens 20 Kämpfe, je 5 Siege und Niederlagen sowie unterschiedliche Gruppenstärken."),
      el("strong", {}, "Anteil der Empfehlung je Ziel-Siegquote (Schätzung)"),
      el("div", { class: "lapse-ctl" }, ...[50, 75, 90, 95, 99].map((v) =>
        el("span", {}, `${v} % → `, el("strong", {}, pc(targets[v]))))),
      el("div", { class: "note" }, "– = keine ausreichend belegte Schwelle. Nur bei steigendem Trend und genügend Kämpfen nahe der Schwelle. Keine Garantie."),
      el("div", { class: "scroll" }, grid),
      el("p", { class: "note" }, "Nur belegte Bereiche. Unter 5 Kämpfen sind Zeilen abgedunkelt. Intervalle: Wilson (95 %). Gefallen: Anteil der Teilnehmer in gewonnenen Kämpfen mit Bericht."));
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => draw(chart, rows, curve, helpers));
  }
  const picker = el("select", { "aria-label": "Boss auswählen", style: "max-width:100%",
    onchange: (e) => { boss = e.target.value; render(); } }, el("option", { value: "" }, "Alle Bosse"),
    ...Object.keys(odds.bosses).sort((a, b) => a.localeCompare(b, "de")).map((name) => el("option", { value: name }, name)));
  render();
  return el("section", { class: "card grid" }, el("h2", {}, "Siegquote nach Abstand zur Empfehlung"),
    el("div", { class: "lapse-ctl" }, picker, seg([2.5, 5, 10, 20].map((v) => [v, pc(v)]), step, (v) => { step = v; render(); })), body);
}
