# Five-Factor Replay · Codex instructions

## Current authorization

The owner requested planning only. Until a later explicit build instruction, keep the project documentation-only. No code, package changes, generated project files, final market data inspection, external delegation, repository creation, pushes or submission. When the owner starts the build, follow the scope of that instruction. No artificial waits or scheduled pauses. Finish as soon as the required evidence passes.

## Read before working

1. [Start here](START-HERE.md) and [checkpoint](docs/HANDOFF.md).
2. [Spec](docs/SPEC.md) and the current task in the [implementation plan](docs/superpowers/plans/2026-12-27-five-factor-replay.md).
3. [Tests and scorecard](docs/VERIFICATION.md), [workflow](docs/WORKFLOW.md) and [submission constraints](docs/SUBMISSION.md) as needed.

## Working agreement

- Prefer CMD in regular VS Code. Inspect Git status and preserve unrelated work. One active writer. A reviewer supplies findings only unless specifically assigned a file. Never assume an external AI is active.
- Explain the goal, why it matters and expected test before a milestone. After it, give Vansh paths, observed checks, risks and a concrete way to inspect the change. Advance on evidence within the approved scope. Stop on a pause request.
- Start with a failing focused test, confirm why it fails, implement the smallest readable change, then rerun it and the suite. Use typed boundaries, explicit units, deterministic local artifacts and one source of rules. Prefer clarity the owner can explain during a live change.
- Keep history, development, validation and final blocks separate. No result-driven tuning of the holdout. Record approved rules and diagnostics before validation. No post-validation tuning. Preserve the validation receipt and freeze before final access. Keep forward returns out of policy and execution. Preserve the first result. Use a separate reproduction path thereafter.
- Simulated trades only. Never touch a broker, credentials or real funds. No LLM inference in strategy logic. Never expose private tracking URLs, API keys or system logs.
- Update docs/HANDOFF.md at each gate or interruption with status, evidence, actual AI use and next action. Do not mark a test passed without output. Do not claim a recruiter score or convert planned coverage into earned points.
- Publishing and submission need owner authorization. Keep the verified release separate from interview experiments.
