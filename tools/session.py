from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
from typing import Iterator


DEFAULT_STATE = Path.home() / ".codex" / "bencher" / "session-state.json"


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def locked(state_path: Path) -> Iterator[None]:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = state_path.with_suffix(".lock")
    descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.close(descriptor)
        yield
    finally:
        lock_path.unlink()


def load_state(path: Path) -> dict:
    if not path.exists():
        return {"version": 1, "completed_sessions": 0, "skips_remaining": 0, "history": [], "active": None}
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("version") != 1:
        raise ValueError("unsupported session state version")
    for key, maximum in (("completed_sessions", 27), ("skips_remaining", 5)):
        if type(state.get(key)) is not int or not 0 <= state[key] <= maximum:
            raise ValueError(f"invalid {key}")
    if not isinstance(state.get("history"), list):
        raise ValueError("invalid session history")
    active = state.get("active")
    if active is not None:
        if not isinstance(active, dict) or active.get("number") != state["completed_sessions"] + 1:
            raise ValueError("invalid active session")
        for key, maximum in (("target_commits", 7), ("skip_after", 5)):
            if type(active.get(key)) is not int or not 1 <= active[key] <= maximum:
                raise ValueError(f"invalid {key}")
        if state["skips_remaining"] or state["completed_sessions"] == 27:
            raise ValueError("inconsistent active session")
    return state


def save_state(path: Path, state: dict) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(state, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def start(path: Path, base_commit: str) -> dict:
    with locked(path):
        state = load_state(path)
        if state["completed_sessions"] == 27:
            return {"status": "finished", "completed_sessions": 27}
        if state["active"] is not None:
            return {"status": "active", **state["active"]}
        if state["skips_remaining"]:
            state["skips_remaining"] -= 1
            save_state(path, state)
            return {"status": "skipped", "skips_remaining": state["skips_remaining"]}
        state["active"] = {
            "number": state["completed_sessions"] + 1,
            "target_commits": secrets.randbelow(7) + 1,
            "skip_after": secrets.randbelow(5) + 1,
            "base_commit": base_commit,
            "started_at": timestamp(),
        }
        save_state(path, state)
        return {"status": "active", **state["active"]}


def finish(path: Path, commits: list[str]) -> dict:
    if not commits or len(set(commits)) != len(commits):
        raise ValueError("a working session needs distinct verified commits")
    with locked(path):
        state = load_state(path)
        if state["active"] is None:
            raise ValueError("no active session")
        record = {**state["active"], "commits": commits, "finished_at": timestamp()}
        state["history"].append(record)
        state["completed_sessions"] += 1
        state["skips_remaining"] = record["skip_after"]
        state["active"] = None
        save_state(path, state)
        return {"status": "recorded", "completed_sessions": state["completed_sessions"], "skips_remaining": state["skips_remaining"]}


def git(*arguments: str) -> str:
    return subprocess.check_output(["git", *arguments], text=True).strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("start", "finish", "status"))
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    arguments = parser.parse_args()
    if arguments.action == "start":
        result = start(arguments.state, git("rev-parse", "HEAD"))
    elif arguments.action == "finish":
        state = load_state(arguments.state)
        if state["active"] is None:
            raise ValueError("no active session")
        base = state["active"]["base_commit"]
        git("merge-base", "--is-ancestor", base, "HEAD")
        commits = git("rev-list", "--reverse", f"{base}..HEAD").splitlines()
        if git("status", "--porcelain"):
            raise ValueError("commit all session changes before finishing")
        result = finish(arguments.state, commits)
    else:
        result = load_state(arguments.state)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
