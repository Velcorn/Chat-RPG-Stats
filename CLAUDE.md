@AGENTS.md

# Claude only (Chat-RPG-Stats)

Claude is the orchestrator: it plans, decides, reviews and talks to the user, and hands implementation work to Codex.

- **Codex:** multi-file implementation, page views from a mockup or screenshot, new tests, mechanical refactors.
  Task prompts go in `.mockups/<task>.md`.
- **Keep for myself:** decisions (what to collect and the request budget, what the page shows), README, docs and
  CHANGELOG wording, small one-file fixes where a prompt would cost more than the change, reviewing Codex's diff and
  screenshots, commits and pushes.

## Delegating to Codex (what works)

- Run `codex exec -s workspace-write -C . - < .mockups/<task>.md > .mockups/<task>.log 2>&1` from the repo root as
  ONE Bash call with `run_in_background: true`. `--full-auto` is rejected and fails silently, so check the log
  shortly after starting.
- `.mockups/` is in `.git/info/exclude`: prompts, logs, mockups and screenshots, never committed.
- The prompt names the real files, functions and CSS to reuse (views made from scratch look "off"), the exact
  output, the files it must not touch, the checks to run (tests, ruff, `node --check`), and "do not commit".
- Waiting: the harness re-invokes you when the background command exits; that is the done signal. Do NOT detach
  Codex with `( ... &)` or `nohup`, and do NOT poll the log with Monitor or a `tail | grep` loop (Codex prints
  `tokens used` and then its summary, so "last lines" never matches; a plain grep also matches the prompt Codex
  quotes into its log). Never wait on a process named "codex" (a helper process always matches). After the exit
  notice read only `tail -n 40` of the log. If the user asks for a status, check `tail -n 5` of the log first. Tell
  the user as soon as it is finished.
- Afterwards rerun tests, ruff and the script check yourself, build the site from real data and look at it (desktop
  and phone width); send UI screenshots to the user before committing.

## Tokens

- When a task is done (committed and pushed), suggest that the user runs `/clear` before the next, unrelated task.
  What the next session needs belongs in the docs, the CHANGELOG or memory, not only in this conversation.
- Pipe long output through `tail`/`grep`; read only the sections of `AGENTS.md`, the README and the docs you need.
