# Operator guide · CMD, VS Code and AI review

## Local checks on 27 Dec 2026

CMD resolved Codex CLI 0.180.0, signed in with ChatGPT, VS Code, Git 2.52.0, Python 3.12.0 and uv 0.11.5. The ordinary VS Code extension list includes Anthropic Claude Code. The local FCC listener on 127.0.0.1 port 8082 answered its status check with HTTP 200. Yesterday's setup record reported NVIDIA NIM serving Nemotron through that extension. Today's status check does not establish fresh inference or the active model. No paid prompt was sent to either external assistant. No Claude, Gemini or GitHub CLI was found on CMD PATH. The workflow does not require them. Gemini AI Pro availability is user-reported.

## CMD workflow

1. Follow [Start here](../START-HERE.md) in normal VS Code. Keep the Explorer open and put the terminal below the editor. Use a second Command Prompt for independent checks. Open Markdown Preview with Ctrl+Shift+V. VS Code Source Control shows the pending changes. Before the first commit, open untracked files directly because ordinary Git diff omits them.
2. For read-only analysis run `codex -s read-only -a on-request`. Enter `/plan` **inside Codex**. Review assumptions, scope, expected failures and review gates. A chat mode and filesystem permissions are separate controls. Check [Codex commands](https://developers.openai.com/codex/cli/slash-commands/) if the menu changes.
3. After the owner explicitly starts the build, exit the read-only session and run `codex -s workspace-write -a on-request` from the same directory. Use normal implementation mode. Prompt for one approved milestone. Keep terminal approvals visible. Never run two writers in the same tree. This guide does not change user-level configuration.
4. In the second CMD run `git status --short`, `git diff --stat` and `git diff --check`. Inspect new files separately. After a baseline commit use `codex review --uncommitted` for pending changes or `codex review --commit HEAD` for the latest checkpoint. For a final local branch review use `codex review --base BASE_SHA` with the actual baseline ID substituted. Exclude reserved prices by keeping them outside the tree until the release gate. Review access to data after release should be deliberate.
5. If a session ends, inspect the checkpoint and current Git status first. Use `codex resume` to choose the right session or start fresh with the recovery prompt. Never assume the prior terminal's working directory, unsaved choices or access mode survived.

### Copyable requests

**Plan mode before a change**

> Read AGENTS.md and the current checkpoint. In read-only mode, explain the next milestone, its file boundaries, a likely failure and the exact acceptance check. Identify any conflict with the official brief. Wait before editing.

**Implementation after authorization**

> Implement only the approved milestone named in docs/HANDOFF.md. Show me the failing test, the smallest change, then passing evidence. Explain the data flow and the diff in plain language. Update the checkpoint and AI log. Stop before opening a reserved block, publishing or changing scope.

**Independent audit**

> Review only the supplied diff and synthetic examples. Trace one normal fill and one opening gap by hand. Prioritize future information, duplicate exits, risk limits and accounting. For every issue give severity, file and line, counterexample, expected behavior and a regression test. Separate verified defects from questions. Make no edits.

**After a token limit or interrupted session**

> Read AGENTS.md, docs/HANDOFF.md and the referenced milestone only. Check the working tree and last test receipt. State what is verified, what remains unverified, which data blocks are sealed and the smallest safe next action. Do not replay the first final run or overwrite evidence.

## Who does what

| Stage | Mode and skill | Responsibility and handoff |
|---|---|---|
| Brief and design | Codex Plan, writing-plans, PDF, web research | Map requirements to named tests. Use original docs for uncertain claims. Log assumptions and tradeoffs |
| Build | Codex normal mode, executing-plans and test-driven-development | Own code and integration. One task at a time. Keep financial logic together and changes small |
| Failure | Codex analysis, systematic-debugging | Reproduce with a minimal fixture, isolate cause, add failing regression, fix and rerun |
| At T4 | Claude Code extension through FCC, Plan or read-only review if available | Independently calculate the hand worksheet and look for ordering defects. Return findings only. Use synthetic inputs, no release data |
| At T6 | Gemini web, reasoning or ordinary text chat | Review a sanitized rubric and draft walkthrough as a skeptical interviewer. Identify missing evidence and ask three hard questions. No CLI or API key assumed |
| At T7 and T9 | Codex review, receiving-code-review and verification-before-completion | Reproduce each finding. Record accepted/rejected suggestions and why. Check the whole branch and fresh run |
| At T10 | Computer Use in Chrome and PDF skill | Check keyboard navigation, offline report, single printed page and recording playback |
| At T11 | Git and GitHub connector if authorized | Verify exact destination, accessible commit and links. Preserve submission evidence privately |

**When assistants are limited.** Codex can complete the whole project. If usage becomes scarce, reserve Codex for execution order, risk and final checks. Give Claude Code only a bounded synthetic review. If an implementation handoff is explicitly approved, pause Codex writing, assign only one test file such as tests/test_metrics.py, inspect the diff before resuming, and never let both write. Gemini can explain confusing formulas or challenge the demo in a short chat. A subscription does not establish API credits or CLI availability. No automatic delegation, switching or background agent is configured.

Before crediting NVIDIA in the final log, send a harmless unique test in the extension during the approved workflow and check that the matching local FCC request reports the NVIDIA provider and model. Record only provider, model and outcome. The extension's model label alone is insufficient. If it fails, skip it. Never share full logs, environment variables, private links, tokens or reserved prices with any reviewer. Use only sanitized material authorized for that service.

### Suggested reviewer prompts

**Claude Code / NVIDIA**

> Work from this synthetic example only. Capital 100000, decision close 100, cap 102, four percent stop, 0.5 percent trade risk, 20 percent exposure and 10 bps per side. Derive integer size, net loss for a touch at 96, and net loss if the next session opens at 90. Explain how a pending signal exit changes the sale count. Give no code.

**Gemini**

> Act as a recruiter reviewing a five-vote historical backtest. Challenge this sanitized presentation on factor overlap, the unseen test, gap losses and missing target months. Return the three hardest questions, the exact evidence needed and any unsupported wording. Do not invent results.

## Repositories, plugins and dependencies

Use a new original project in the current Git folder. At inspection it had no commits or remote. Use an organizer-provided destination if required. No existing trading bot or hackathon solution is needed.

| Source | Use | Included in normal execution? |
|---|---|---|
| [bokeh/bokeh_sampledata](https://github.com/bokeh/bokeh_sampledata/tree/d15511fb06b9bad0278af177bbcb82648764334c) | Pinned historical input plus attribution. Extract narrow raw CSV once | CSV only |
| [Python Decimal](https://docs.python.org/3/library/decimal.html) | Money, rates, flooring and reproducible displays | Built in |
| [astral-sh/uv](https://github.com/astral-sh/uv) and [locked sync](https://docs.astral.sh/uv/concepts/projects/sync/) | Record a reproducible developer environment. Never modify the FCC environment | Development only |
| [pytest-dev/pytest](https://github.com/pytest-dev/pytest) and [astral-sh/ruff](https://github.com/astral-sh/ruff) | Tests, lint and formatting | Development only |
| [rsheftel/pandas_market_calendars](https://github.com/rsheftel/pandas_market_calendars) | Independently check the session set in preparation. Verify the selected US calendar covers this historical Nasdaq window and unusual closures. Save checked dates and source | Preparation only |
| [microsoft/playwright-python](https://github.com/microsoft/playwright-python) | Exercise saved HTML in local Chrome and take failure screenshots | Optional test group |
| [Alishahryar1/free-claude-code](https://github.com/Alishahryar1/free-claude-code) | Existing local reviewer transport, independently optional | Never |

Existing Codex terminal, browser, PDF and GitHub capabilities suffice. Web search and Firecrawl are research aids. No extra plugin installation, broker API, model API, cloud database or deployment service is planned. Public web retrieval did not expose complete organizer timings. The participant timeline was checked in Chrome. Inspect locked form requirements after selection.

## Engineering review standard

- Use precise nouns for values such as entry price, cost rate, cost paid and equity. Keep basis points, fractions and percentages distinct. Use typed immutable records at module boundaries and named settings with one source of truth.
- Pass a trailing window into factors, never the whole future series. One owner mutates account state. Keep pure functions for numerical rules. Prefer direct branches over framework abstractions. Comments explain a timing or market assumption. No hidden global state, broad exception suppression or duplicated formulas in templates.
- Make CSV/JSON outputs deterministic. Escape all rendered text. No secrets, private links, account data, machine-specific paths, logs or the organizer PDF in the release. Runtime works offline against published inputs.
- Future gate commands in CMD are `uv run --locked ruff check .`, `uv run --locked ruff format --check .`, `uv run --locked pytest -q` and `uv run --locked --group browser pytest -q -m browser tests/test_browser.py`. Configure the default suite to exclude browser tests and import optional dependencies only inside browser fixtures. Use installed Chrome. Judge reproduction must work with stock Python 3.12 and bundled data.
- Block release for incorrect money, any future leakage, inconsistent inputs, lost evidence, failed clean setup, missing mandatory outputs or inaccessible deliverables. Fix with a reproducer and rerun. Resolve readability issues before release. Never treat a positive equity curve as a passing test.

## Explain it to a recruiter

**Short demo proposal, 100 seconds unless the portal specifies otherwise**

| Time | On screen and spoken point |
|---|---|
| 0–12 s | State the question, stock, historical dates, split and simulation-only scope |
| 12–35 s | Expand one entry. Explain all five votes, why the gap matters, score and next-open timing |
| 35–52 s | Trace quantity, both costs, actual exit and a loss. Explain why an opening gap can exceed the budget |
| 52–76 s | Show net results, time and capital invested versus buy-and-hold, win count, drawdown and monthly target misses. Explain month-end marks |
| 76–92 s | Show one pivotal vote, how exposure changed when removed and the doubled-cost result. Identify ties and avoid causal claims |
| 92–100 s | State one limitation, one actual AI correction and where to reproduce the run |

**One-page allocation** — top quarter for question, data and design. Next quarter for votes and risk, including F1/F2 overlap and how a quiet decline can earn a positive F3 or a wide breakout can offset F4. Next quarter for one headline result, effective exposure, halt arithmetic and weaknesses. Last quarter for exclusions and the real AI log. Omit live trading because the brief forbids real money, shorting due to borrow assumptions, ML because a short historical series makes tuning difficult to defend, and a server because the evidence can run offline. Verify a single legible page.

For clean replay verify `py -3.12 --version` in CMD, then test both a Windows clone and a ZIP outside the synchronized workspace. Allow network only for authorized preparation and dependency setup. Confirm replay leaves Git status clean.

**15-minute rehearsal** — 2 minutes to explain the system, 3 to follow one order through source files, 3 to defend time separation and costs, 4 to change the entry threshold from +2 to +3 in a disposable development configuration with an updated boundary test, 2 to compare development decisions and 1 to explain limitations. Keep the submitted configuration, report and test period unchanged. Practice answering why a negative result can still support a sound engineering submission.
