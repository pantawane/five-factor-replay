# Five-Factor Replay

Start with the [release README](README.md), [one-page proposal](submission/design-and-ai.pdf) and [current handoff](docs/HANDOFF.md). Open `results/final/index.html` locally. Use `py -3.12 -m replay reproduce --block final` to verify the published result.

## Original planning notes

The following is a historical record. Its approval prompts and status predate the release.

**Status on 27 Dec 2026 — planning only.** No application, generated data, test results, commits or submission yet. Proposed repository name **five-factor-replay**. The project will let a judge pick a trade, see the five votes available that evening, follow the next session's execution and reconcile the result after costs.

## Review in this order

1. [Trading rules and data](docs/SPEC.md) — approve the instrument, hypothesis, size, limits and experiment before implementation.
2. [Build order and completion checks](docs/superpowers/plans/2026-12-27-five-factor-replay.md) — start each milestone as soon as its dependencies pass. Finish early without skipping checks.
3. [Test cases and scorecard](docs/VERIFICATION.md) — check the expected numbers by hand and see how each judging criterion will be demonstrated.
4. [Tools, prompts and recovery](docs/WORKFLOW.md) — use CMD inside VS Code and keep one writer. [Current checkpoint and AI log](docs/HANDOFF.md) records where to resume.
5. [Codex instructions](AGENTS.md) and [Claude Code instructions](CLAUDE.md) apply to this project.

## Submission status

Dumroo showed registration complete and problem selection still pending. [Submission note](docs/SUBMISSION.md) contains the portal checks and official deadlines. The build has no time quotas or scheduled pauses.

## Open in VS Code

In Windows Command Prompt run `cd /d "%USERPROFILE%\OneDrive\Documents\ChatGPT\Hackthon 2026"` and then `code .`. In VS Code choose **Terminal → New Terminal → dropdown → Command Prompt**. Run `codex -s read-only -a on-request`, then `/plan`. Paste this first message.

> Read AGENTS.md, START-HERE.md and docs/HANDOFF.md. Stay read-only. Explain the first incomplete milestone, the files it will affect, the test that should fail first and how I can verify it in VS Code. Do not build yet.

The existing CLI was signed in during planning. No installation or profile change is required for this review. After approval use the [build session instructions](docs/WORKFLOW.md). Nothing in these documents starts an agent or grants access to publish.

## Scope decision

Use one small Python package with a local CSV and a self-contained HTML report. Open the report directly, even without a network connection. The CLI, report and demo share the same ledger. No real orders, streaming feeds, credentials, database, hosted service, AI inference or model training enter the trading system.

**Review status** — Claude and Gemini independently reviewed the original plan. The revised design incorporates both reviews and still needs implementation evidence. See the [review decisions](docs/HANDOFF.md). The original combined review copy remains unchanged for independent comparison.
