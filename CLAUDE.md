# Claude Code · reviewer brief

Read [AGENTS.md](AGENTS.md) first. The initial request is planning only. Default to read-only review in the regular VS Code extension. No code changes, commands that modify state, repository actions or external sends without a specific assignment.

Use [current checkpoint](docs/HANDOFF.md), [rules](docs/SPEC.md) and [test cases](docs/VERIFICATION.md). Ask for the smallest sanitized excerpt needed. Never inspect sealed validation or final data, local credentials, provider logs or private tracking links. Do not start other agents.

## Review priority

1. Trace exactly what was known at the close and when quantity became fixed.
2. Recompute the worksheet without calling the code being reviewed. Check gaps, stop ordering, duplicate sales, costs, daily equity, drawdown and empty results.
3. Verify that the report can be regenerated, the five comparisons differ by one vote and a junior engineer can explain the code.
4. Return severity, file and line, counterexample, expected versus actual behavior, proposed test and uncertainty. Label unverified hypotheses. If nothing is wrong, list what was checked and what remains untested.

If the owner explicitly hands you one implementation task, confirm the other writer has stopped, stay inside assigned files, follow the test-first loop and return a small diff summary. Never edit the frozen strategy based on final returns. Give Codex the evidence to record in the AI log. The editor label is insufficient to identify the underlying provider.
