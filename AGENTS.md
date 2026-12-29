# Working on Chat-RPG-Stats (for coding agents)

Public, read-only stats dashboard for the Twitch chat RPG at rpg.sola.rip. Season 1 is collected since its start (2026-12-09 16:00 Berlin
time, `seasons.STARTS`). The Beta archive freezes data commit `c570cce3`, the first snapshot with
the final boss win (2026-10-28 18:15:54 Berlin time).
See README.md (German) for what the dashboard shows and docs/funktionsweise.md for how it collects and calculates.

## Principles

- **Read-only, public data only.** No login, no cookies, never anything but GETs. Nothing automated in the game or chat.
  One more exception, by the user's decision (11.12.2026): the Season 1 forms table (`#/spiel/formen`) shows item stats seen on the market. The collector still never logs in: a finished file `item_forms.json` (stats only: no prices, ids, names or times) arrives on the host-written `items` branch (frozen since 2026-12-15: no more updates, the page says so), the workflow clones it, `build.clean_item_forms` re-validates it with a whitelist and publishes `data/item_forms.json`; the footer says so. Never add prices or any listing detail to it. One exception, by the user's decision (09.10.2026): the static item form table (`FORMS`, `#/spiel/formen`) was checked once by hand against
  market listings read with a login. Nothing in the collector uses a login.
- **Keep requests low.** One collector for everyone; visitors only read the published files. Don't add endpoints or
  per-player requests without need; the watchlist is capped (opt-in for players; the channel owners are on it by default). The board's top 100 also get the watchlist data, but in one pass a day, on the first run of the day (`TOP_WATCH`, about 100 requests after midnight; the operator's decision, 09.10.2026); since 0.26.0 also in every run those whose board score no longer matches the gear sum of their last profile (`collect.slot_sum`, about 6 a run; the operator's decision, 11.10.2026). The site's operator can ask us to stop at any time.
- **No activity logs per player.** Store values and their changes (gear, silver, stat totals), never a player's
  individual quests or fights with times and channels: that would show when and where someone plays.
- The request table in docs/funktionsweise.md ("Anfragen") must match what `collect.snapshot` actually does.
- **Never mention the operator's other projects or accounts** anywhere (README, docs, page, changelog, comments, commit
  messages). This project stands on its own.

## How to work (Karpathy's guidelines)

1. **Think before coding.** State assumptions; if a request is ambiguous, ask. Check facts against the code and the
   live API (read-only GETs, sparingly).
2. **Simplicity first.** The least code that solves the problem. No speculative features.
3. **Surgical changes.** Touch only what the task needs; match the surrounding style.
4. **Goal-driven execution.** Turn the task into a checkable goal and verify it. For page changes, build and look at
   the page (desktop and phone width).

## Working style (all agents)

- **Headless browsers (Chrome, Playwright): one at a time, never more than 2.** This runs on a 16 GB home server without
  swap. Take screenshots one after another, never in a loop with `&`, always with `timeout 60`, and check afterwards
  that none is left (`pgrep -af ms-playwright`). On 2026-12-10, 18 parallel Chromes froze the whole server.
- Follow the task prompt (`.mockups/<task>.md`) step by step if there is one; don't widen scope, no drive-by refactors.
- Run the tests and ruff before reporting done; for page changes also check the page's script (`node --check` on the
  extracted `<script>`) and look at it built from real data.
- Report back briefly: files changed, test result, open questions. No full file dumps.
- Never print whole data files, `CHANGELOG.md`, logs or test output; use `head`, `tail -n 50`, `grep -n`. The data
  branch and `site/index.html` (~3,600 lines) are large: search them, don't open them whole.
- Don't commit or push unless the prompt says so; the orchestrating agent does that.

## Language

Everything users see is German (README, page, issue form, Action replies); code, comments and commits stay
English. Exception: badge labels and the names of workflows that show up in a badge are English (`coverage`, `collect`). Amounts in silver with the German thousands separator (`fmtSilver`), numbers with nouns via `count`. Plain
punctuation: `-` instead of dashes, `...` instead of the ellipsis character, `->` instead of arrows, straight quotes. The README and the page footer carry the vibe-coding notice (mostly AI-written, spot-checked);
keep it.

