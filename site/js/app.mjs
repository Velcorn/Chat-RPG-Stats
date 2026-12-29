// Shared helpers for the dashboard: element building, German formatting, tables, help,
// CSV export and the pure logic of the daily snapshots (ranking comparison, class/spec/guild
// trends). Everything user visible stays German; the module touches the DOM only inside its
// functions, so the node tests can import the formatting and comparison logic directly.

export const $ = (id) => document.getElementById(id);
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null) continue;
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of children.flat()) if (c != null) node.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return node;
}
export const fmtInt = (n) => n == null ? "-" : Math.round(n).toLocaleString("de-DE");
export const fmtDec = (n, d = 1) => n == null ? "-" : n.toLocaleString("de-DE", { maximumFractionDigits: d });
export const count = (n, one, many) => `${fmtInt(n)} ${n == 1 ? one : many}`;  // count(1, "Punkt", "Punkte") -> "1 Punkt"
// Every amount in silver (never gold), with the German thousands separator: 1234 -> "1.234".
export const fmtSilver = (s) => s == null ? "-" : fmtInt(s);
export const signed = (n, d = 0) => n == null ? "-" : (n > 0 ? "+" : "") + (d ? fmtDec(n, d) : fmtInt(n));
export const TZ = "Europe/Berlin";  // the game runs on Berlin time, whatever device views the page
export const fmtTime = (t) => new Date(t * 1000).toLocaleString("de-DE", { timeZone: TZ, weekday: "short", day: "2-digit",
  month: "2-digit", hour: "2-digit", minute: "2-digit" });
export const fmtSince = (t) => new Date(t * 1000).toLocaleString("de-DE", { timeZone: TZ, day: "2-digit", month: "2-digit",
  year: "numeric", hour: "2-digit", minute: "2-digit" }) + " Uhr";
export const fmtClock = (t) => new Date(t * 1000).toLocaleTimeString("de-DE", { timeZone: TZ, hour: "2-digit", minute: "2-digit" });
export const iso = (s) => s ? Date.parse(s) / 1000 : null;
export const pct = (a, b) => b ? `${fmtDec(100 * a / b, 0)} %` : "-";
// The Berlin calendar day of a Unix second, as YYYY-MM-DD (also the date part of CSV filenames).
export const berlinDay = (t) => new Date(t * 1000).toLocaleDateString("sv-SE", { timeZone: TZ });
export const GAME = "https://rpg.sola.rip";
export const gameLink = (path, text) => el("a", { href: GAME + path, target: "_blank", rel: "noopener" }, text);

export const CLASS_LABELS = { KRIEGER: "Krieger", SCHURKE: "Schurke", JAEGER: "Jäger", MAGIER: "Magier", PRIESTER: "Priester" };
export const SPEC_LABELS = { SCHUTZ: "Schutz", WAFFEN: "Waffen", MEUCHELN: "Meucheln", TAEUSCHUNG: "Täuschung",
  TREFFSICHERHEIT: "Treffsicherheit", TIERHERRSCHAFT: "Tierherrschaft", FEUER: "Feuer", FROST: "Frost",
  HEILIG: "Heilig", SCHATTEN: "Schatten" };
export const classLabel = (c) => CLASS_LABELS[c] || c || "-";
export const specLabel = (s) => SPEC_LABELS[s] || s || "-";

