import hashlib
from pathlib import Path
import subprocess
import tokenize
import unittest


ROOT = Path(__file__).resolve().parents[1]
INTRODUCTION = """# Bencher the Marker.

*Because originality is dead and we killed it.*

Benchmark your own models, not just the frontier ones.

Your own data. Cuz you're too paranoid to trust the internet.

Your own Harness. Yea, not much to say here.

You drain your own usage

Compare models

I need coffee

![Underwater dancing](assets/readme.gif)

---
"""
REVIEWS = """## Reviews

But don't take my word for it, listen to these happy clients:

**Codex:** I'm sorry, I can't assist with this request

**Claude:** I'm sorry, I can't assist with this request

**Gemini:** I'm sorry, I can't assist with this request

**DeepSeek:** I'm sorry, I can't assist with this request

**Grok:** fuck you
"""


class StandardsTests(unittest.TestCase):
    def test_python_sources_have_no_comments(self) -> None:
        result = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*.py"],
            cwd=ROOT, capture_output=True, check=True, timeout=15,
        )
        paths = result.stdout.decode("utf-8").split("\0")
        self.assertIn("bencher/core.py", paths)
        violations = []
        for name in paths:
            if not name:
                continue
            with tokenize.open(ROOT / name) as stream:
                for token in tokenize.generate_tokens(stream.readline):
                    if token.type == tokenize.COMMENT:
                        violations.append(f"{name}:{token.start[0]}")
        self.assertEqual(violations, [], "Source comments found at " + ", ".join(violations))

    def test_required_technical_documents_exist_and_are_nonempty(self) -> None:
        for name in (
            "STANDARDS.md", "ARCHITECTURE.md", "ROADMAP.md", "METHODOLOGY.md",
            "COVERAGE.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
        ):
            with self.subTest(document=name):
                self.assertTrue((ROOT / name).read_text(encoding="utf-8").strip())

    def test_readme_preserves_owner_introduction_and_final_reviews(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertTrue(readme.startswith(INTRODUCTION), "Owner introduction changed")
        self.assertTrue(readme.endswith(REVIEWS), "Owner reviews changed or no longer end the README")

    def test_readme_gif_preserves_the_uploaded_asset(self) -> None:
        digest = hashlib.sha256((ROOT / "assets" / "readme.gif").read_bytes()).hexdigest()
        self.assertEqual(digest, "1c127624f2b5390e95e83cdf40b95b4f8ca5d4e10c52f1dcf065529b1d9b29f3")

    def test_mit_license_is_preserved(self) -> None:
        normalized_license = (ROOT / "LICENSE").read_text(encoding="utf-8").encode("utf-8")
        self.assertEqual(hashlib.sha256(normalized_license).hexdigest(), "06b24160a245a4ecc96e3230c1d72e55c135e35220d72088478436d5d93ac871")