## After every change

1. `PYTHONPATH=src uv run python -m unittest discover tests` and `uv run ruff check` (the commit hook runs both; CI runs the same hooks plus coverage).
2. Keep the docs current in the same commit, so they never lag the code: README.md (short, for visitors: what the site
   shows, where the data comes from, watchlist, issues), docs/funktionsweise.md (request table, data flow, every
   calculation, setup and commands)
   and this file's map and facts. Grep them for every number, name and behaviour the change touches, removed things
   included. Operator details (timers, workflow plumbing) belong in docs/funktionsweise.md and this file, not the README.
3. If visitors notice a change, use CalVer YYYY.MM.DD, exactly one version per calendar day, without suffixes.
   The first change of a day sets today's version in `pyproject.toml`, runs `uv lock`, and starts that day's
   `CHANGELOG.md` entry (`## YYYY.MM.DD (DD.MM.YYYY)`). Further changes that day keep the version and append
   bullets to the same entry. Keep groups in this order: Neu, Verbessert, Oberfläche, Behoben, Inkompatibel,
   Geändert, Entfernt, Hinweis, then any additional groups. The changelog lists only visitor-facing changes.
   Historical references through 0.51.3 are old SemVer numbers and need no rewrite. No git tags.
4. Commit, push: `SSH_AUTH_SOCK=$XDG_RUNTIME_DIR/ssh-agent.socket git push`.

## Project map

Python modules live in `src/` (flat, no package; tests and tools need `PYTHONPATH=src`); `site/`, `tests/`, `docs/` stay at the top.

