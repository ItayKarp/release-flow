#!/usr/bin/env python3
"""Adds release-please and the title and description check to a repository.

  setup.py [--repo PATH] [--version X.Y.Z] [--release-type TYPE] [--name NAME]

Overwrites nothing and commits nothing. AGENTS.md gets a section at its end.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:
    sys.exit("setup.py needs Python 3.11 or later")

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SECTION = "## Changes and releases"
VERSION = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.+-]+)?")


def git(repo, *args):
    """What git prints, or nothing if it fails."""
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def toml(file):
    return tomllib.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


def cargo_workspace(repo, cargo):
    """The extra-files of a workspace whose crates share one version."""
    files = [{"type": "toml", "path": "Cargo.toml", "jsonpath": "$.workspace.package.version"}]
    space = cargo["workspace"]
    out = {p for pattern in space.get("exclude", []) for p in repo.glob(pattern)}
    crates = [cargo] + [
        toml(folder / "Cargo.toml")
        for pattern in space.get("members", [])
        for folder in sorted(repo.glob(pattern))
        if folder not in out
    ]
    names, apart = set(), []
    for package in (crate.get("package") for crate in crates):
        if not package:
            continue
        if isinstance(package.get("version"), dict):
            names.add(package["name"])
        else:
            apart.append(package["name"])
    if (repo / "Cargo.lock").exists():
        files += [
            {"type": "toml", "path": "Cargo.lock", "jsonpath": f"$.package[?(@.name.value=='{name}')].version"}
            for name in sorted(names)
        ]
    return files, apart


def project(repo):
    """(release type, version, extra-files, notes) from the project's files."""
    cargo = toml(repo / "Cargo.toml")
    if "workspace" in cargo:
        version = cargo["workspace"].get("package", {}).get("version")
        if not version:
            return "simple", None, [], ["The Rust workspace has no shared version: say in extra-files where it is."]
        files, apart = cargo_workspace(repo, cargo)
        notes = [f"These crates have a version of their own and are left out: {', '.join(apart)}."] if apart else []
        return "simple", version, files, notes
    if "package" in cargo:
        return "rust", cargo["package"].get("version"), [], []
    if (repo / "package.json").exists():
        return "node", json.loads((repo / "package.json").read_text(encoding="utf-8")).get("version"), [], []
    if (repo / "pyproject.toml").exists():
        return "python", toml(repo / "pyproject.toml").get("project", {}).get("version"), [], []
    if (repo / "go.mod").exists():
        return "go", None, [], []
    plugin = repo / ".claude-plugin/plugin.json"
    if plugin.exists():
        files = [{"type": "json", "path": ".claude-plugin/plugin.json", "jsonpath": "$.version"}]
        return "simple", json.loads(plugin.read_text(encoding="utf-8")).get("version"), files, []
    return "simple", None, [], ["No version file was recognised: only the tag and the changelog will have it."]


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--repo", default=".")
    ask.add_argument("--version")
    ask.add_argument("--release-type")
    ask.add_argument("--name")
    args = ask.parse_args()

    top = git(args.repo, "rev-parse", "--show-toplevel")
    if not top:
        sys.exit(f"{args.repo} is not a git repository")
    repo = Path(top)
    if (repo / "release-please-config.json").exists():
        sys.exit("release-please is already set up here: compare by hand instead")

    head = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").partition("/")[2]
    for default in [head] if head else ["main", "master"]:
        base = (
            git(repo, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{default}")
            or git(repo, "rev-parse", "-q", "--verify", f"refs/heads/{default}")
        )
        if base:
            break
    else:
        sys.exit("there is no commit on main yet: make the first one (a README is enough)")

    kind, version, files, notes = project(repo)
    tag = git(repo, "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", base)
    if tag and version and tag[1:] != version:
        notes.append(f"The newest tag is {tag}, but the files say {version}. The tag was used: check it.")
    if not tag:
        notes.append("There is no v* tag, so this version counts as released already: the first release is the next one.")
    if not git(repo, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{default}"):
        notes.append(f"origin/{default} isn't known here. If GitHub has other commits on {default}, correct bootstrap-sha.")
    version = args.version or tag[1:] or version or "0.1.0"
    if not VERSION.fullmatch(version):
        sys.exit(f"\"{version}\" is not a version like 1.2.3: give one with --version")
    remote = git(repo, "remote", "get-url", "origin")
    name = args.name or re.sub(r"\.git$", "", remote.rstrip("/")).rpartition("/")[2] or repo.name

    config = json.loads((ASSETS / "repo/release-please-config.json").read_text(encoding="utf-8"))
    config["release-type"] = args.release_type or kind
    config["bootstrap-sha"] = git(repo, "rev-parse", f"{tag}^{{commit}}") if tag else base
    config["packages"]["."]["package-name"] = name
    if files and config["release-type"] == "simple":
        config["packages"]["."]["extra-files"] = files
    made = {
        "release-please-config.json": json.dumps(config, indent=2) + "\n",
        ".release-please-manifest.json": json.dumps({".": version}, indent=2) + "\n",
    }

    source = ASSETS / "repo"
    for file in sorted(p for p in source.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        path = file.relative_to(source)
        target = repo / path
        if target.exists():
            print(f"kept   {path} (already there: compare it with {file})")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        text = made.get(str(path)) or file.read_text(encoding="utf-8")
        if path.name == "release.yml":
            text = text.replace("branches: [main]", f"branches: [{default}]")
        target.write_text(text, encoding="utf-8")
        shutil.copymode(file, target)
        print(f"added  {path}")

    agents, claude = repo / "AGENTS.md", repo / "CLAUDE.md"
    old = agents.read_text(encoding="utf-8") if agents.exists() else f"# {name}: rules for changes\n"
    if SECTION not in old:
        section = (ASSETS / "agents-section.md").read_text(encoding="utf-8").replace("`main`", f"`{default}`")
        agents.write_text(old.rstrip() + "\n\n" + section, encoding="utf-8")
        print(f"added  AGENTS.md, \"{SECTION[3:]}\"")
    if not claude.exists():
        claude.write_text("@AGENTS.md\n", encoding="utf-8")
        print("added  CLAUDE.md")
    elif "AGENTS.md" not in claude.read_text(encoding="utf-8"):
        notes.append("CLAUDE.md doesn't mention AGENTS.md: add a line \"@AGENTS.md\".")

    print(f"\n{name}: release type {config['release-type']}, version {version}, default branch {default}, "
          f"history from {config['bootstrap-sha'][:7]}")
    notes.append("Put the project's areas and scopes in .github/notes.json.")
    for note in notes:
        print(f"- {note}")


if __name__ == "__main__":
    main()