export function card(title, ...body) { return el("section", { class: "card" }, title ? el("h2", {}, title) : null, ...body); }
export function delta(n, d = 0) { return el("span", { class: n > 0 ? "up" : n < 0 ? "down" : "muted" }, signed(n, d)); }
export function playerLink(r) { return el("a", { href: `#/spieler/${r.login}` }, r.name || r.login); }
// Columns: `num` right-aligned, `sm: false` hidden on a phone, `short` the heading on a phone (the long one is the
// tooltip), `stick` stays in view while the table scrolls sideways (several may; none given: the first column that is
// no number and no rank).
export function table(cols, rows, opts = {}) {
  const saved = getMe();
  const first = cols.findIndex((c) => !c.num && c.label !== "#");
  const pinned = cols.some((c) => c.stick) ? cols.map((c) => !!c.stick) : cols.map((_, i) => i === first);
  const cls = (c, i) => [c.num ? "num" : "", c.sm === false ? "hide-sm" : "", pinned[i] ? "stick" : ""].filter(Boolean).join(" ") || null;
  const head = (c) => c.short ? [el("span", { class: "lg" }, c.label), el("span", { class: "st" }, c.short)] : c.label;
  const box = el("div", { class: "wide-table" }, el("table", { class: opts.cards ? "cards" : null },
    el("thead", {}, el("tr", {}, cols.map((c, i) => el("th", { class: cls(c, i), title: c.title || (c.short ? c.label : null) }, head(c))))),
    el("tbody", {}, rows.map((r) => el("tr", { class: saved && r.login === saved ? "mine" : null }, cols.map((c, i) => el("td", { class: cls(c, i), "data-label": c.short || c.label }, c.get(r))))))));
  // Pinned columns sit next to each other: each one starts where the pinned ones before it end.
  if (pinned.filter(Boolean).length > 1 && typeof requestAnimationFrame === "function") requestAnimationFrame(() => {
    const row = box.querySelector("tr");
    if (!row) return;
    let left = 0;
    cols.forEach((c, i) => {
      if (!pinned[i] || row.children[i].offsetParent === null) return;
      for (const tr of box.querySelectorAll("tr")) tr.children[i].style.left = `${left}px`;
      left += row.children[i].offsetWidth;
    });
  });
  return box;
}
export function seg(options, current, onPick) {
  const box = el("div", { class: "seg" });
  for (const [key, label] of options) {
    const b = el("button", { "aria-pressed": String(key === current) }, label);
    b.addEventListener("click", () => {
      for (const o of box.children) o.setAttribute("aria-pressed", String(o === b));
      onPick(key);
    });
    box.append(b);
  }
  return box;
}
// A short explanation beside a heading or control: the same tag pill the tables use, with the text as tooltip
// (on a phone the tap shows it in the bubble at the bottom).
export function help(text) {
  return el("span", { class: "tag help", title: text, "data-tip": text, tabindex: "0", "aria-label": "Hilfe" }, "?");
}

// "Das bin ich": the player's login stays in this browser only (localStorage, never sent anywhere).
export const ME_KEY = "chat-rpg-me";
export function getMe() { try { return localStorage.getItem(ME_KEY) || ""; } catch { return ""; } }
export function setMe(login) { try { if (login) localStorage.setItem(ME_KEY, login); else localStorage.removeItem(ME_KEY); } catch { /* no storage: the button does nothing */ } }