- `src/collect.py`: one run (about 17 requests plus one per new fight plus the profile sweep, ~55; two parts since 0.23.0: `--part core` is published first, `--part profiles` (`read_profiles`, `profiles_state`, record line `part: "profiles"`) runs in the workflow's second job and shows on the next run's page): `snapshot` (the requests), `state_from` (flat current state, incl. the watchlist's gear per slot), `record` (only the changes).
  Writes `data/days/YYYY-MM-DD.jsonl` (one line per run) and `data/state.json` on the `data` branch. The
  collector and build share `--season` paths in `src/seasons.py`. The live `season1` path is
  `data/collections/season1/`, with its own state and day files; both workflow jobs, the watchlist sync and the build
  use it. `seasons.STARTS` skips runs (no requests) before a season's start. Season 1 profiles have no attack/defense/
  support (the board keeps them as a mapping of the five stats): `profile_values`/`profile_details` add `lvl`, `cls`,
  `spec`, `attrs` (`ATTRS` order), `ilvl` to `details`; `watch_entry` keeps Season 1 pieces as `items` instead of the
  Beta `slots` (whose layout `observed`, `slot_sum` and the gear card compute with) plus `fp` (`board_fp`, the board
  entry at read time; a changed one makes a top profile due, at most `TOP_READS` a run); `guild_state` adds
  `buildings` and `tax`. The pages still show Beta views; a Season 1 rework can rebuild from the day files.
- `src/season_watch.py` and `.github/workflows/season-watch.yml`: check the public leaderboard, rules, and combat
  history once an hour (three requests) for the launch of Season 1. The main branch holds `watch/season_watch.json`
  and the first raw responses in `watch/season1_samples/`. The workflow reports the first signal on the `season-watch`
  issue and records its UTC time as `launched` (2026-12-01). Disabled since the cutover on 2026-12-09.
  `tests/test_season_watch.py` uses fixtures.
- `src/backfill.py` (2026.10.27): one-off, by hand: re-reads the reports of the last ~6 days for the pay spread (`pg`) and loot counts (`lt`), or with `--cx --season season1` (2026.12.10) the full class/spec sums (`cx`), or with `--met` mead rounds (`met`, including raids), into `days/<day>-backfill.jsonl` of the data branch (a `part: "backfill"` record `History` merges, not a run).
- `src/fightstats.py`: fight statistics for `summary.json` -> `stats` (death share in won fights and per fight (`fallen`), roles, mead rounds (`met` -> `mead` by kind and overall), power vs recommendation, hours, channels); only sums per fight, never per player; `payout`/`payout_rows`/`payout_csv`/`loot`/`loot_rows`/`loot_csv` (2026.10.27, the page Kämpfe > Beute from `collect.loot_digest` (`lt`): counts per fight, never who got what), `pooled` (2026.10.27, `collect.pay_group` keeps each fight's pay spread as `pg`, no names): the silver a fighter got per fight type (mean, std, variance, min, median, max) for the page Kämpfe > Auszahlung and `data/payout.csv|json`.
- `src/build.py`: replays the day files (`History`, incl. rules log and live share per channel), computes pace, player forecasts, peers, guild standing, fight odds, publishes `seasons.json` and immutable generated archives; writes
  `_site/data/changelog.json` (the site changelog parsed from `CHANGELOG.md`), `_site/data/summary.json`, `players.json` (search index), `builds.json` (every known split without names, for the build map), `timelapse.json` (`src/timelapse.py`: percentile curves and histogram shares every six hours, for everyone and each guild), `toplapse.json` (the top-100 board every two hours, `History.board_at`), `p/<login>.json` and (Season 1, `src/analytics.py`) `daily.json`. Since 2026.12.29 the Kampfkraft ranking (`power_board`) lists only verified KK (player currently in a guild with KK known; board-only and left-guild values are out, ties by silver then login), guild rows carry `kk_rank` (official total, then treasury, then name), `kk_sum` (verified member sum) and `kk_source`, the summary carries `patches`/`patch_stats` (markers from the rules log) and `freshness`, player pages carry `kk_verified`, `benchmarks` and `peer_growth`, and `main()` copies `site/js/*.mjs` into the output when present.
- `src/analytics.py` (2026.12.29): the Season 1 analytics behind `daily.json` (one self-contained compact snapshot per Berlin day: official AW top 100, verified KK top 100, class/spec/level/guild aggregates, coverage), `benchmarks`, `peer_growth`, `patches`/`patch_stats` and `freshness`.
- `src/limits.py` computes Season 1 `summary.boss_limits` for `#/kaempfe/grenze` from historical active status,
  guild, power and fight digests. Unbeaten bosses reuse `firstKillLimitCard` with the selected guild.
- `src/progress.py`: Season 1 `progress.json` holds Berlin-day level and class snapshots of currently active players,
  daily level gains, and fight counts by class and specialization from `collect.class_digest` (`cx`, no names; since 2026.12.10 each value is `[fighters, fallen, silver, with silver, damage, taken, healing, boosted]`, older ones only the first two; `fightstats.spec_rows` -> `summary.stats.specs` feeds the Season 1 card "Rollen und Spezialisierungen").
  It also holds watchlist item aggregates by slot and Berlin day, and current guild building levels, tax and recent
  level changes. The season UI shows these under Spiel > Stufen, Klassen and Gegenstände and Gilden > Vergleich.
- `site/index.html`: the whole dashboard (no build step; one `<script type="module">` importing `./js/app.mjs` and `./js/talents.mjs`; hash routes `#/<section>/<sub>` with sections `start` (default), `rangliste` (subs `ausruestungswert`, `umfeld`, `kampfkraft`, `aufsteiger`, `zeitvergleich` (2026.12.29, `viewCompare`: two `daily.json` days, AW or verified KK, movement, entries and exits, days in the top; not in the Beta archive), `zeitraffer`), `gilden` (subs `vergleich` (official Kampfkraft order with `kk_rank`/`kk_source`), `zeitraffer` + one per guild), `spiel` (subs `regeln` (rules, the measured rule changes and `patchStatsCard`), then Beta: `hoechstwerte` (`viewMax` best build per class from `TIER_FORMS`), `formen` (`viewForms`, static `FORMS` table), `spezial` (`viewSpecial`), `verbessern` (`viewUpgrade`); Season 1: `klassen` (with `trendsCard` on `daily.json`), `talente` (the trees plus the armor page, alias `ruestung`), `stufen`, `gegenstaende`, `formen`; the old subs `aenderungen`/`ausruestung`/`maximum` are `alias`es in `SECTIONS`); `RULE_GROUPS` and `CURRENT_RULE_GROUPS` hold the German rule names and help), `kaempfe` (subs incl. `grenze`, `beute` (loot and payout on one page, alias `auszahlung`), `letzte`; see `SECTIONS`: each sub
  page is a tab in the second row) and `#/changelog` (site changes, linked in the footer), `#/spieler/<login>`). The header carries the freshness chip (`freshChip`: last run, night pause, stale; a click runs `refreshData`, no polling, no archive requests) and most tables offer a CSV download (`csvButton`) of exactly the rows they show.
- `site/js/*.mjs` with `site/tests/*.mjs`: `app.mjs` holds the shared helpers (German formatting, `el`/`table`/`seg`/`help`, `csvString`/`exportCsv` with UTF-8 BOM, semicolon and ISO dates, and the `daily.json` logic `topMap`/`compareDays`/`daysInTop`/`dayAt`/`topTrend`) as pure functions, so `node --test site/tests/*.test.mjs` imports them directly; `talents.mjs` holds the structured `TALENT_TREES` and `viewTalents`. `src/build.py` copies `site/js` into every output, the Beta archive included, because the shared page imports the modules in every season.
- Guilds without members but with a treasury are read too (`collect.snapshot`); `build` keeps them out of `guilds` and only counts their boss results in `guild_boss`.
- `src/finale.py` (2026.10.25): the season review's story for `summary.json` -> `finale` and (2026.10.28) the credits film's data `summary.json` -> `abspann` (`overtakes`, `growth`, `builds`, `guild_gear`; played by `viewAbspann` in `site/index.html`); `finale` (`top_story`: highest score over time, who reached it first, who held it how long; `records`: donors, Kampfkraft), from `History` only.
- `src/archive.py`: at a season boundary, builds the final public dataset and copies it to `data/seasons/<id>/`, then updates `data/seasons.json`. It refuses to replace an existing archive and does not reset live collection state.
- Season UI: `DEFAULT_SEASON` in `site/index.html` is `"current"` (Season 1). The current view is the full dashboard
  once `summary.json` has a `board`; before the first run with players it shows only start, rules (Season 1 German
  labels and help) and changelog. The Beta item catalogs (`hoechstwerte`, `formen`, `spezial`, `verbessern`) stay
  archive-only (`isBetaView`); Season 1 has `klassen`, `talente`, `ruestung` (`viewArmor`, measured armor constants in
  `ARMOR_FIGHTS`, see docs), `stufen`, `gegenstaende` and `formen` instead. The ATK/DEF/SUP views (board columns, the player's split bars and build map,
  `roleMixCard`) and the Beta damage reduction curve (DEF, K 80) stay archive-only too. Beta routes, including shared player links and the season report, use the
  data in `data/seasons/beta/`. In Season 1, `gearHero` shows the Figur tile for players with a profile,
  with Kampfkraft beside the gear score, level and rank as pills, class and attributes when known. The site changelog uses the current build's `data/changelog.json`.
  The build publishes only the rules while the season's state has no `players`; it copies the archive from the data
  root. Season 1 has no default end date.
  The Beta cutoff is `seasons.BETA_END`. The build accepts `--season-end` in Unix seconds.
- `src/watchlist.py` + `watchlist.txt`: the list (channel owners by default, others opt-in), changed by the issue form via `.github/workflows/watchlist.yml`; below the marker line `collect.AUTO_MARK` the board's top 100, rewritten by `watchlist.sync` (`--sync`, a step of `collect.yml`) whenever they change. Only the part above the marker is read in every run.
- `collect.stat_digest`/`player_stats` (0.27.0): per fight the fighters counted by role and stat in steps of 10 (`sx`, no names), `fightstats.stat_curves` sums the won boss fights per boss for the Kampfkraft page.
- `fightstats.UPDATE` (04.10.2026, the story update) splits `eras.after`/`eras.before` for the fight pages.
- `tests/`: `test_collect.py`, `test_pipeline.py` (build), `test_analytics.py` (daily snapshots, verified KK and ties, guild order, benchmarks, patches, freshness, denominators), `test_kkgate.py` (the player page shows Kampfkraft only while in a guild), `test_fightstats.py`, `test_watchlist.py`, `test_timelapse.py`, `test_site.py` (the inline module script and every `site/js/*.mjs` parse with `node --check`; `node --test site/tests/*.test.mjs` runs when that dir exists).
- `docs/funktionsweise.md`: German detail: data flow, storage, watchlist, every calculation. README stays short.
- `.pre-commit-config.yaml` (prek: ruff, tests, hygiene, plain punctuation), `.github/workflows/ci.yml` (hooks + coverage; writes
  the coverage badge with `.github/badge.py` to the `badges` branch, don't commit there), `.github/dependabot.yml`.
- `.github/workflows/collect.yml` (`collect`): UTC fallback every 15 minutes from 08:00 to 22:45 plus 23:00 and 23:05, manual runs and Pages deployment on
  matching pushes. A failed deployment is retried once after 30 seconds. The host's systemd timer
  (`deploy/chat-rpg-stats-collect.{service,timer}`) dispatches it every 5 minutes from 08:55 to 00:05 Berlin time
  (183 runs a day). It pauses between seasons.

## Dashboard comparisons

- `build.py` reserves a full official board before estimating outside ranks. Keep the first five search index fields stable. The appended fields are 24-hour change, class and specialization. The site uses these for nearby ranks and group comparisons.
- `thresholds` compares current and prior-day scores. `slot_benchmarks` uses at least five other same-class profiles within three levels. `fightstats.comparisons` groups the same reports by day, week and season with separate payment and loot denominators. No additional collection requests.

## Game API facts

- Public without login: `/api/rules`, `/api/leaderboard?by=gear|gold&limit=100` (max 100; `silver` and `level` return
  the gear board), `/api/players/{login}`, `/api/guilds`, `/api/guilds/{login}` (all members with gear score and
  donations), `/api/combat/history` (last 20 fights, about a day), `/api/combat/history/{id}` (one fight: fighters with role and alive, `crowd.tally` and per-fighter damage/taken/healing/boosted summed per role (`rsum`), `guildName`/`summonedBy`/`guildOnly`/`treasuryChange` kept as `gn`/`by`/`go`/`gc` in the digest; `power`, `gearScore`, `averagePower`, `recommendedGear` are 0 there), `/api/combat?kompakt=true` (the fight the site still shows: average gear and power, recommendation, `battle`), `/api/channels` (with `chatMode`), `/api/rules`, `/api/compendium` (not read any more: the page showed what the game shows itself, removed in 0.22.0), `/api/guilds/first-kills` (once a day, `collect.first_kills_state`), the game's changelog (a JS literal in the `/changelog` page's script chunk, found via the entry script's router; `collect.read_changelog`, once a day, written by the build as `changelog.json`) (the trader endpoint is not used).
  `/api/market/board` needs a login (not used).
- The leaderboard lags the guild pages by a few minutes.
- `gearScore` on the guild pages (members, guild total) is Kampfkraft (gear plus `talentBonus`; measured 07.10.2026: gear 328, power 360) and the user finds it too unreliable to rank by. The plain gear score (atk + def + sup, equal to a profile's `gearScore`; Season 1: the sum of the five stats, `collect.attrs_score`, equal to the board's, checked 10.12.2026) comes from the board (top 100, its own value), the watchlist profiles and the collector's sweep (`sweep_batch`: a slice of ~1/60 of the active guild members off the board per run, from `/api/players/{login}`, cursor `sweep_after` in the state). It is `players[login]["gs"]` (history series `gs`); `gear` stays the Kampfkraft and also feeds `build.first_kill_limit` (guild `limit` and lazy `limits.json`), the guild totals and the player page's "power" row (Season 1: only while the player is in a guild, so the page agrees with the verified ranking). Inactive players are never read: no `gs`, no page, no rank. Rank, pace, risers, forecast and the guild average use `gs`. The fight pages' Kampfkraft is the fight's average `power` against the recommendation. Since 2026.12.29 the Kampfkraft ranking lists only verified members (currently in a guild with KK known; board-only and stale values out, ties by silver then login), and the guild comparison orders by the official total (ties: treasury, then name).
- Play window 7-24 Berlin time; nothing changes at night.
