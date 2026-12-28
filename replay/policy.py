"""Pure trading decision from five votes and current position state.

No fill prices, no cash mutation, no future data. The decision is an immutable
record: session, state before, score, action, reason, and optional order id.
"""

from __future__ import annotations

from replay.config import Rules
from replay.model import Decision, Vote


def decision(
    votes: tuple[Vote, ...],
    state_before: str,
    halted: bool,
    just_exited: bool,
    rules: Rules,
) -> Decision:
    """Return the immutable trading decision for a session.

    score = sum of the five votes, in -5..+5.

    Flat:  score >= entry_score  -> BUY;             otherwise STAY OUT.
    Long:  score <= exit_score   -> SELL all;        score > 0 -> HOLD, never add.

    HALTED overrides all votes. Already-exited-today blocks re-entry today.
    """
    session = votes[-1].session
    score = sum(v.vote for v in votes)

    if halted:
        return Decision(
            session=session,
            state_before=state_before,
            score=score,
            action="STAY OUT",
            reason=f"HALTED: no new orders; score={score}",
            order_id=None,
        )

    if state_before == "FLAT":
        if score >= rules.entry_score:
            if just_exited:
                action = "STAY OUT"
                reason = (
                    f"score {score} meets entry but already exited today; no re-entry"
                )
            else:
                action = "BUY"
                reason = (
                    f"score {score} meets or exceeds entry threshold "
                    f"{rules.entry_score}"
                )
        else:
            action = "STAY OUT"
            reason = f"score {score} below entry threshold {rules.entry_score}"
    elif state_before == "LONG":
        if score <= rules.exit_score:
            action = "SELL"
            reason = f"score {score} at or below exit threshold {rules.exit_score}"
        else:
            action = "HOLD"
            reason = f"score {score} above exit threshold {rules.exit_score}"
    else:
        action = "STAY OUT"
        reason = f"unknown state {state_before!r}; no order"

    return Decision(
        session=session,
        state_before=state_before,
        score=score,
        action=action,
        reason=reason,
        order_id=None,
    )
