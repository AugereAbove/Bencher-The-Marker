import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.session import finish, load_state, locked, save_state, start


class SessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "outside" / "state.json"

    def test_draws_independent_ranges_and_resumes(self) -> None:
        with patch("tools.session.secrets.randbelow", side_effect=[6, 4]) as random:
            first = start(self.path, "base")
            self.assertEqual(first["target_commits"], 7)
            self.assertEqual(first["skip_after"], 5)
            self.assertEqual(start(self.path, "later"), first)
            self.assertEqual(random.call_args_list[0].args, (7,))
            self.assertEqual(random.call_args_list[1].args, (5,))
            self.assertEqual(random.call_count, 2)

    def test_skip_count_and_session_cap(self) -> None:
        with patch("tools.session.secrets.randbelow", return_value=0):
            for number in range(1, 28):
                self.assertEqual(start(self.path, "base")["number"], number)
                finish(self.path, [str(number)])
                result = start(self.path, "base")
                self.assertEqual(result["status"], "finished" if number == 27 else "skipped")
            self.assertEqual(load_state(self.path)["completed_sessions"], 27)

    def test_invalid_finish_preserves_state(self) -> None:
        start(self.path, "base")
        before = self.path.read_bytes()
        for commits in ([], ["one", "one"]):
            with self.assertRaises(ValueError):
                finish(self.path, commits)
            self.assertEqual(self.path.read_bytes(), before)

    def test_lock_excludes_overlapping_runs(self) -> None:
        with locked(self.path):
            with self.assertRaises(FileExistsError):
                start(self.path, "base")
        self.assertFalse(self.path.with_suffix(".lock").exists())

    def test_corrupt_state_fails_closed(self) -> None:
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({"version": 200}))
        with self.assertRaises(ValueError):
            start(self.path, "base")

    def test_no_session_cannot_finish(self) -> None:
        with self.assertRaises(ValueError):
            finish(self.path, ["commit"])

    def test_invalid_counters_rejected(self) -> None:
        self.path.parent.mkdir()
        state = load_state(self.path)
        state["skips_remaining"] = True
        save_state(self.path, state)
        with self.assertRaises(ValueError):
            start(self.path, "base")