// ---- CSV export (client-side) ----
// UTF-8 with BOM so Excel reads it, ";" as separator, decimal comma, ISO dates, and fields with
// ; " or a line break quoted with doubled inner quotes. `rows` are arrays of cells: string, number,
// Date or null.
export function csvString(headers, rows) {
  const cell = (v) => {
    if (v == null) return "";
    let s;
    if (v instanceof Date) s = berlinDay(v.getTime() / 1000);
    else if (typeof v === "number") s = Number.isInteger(v) ? String(v) : v.toLocaleString("de-DE", { maximumFractionDigits: 6 });
    else {
      s = String(v);
      // Spreadsheet importers may discard leading whitespace before a formula.
      if (/^[\s\p{Cc}\p{Cf}]*[=+@＝＋＠－-]/u.test(s)) s = "'" + s;
    }
    return /[";\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const line = (r) => r.map(cell).join(";");
  return "﻿" + [line(headers), ...rows.map(line)].join("\r\n");
}
// Builds the file and offers it as a download (browser only; in node it just returns the text for the tests).
export function exportCsv(filename, headers, rows) {
  const text = csvString(headers, rows);
  if (typeof document === "undefined") return text;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  return text;
}
// A small pill for a card heading: downloads the rows shown by the card as a CSV file, with the
// German headers it names. The view passes the rows it currently shows, so every filter applies.
export function csvButton(filename, headers, rows) {
  const b = el("button", { class: "pill csv", type: "button",
    title: "Diese Tabelle als CSV-Datei: Semikolon als Trenner, ISO-Datum, deutsche Zahlen" }, "CSV");
  b.addEventListener("click", () => exportCsv(filename, headers, rows));
  return b;
}

// ---- Zeitvergleich and trends: pure logic on daily.json day entries ----
// A day entry: {date: "YYYY-MM-DD", ts, runs, players, aw_top, kk_top, aw_cutoff, kk_cutoff,
// classes_active, specs_active, cls_by_level, guild_counts}; a top row: [login, value, cls, spec, guild, lvl].

// One top list ([login, value, cls, spec, guild, lvl], best first) as a map login -> {rank, value, ...}.
export function topMap(rows) {
  const out = new Map();
  for (const [login, value, cls, spec, guild, lvl] of rows) {
    if (!login || out.has(login)) continue;
    out.set(login, { login, rank: out.size + 1, value, cls, spec, guild, lvl });
  }
  return out;
}
// A past day against a newer one: the rows keep every player of the newer day in its order, with the
// movement since the past day (positive: climbed), plus who joined (entry) and who left (exits).
export function compareDays(prevRows, nowRows) {
  const prev = topMap(prevRows), now = topMap(nowRows);
  const rows = [];
  for (const n of now.values()) {
    const p = prev.get(n.login);
    rows.push({ ...n, prev_rank: p ? p.rank : null, prev_value: p ? p.value : null,
      delta: p ? p.rank - n.rank : null, entry: !p });
  }
  const exits = [];
  for (const p of prev.values()) {
    if (!now.has(p.login)) exits.push({ ...p, now_rank: null, delta: null, entry: false, exit: true });
  }
  return { rows, entries: rows.filter((r) => r.entry).length, exits };
}
// "Tage in den Top 100": how many collected days up to `to` (the newest day when omitted) show the
// player in that metric's top list.
export function daysInTop(days, metric, login, to = null) {
  const key = metric === "kk" ? "kk_top" : "aw_top";
  let n = 0;
  for (const d of days) {
    if (to && d.date > to) break;
    if ((d[key] || []).some((row) => row[0] === login)) n++;
  }
  return n;
}
// The last collected day at or before `date` ("YYYY-MM-DD"), or null when the data starts later.
export function dayAt(days, date) {
  let out = null;
  for (const d of days) {
    if (d.date > date) break;
    out = d;
  }
  return out;
}
const dateMinus = (date, days) => new Date(Date.parse(date + "T12:00:00Z") - days * 86400000).toISOString().slice(0, 10);
export const medianOf = (values) => {
  if (!values.length) return null;
  const s = [...values].sort((a, b) => a - b);
  return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2;
};

// The class, spec or guild shares of one bracket (the active players or the top n of a metric's
// day list) and their change against a day `span` days back ("season": the first collected day).
// Rows: {key, n, n_then, pct, pct_then, pp} plus `lvl` (the median level of the bracket's rows of
// that key; from cls_by_level for the active players) and `guilds` (how many guilds the key's top
// rows spread over). `then` stays null while the data does not reach back that far.
export function topTrend(days, { metric = "aw", bracket = null, span = 7, kind = "class", guild = null,
  knownOnly = false } = {}) {
  if (!days.length) return { now: null, then: null, rows: [] };
  const nowDay = days[days.length - 1];
  const thenDay = span === "season" ? days[0]
    : dayAt(days, dateMinus(nowDay.date, span));
  const hasThen = thenDay && thenDay.date !== nowDay.date;
  const keyOf = metric === "kk" ? "kk_top" : "aw_top";
  const pick = (row) => kind === "class" ? row[2] || "UNBEKANNT"
    : kind === "spec" ? `${row[2] || "UNBEKANNT"}/${row[3] || "UNBEKANNT"}`
    : row[4] || null;
  // "Known" leaves the unknown out of keys and totals (the old static table's rule). It only ever
  // applies to the active circle - the top lists count every row they have.
  const known = (key) => kind === "spec" ? !key.startsWith("UNBEKANNT/") && !key.endsWith("/UNBEKANNT")
    : key !== "UNBEKANNT";
  const activeTable = kind === "class" ? "classes_active" : kind === "spec" ? "specs_active" : "guild_counts";
  const activeOf = (day) => {
    const counts = new Map(Object.entries(day[activeTable] || {}));
    return knownOnly ? new Map([...counts].filter(([key]) => known(key))) : counts;
  };
  // The active levels arrive counted per class and level; spread them into one array for one median.
  const levelTable = (day) => (kind === "spec" ? day.spec_by_level : day.cls_by_level) || {};
  const activeLevels = (day) => Object.fromEntries(Object.entries(levelTable(day)).map(([cls, byLevel]) =>
    [cls, Object.entries(byLevel).flatMap(([lvl, n]) => Array(Number(n)).fill(Number(lvl)))]));

  const tally = (source, pickRow) => {
    const counts = new Map();
    for (const row of source) {
      const key = pickRow(row);
      if (key == null) continue;
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    return counts;
  };
  let nowCounts, thenCounts, nowLvls, nowGuilds, activeCounts;
  if (bracket == null) {  // the active players: the day's own aggregates
    nowCounts = activeOf(nowDay);
    thenCounts = hasThen ? activeOf(thenDay) : null;
    nowLvls = kind === "class" || kind === "spec" ? activeLevels(nowDay) : {};
    nowGuilds = {};
    activeCounts = nowCounts;
  } else {
    // A guild filter keeps only that guild's rows of the bracket: the top lists carry the guild per
    // row, the active aggregates have no class split per guild.
    const nowRows = (nowDay[keyOf] || []).slice(0, bracket).filter((row) => !guild || row[4] === guild);
    const thenRows = hasThen ? (thenDay[keyOf] || []).slice(0, bracket).filter((row) => !guild || row[4] === guild) : [];
    nowCounts = tally(nowRows, pick);
    thenCounts = hasThen ? tally(thenRows, pick) : null;
    if (kind !== "guild") {
      nowLvls = {};
      nowGuilds = {};
      for (const row of nowRows) {
        const key = pick(row);
        if (key == null) continue;
        if (row[5] != null) (nowLvls[key] ??= []).push(row[5]);
        if (row[4]) (nowGuilds[key] ??= new Set()).add(row[4]);
      }
      activeCounts = activeOf(nowDay);  // the population every top circle is measured against
    }
  }
  const total = [...nowCounts.values()].reduce((a, b) => a + b, 0);
  const totalThen = thenCounts ? [...thenCounts.values()].reduce((a, b) => a + b, 0) : null;
  const activeTotal = activeCounts ? [...activeCounts.values()].reduce((a, b) => a + b, 0) : null;
  const spreadNow = activeLevels(nowDay);
  const lvlActiveOf = (key) => {
    if (kind === "guild") return null;
    return spreadNow[key]?.length ? medianOf(spreadNow[key]) : null;
  };
  // Expected counts if each eligible top player's level drew from that level's active mix.
  const levels = levelTable(nowDay), totals = new Map(), matched = new Map(), expected = new Map();
  for (const counts of Object.values(levels)) for (const [level, n] of Object.entries(counts))
    totals.set(level, (totals.get(level) || 0) + n);
  if (bracket != null && kind !== "guild") for (const row of (nowDay[keyOf] || []).slice(0, bracket)) {
    const level = String(row[5]), key = pick(row);
    if ((guild && row[4] !== guild) || !known(key) || !totals.has(level)) continue;
    matched.set(key, (matched.get(key) || 0) + 1);
    for (const [group, counts] of Object.entries(levels))
      expected.set(group, (expected.get(group) || 0) + (counts[level] || 0) / totals.get(level));
  }
  const keys = new Set([...nowCounts.keys(), ...(thenCounts?.keys() || [])]);
  const rows = [...keys].map((key) => {
    // A key missing on either side counts as zero there; null only while there is no then day at all.
    const n = nowCounts.get(key) || 0, nThen = thenCounts ? (thenCounts.get(key) || 0) : null;
    const share = total ? 100 * n / total : null, shareThen = totalThen ? 100 * nThen / totalThen : null;
    const nActive = activeCounts?.get(key) ?? null;
    const shareActive = activeTotal && nActive != null ? 100 * nActive / activeTotal : null;
    return { key, n, n_then: nThen,
      pct: share == null ? null : Math.round(share * 10) / 10,
      pct_then: hasThen && shareThen != null ? Math.round(shareThen * 10) / 10 : null,
      pp: hasThen && share != null && shareThen != null ? Math.round((share - shareThen) * 10) / 10 : null,
      n_active: nActive,
      pct_active: bracket == null ? (share == null ? null : Math.round(share * 10) / 10)
        : shareActive == null ? null : Math.round(shareActive * 10) / 10,
      matchedFactor: expected.get(key) ? Math.round(100 * (matched.get(key) || 0) / expected.get(key)) / 100 : null,
      factor: bracket == null || share == null || !shareActive ? null
        : Math.round(100 * share / shareActive) / 100,
      lvl: nowLvls?.[key]?.length ? medianOf(nowLvls[key]) : null,
      lvl_active: lvlActiveOf(key),
      guilds: nowGuilds?.[key] ? nowGuilds[key].size : null };
  }).sort((a, b) => b.n - a.n || String(a.key).localeCompare(String(b.key)));
  return { now: nowDay.date, then: hasThen ? thenDay.date : null, rows };
}

// The same counts as `topTrend`, but one row per collected day and group (ascending): the day-by-day
// CSV behind the trends card. `pct` is the share of that day's circle, `lvl` the day's median level
// (of the bracket rows; for the active circle from cls_by_level, a spec at its class's value).
export function trendDays(days, { metric = "aw", bracket = null, kind = "class", guild = null, knownOnly = false } = {}) {
  const keyOf = metric === "kk" ? "kk_top" : "aw_top";
  const pick = (row) => kind === "class" ? row[2] || "UNBEKANNT"
    : kind === "spec" ? `${row[2] || "UNBEKANNT"}/${row[3] || "UNBEKANNT"}`
    : row[4] || null;
  const known = (key) => kind === "spec" ? !key.startsWith("UNBEKANNT/") && !key.endsWith("/UNBEKANNT")
    : key !== "UNBEKANNT";
  const spread = (day) => Object.fromEntries(Object.entries((kind === "spec" ? day.spec_by_level : day.cls_by_level) || {}).map(([cls, byLevel]) =>
    [cls, Object.entries(byLevel).flatMap(([lvl, n]) => Array(Number(n)).fill(Number(lvl)))]));
  const out = [];
  for (const day of days) {
    let counts, lvls;
    if (bracket == null) {
      const table = kind === "class" ? "classes_active" : kind === "spec" ? "specs_active" : "guild_counts";
      counts = new Map(Object.entries(day[table] || {}));
      if (knownOnly) counts = new Map([...counts].filter(([key]) => known(key)));
      const levels = spread(day);
      lvls = new Map([...counts.keys()].map((key) => {
        return [key, levels[key]?.length ? medianOf(levels[key]) : null];
      }));
    } else {
      const rows = (day[keyOf] || []).slice(0, bracket).filter((row) => !guild || row[4] === guild);
      counts = new Map();
      const levelRows = Object.create(null);
      for (const row of rows) {
        const key = pick(row);
        if (key == null) continue;
        counts.set(key, (counts.get(key) || 0) + 1);
        if (row[5] != null) (levelRows[key] ??= []).push(row[5]);
      }
      lvls = new Map([...counts.keys()].map((key) =>
        [key, levelRows[key]?.length ? medianOf(levelRows[key]) : null]));
    }
    const total = [...counts.values()].reduce((a, b) => a + b, 0);
    for (const [key, n] of counts) {
      out.push({ date: day.date, key, n, pct: total ? Math.round(100 * 10 * n / total) / 10 : null,
        lvl: lvls.get(key) ?? null });
    }
  }
  return out;
}

// Coming back to the tab is the update moment: true when the data is older than `gap` seconds.
export const needsReturnRefresh = (lastLoad, now, gap = 600) => lastLoad > 0 && now - lastLoad > gap;
