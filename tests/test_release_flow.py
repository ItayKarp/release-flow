"""python3 -m unittest discover tests"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/release-flow"
ASSETS = SKILL / "assets/repo"
GOOD = "feat(lists): Share a list\n\nA list can be shared with one person.\n"


def run(*args, cwd=None, **env):
    return subprocess.run(
        [str(a) for a in args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **env}
    )


class Repo(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve() / "thing"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")

    def git(self, *args):
        done = run("git", *args, cwd=self.repo)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def put(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def set_up(self, *args):
        done = run(sys.executable, SKILL / "scripts/setup.py", "--repo", self.repo, *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        config = json.loads((self.repo / "release-please-config.json").read_text())
        manifest = json.loads((self.repo / ".release-please-manifest.json").read_text())
        return config, manifest["."], done.stdout


class Messages(Repo):
    def check(self, message):
        self.put("message", message)
        done = run(sys.executable, ASSETS / ".github/notes.py", "message", self.repo / "message")
        return done.returncode, done.stdout

    def test_good(self):
        for message in [
            GOOD,
            "fix!: It starts again\n\nIt didn't.\n\nBREAKING CHANGE: sign in again.\n",
            GOOD + "\nfix: Another\n\nWith its own words.\n",
            "docs: The rules\n\nThey say: no Co-authored-by: lines, and nothing Generated with Claude.\n",
            "build: The bindings\n\nThey are\ngenerated with bindgen now.\n",
        ]:
            self.assertEqual(self.check(message), (0, ""), message)

    def test_bad(self):
        for message, why in [
            ("Share a list\n\nIt can be shared.\n", "the first line is not"),
            ("feat: Share a list\n", "has no description"),
            ("feat: Share a list\n\nInternal: a new table.\n", "has no description"),
            (GOOD + "\nfix: Another\n", '"Another" has no description'),
            (GOOD + "\nCo-Authored-By: Claude <noreply@anthropic.com>\n", "attribution"),
            (GOOD + "\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n", "attribution"),
            (GOOD + "\nClaude-Session: https://claude.ai/code/x\n", "attribution"),
        ]:
            code, out = self.check(message)
            self.assertEqual(code, 1, message)
            self.assertIn(why, out)

    def test_pull_request(self):
        def pull(title, body):
            return run(sys.executable, ASSETS / ".github/notes.py", "pull", PR_TITLE=title, PR_BODY=body).returncode

        self.assertEqual(pull("feat: One", "What it is."), 0)
        self.assertEqual(pull("feat: One", ""), 1)
        self.assertEqual(pull("chore(main): release 1.2.0", "This PR was generated with [Release Please](x)."), 0)

    def test_commits(self):
        start = self.commit("whatever")
        self.commit(GOOD)
        self.commit("chore(main): release 1.2.0")
        check = [sys.executable, ASSETS / ".github/notes.py", "check"]
        self.assertEqual(run(*check, f"{start}..HEAD", cwd=self.repo).returncode, 0)
        self.commit("wip")
        self.assertEqual(run(*check, f"{start}..HEAD", cwd=self.repo).returncode, 1)


class Notes(Repo):
    def test_descriptions_are_put_in(self):
        self.commit("chore: Start\n\nA start.")
        self.set_up()
        sha = self.commit(
            "feat(lists): Share a list (#4)\n\nWith one person.\n\n- At once.\n\nInternal: a table.\n\nfix: It opens\n\nIt didn't."
        )
        link = f"([{sha[:7]}](https://github.com/o/r/commit/{sha}))"
        self.put("CHANGELOG.md", (
            "# Changelog\n\n## [0.2.0](https://github.com/o/r/compare/v0.1.0...v0.2.0) (2026-01-01)\n\n\n"
            f"### New\n\n* **lists:** Share a list ([#4](https://github.com/o/r/issues/4)) {link}\n\n\n"
            f"### Fixed\n\n* It opens {link}\n"
        ))
        done = run(sys.executable, ".github/notes.py", "write", "CHANGELOG.md", cwd=self.repo)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        for words in ["**Share a list**", "<br>With one person.", "  - At once.", "<br>It didn't."]:
            self.assertIn(words, done.stdout)
        self.assertNotIn("a table", done.stdout)
        self.assertNotIn("Everything else", done.stdout)
        self.assertIn("With one person.", (self.repo / "CHANGELOG.md").read_text())

    def test_milestone(self):
        script = ASSETS / ".github/milestone.sh"
        for last, following, words, code in [
            ("0.1.0", "0.2.0", "", 0),
            ("0.9.0", "1.0.0", "", 1),
            ("0.9.0", "1.0.0", "Release-As: 1.0.0\n", 0),
        ]:
            done = subprocess.run(["sh", str(script), last, following], input=words, text=True, capture_output=True)
            self.assertEqual(done.returncode, code)


class Setup(Repo):
    def test_node(self):
        self.put("package.json", '{"name": "thing", "version": "2.3.4"}')
        base = self.commit("start")
        config, version, _ = self.set_up()
        self.assertEqual((config["release-type"], version, config["bootstrap-sha"]), ("node", "2.3.4", base))
        self.assertEqual(config["packages"]["."]["package-name"], "thing")
        self.assertEqual((self.repo / "CLAUDE.md").read_text(), "@AGENTS.md\n")

    def test_rust_workspace(self):
        self.put("Cargo.toml", '[workspace]\nmembers = ["crates/*"]\n[workspace.package]\nversion = "0.3.0"\n')
        self.put("Cargo.lock", "")
        self.put("crates/one/Cargo.toml", '[package]\nname = "one"\nversion.workspace = true\n')
        self.put("crates/two/Cargo.toml", '[package]\nname = "two"\nversion = "9.0.0"\n')
        self.commit("start")
        config, version, out = self.set_up()
        paths = [file["jsonpath"] for file in config["packages"]["."]["extra-files"]]
        self.assertEqual((config["release-type"], version), ("simple", "0.3.0"))
        self.assertEqual(paths, ["$.workspace.package.version", "$.package[?(@.name.value=='one')].version"])
        self.assertIn("left out: two", out)

    def test_tag_master_and_rules_already_there(self):
        self.git("branch", "-m", "master")
        self.put("AGENTS.md", "# Mine\n\nKeep me.\n")
        self.put("CLAUDE.md", "Notes.\n")
        tagged = self.commit("start")
        self.git("tag", "-a", "v1.4.0", "-m", "x")
        self.commit("more")
        config, version, out = self.set_up()
        self.assertEqual((version, config["bootstrap-sha"]), ("1.4.0", tagged))
        self.assertIn("branches: [master]", (self.repo / ".github/workflows/release.yml").read_text())
        agents = (self.repo / "AGENTS.md").read_text()
        self.assertIn("Keep me.", agents)
        self.assertIn("Never push to `master`", agents)
        self.assertIn("CLAUDE.md doesn't mention AGENTS.md", out)

    def test_refuses(self):
        script = [sys.executable, SKILL / "scripts/setup.py", "--repo", self.repo]
        self.assertIn("no commit on main", run(*script).stderr)
        self.commit("start")
        self.set_up()
        self.assertIn("already set up", run(*script).stderr)


class Copies(unittest.TestCase):
    def test_this_repository_uses_what_it_ships(self):
        for name in ["notes.py", "milestone.sh", "main-ruleset.json", "workflows/release.yml", "workflows/pull-request.yml"]:
            self.assertEqual((ROOT / ".github" / name).read_text(), (ASSETS / ".github" / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
