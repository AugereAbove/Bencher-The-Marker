# Development sessions

This project has a budget of 27 working sessions. A working session counts only
after tested development has been committed. Commit targets do not override quality.

The Codex app heartbeat requests execution every eight hours. Execution depends on
the device and app scheduler being available; the repository does not run itself.

Before edits, run `python -B -m tools.session start` from the checkout. The default
state is `~/.codex/bencher/session-state.json`, outside the repository. A skipped
run decrements only that external state and must end immediately without repository
writes, tests that create caches, or commits. A finished result ends all development.
An active result supplies independent uniform commit target X (1–7) and subsequent
skip count Y (1–5). Interrupted active sessions resume the same draw.

After checks pass and commits are complete, run `python -B -m tools.session finish`.
It requires a clean checkout and records commits since the session base, advances
the working-session count and activates Y skipped executions. Never call finish for
an unverified or unrelated commit. The state history is an operational record,
not evidence that tests passed. Keep verification details in the session handoff.

The gate uses an exclusive lock and atomic state replacement. A stale `.lock`
after a process crash requires checking that no other run is active before removing
that external lock. Do not delete the state to bypass the session limit. Back it up
before relocating devices. The gate does not implement a distributed scheduler.

The `-B` flag is mandatory for scheduled gate checks: it prevents Python from
creating or refreshing bytecode caches inside the repository during skipped runs.

Use the repository identity Bencher-The-Marker with its existing owner email.
Commit subjects must be lowercase and at most two words. Do not push without
authorization. Do not write source-code comments or authorship commentary.
