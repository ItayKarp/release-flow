# release-flow

A Claude Code plugin with one skill. With it, Claude works on every repository like this:

- **`main` is never pushed to.** Changes go on a feature branch and through a squashed pull request.
- **Every commit has a proper title and a full description,** in the form `type(scope): What changed`.
- **No attribution lines:** no `Co-authored-by`, no "Generated with".
- **release-please makes the versions** and the release notes, from those titles and descriptions. Where it is missing,
  Claude offers to set it up, with a check on pull requests that fails when a message breaks the rules.

Claude commits, pushes, merges and releases only when you ask.

## Install

In Claude Code:

```
/plugin marketplace add ItayKarp/release-flow
/plugin install release-flow@release-flow
```

Claude uses the skill by itself when it is about to commit, push, open a pull request or set up a repository. To start
it yourself, type `/release-flow:release-flow`.

To stop Claude Code from adding attribution lines anywhere, also put this in `~/.claude/settings.json`:

```json
{ "attribution": { "commit": "", "pr": "" } }
```

## What it needs

`git`, the GitHub CLI (`gh`) and Python 3.11 or later. What GitHub itself needs for release-please is in
[setup.md](skills/release-flow/references/setup.md).
