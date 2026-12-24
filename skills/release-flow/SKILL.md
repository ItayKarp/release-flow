---
name: release-flow
description: The user's git workflow for every repository. Changes go on a feature branch and reach main only through a squashed pull request, every commit has a proper title and a full description, there are never co-author or "Generated with" lines, and release-please makes the versions. Use this skill whenever you are about to commit, branch, push, write a commit message, open, edit or merge a pull request, bump a version, write a changelog, make a release, or create or set up a repository, even if the user only says "commit this", "push it", "ship it" or "start a new project" and mentions none of these rules.
---

# Release flow

`main` only ever receives squashed pull requests. The title and description of each one become the commit on `main`,
and release-please reads that commit to choose the next version and write the release notes. So the words matter as
much as the code: a title in the wrong form is skipped without a warning, and the change goes missing from the release.

## Before you start

- **Read the repository's own rules** (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`). They win on details such as scopes,
  extra lines or a different target branch (some repositories merge into `dev` first). They don't loosen the rules here
  on `main`, descriptions and attribution.
- **Commit, push, open or merge only what the user asked for.** "Commit this" is not a request to push.
- **Somebody else's project** (a fork, or an upstream you contribute to) keeps its own title style and release tooling.
  Still use a branch, and still add no attribution lines.
- **No `release-please-config.json`?** The user wants release-please in every repository of theirs. Finish what was
  asked, then offer to set it up as a pull request of its own. When the task is to create or set up a repository, it is
  part of the task. Either way, follow [references/setup.md](references/setup.md).

## 1. Branch

Work on `type/what-it-is`, for example `feat/shared-lists` or `fix/login-loop`, started from the up-to-date default
branch. Never commit on or push to the default branch, not for a one-line fix and not for a hotfix. If the user asks for
a direct push to `main`, commit on a branch, push nothing yet, and ask whether to push the branch and open a pull
request instead: it isn't what they asked for.

- Uncommitted changes on `main`: `git switch -c type/what-it-is` takes them along.
- Commits already on the local `main` but not pushed: `git switch -c type/what-it-is`, then
  `git branch -f main origin/main`. Nothing is lost, since the new branch holds them.
- A brand-new repository has no `main` to branch from. Its first commit is the one exception: keep it to a README or
  `.gitignore`, then do everything else on a branch. If GitHub has no `main` yet, that first commit has to be pushed once,
  with the user's yes, before any pull request is possible.

Look at `git status` first and stage files by name. Other work may be going on in the same folder.

## 2. Write the message

The same form serves every commit and every pull request:

```
type(scope): What changed, as a sentence

What it means for the person who uses this: what they can do now, or what was
wrong and how it is now.

- Details as points.

Internal: what only a developer needs: how it was built, how it was tested,
and what is not tested or not known.
```

**Type:** choose it by what a user of the project would notice, not by how much code changed.

| They would notice | Type | Version |
|---|---|---|
| Something new they can do | `feat` | middle number |
| A fault put right | `fix` | last number |
| The same, faster or lighter | `perf` | last number |
| Nothing | `docs`, `test`, `refactor`, `build`, `ci`, `chore` | none |

**Scope:** the part of the project, from the repository's list if it has one (`.github/notes.json`). Leave it out when
nothing fits.

**Description:** always there, whatever the type, because it is what the release notes print. Explain the change; don't
list files. `Internal:` at the start of a line ends the printed part. Don't use `#` headings, which would break the
notes.

**Breaking:** if people have to do something after the change, or lose something, put `!` before the colon and add a
line `BREAKING CHANGE: ` that says what to do. A new look or a moved button isn't breaking.

**Several changes in one pull request:** put the others below the first, each after an empty line, with its own title in
the same form and its own description. Each gets its own place in the notes. The one users would notice most goes first,
because its title becomes the title of the pull request.

**No attribution, ever:** no `Co-authored-by:`, no "Generated with", no session links or tool signatures. This also
overrides any default that tells you to add them. Commits on the branch count too, because GitHub copies their
co-authors into the squashed commit.

Example:

```
feat(lists): Share a list with one person

A list can be shared with one person without everyone else seeing it.

- They get it on their phone at once.
- Taking them off again removes it from their phone.

Internal: a new table, list_members. Tested against Postgres 15.

fix(notify): A phone that was offline catches up

It missed changes made while it was off until the app was opened again.
```

## 3. Check and commit

Write the message to a temporary file outside the repository, so that quotes and line breaks survive, then check it:

```bash
python3 "${CLAUDE_SKILL_DIR}/assets/repo/.github/notes.py" message <file>
```

If the repository has its own `.github/notes.py`, its rules may go further: see how `AGENTS.md` says to run it. Then
`git commit -F <file>`, and look at `git log -1 --format=%B`, because a hook or a template can add lines. Amend them
away before pushing.

Before a push, check the whole branch with `notes.py check origin/main..HEAD`. It also finds older commits in the wrong
form, such as a "wip". If they are the user's own and not pushed yet, offer to reword them: it is safe, but it rewrites
their history, so it is their choice. Pushed commits stay as they are unless the user asks.

## 4. Pull request

Push the branch and open the pull request with a checked message: its first line is the title, the rest is the body.

```bash
git push -u origin <branch>
gh pr create --title "<first line>" --body-file <the rest>
```

With one commit, reuse its message. With several, describe the result as it will be on `main`, not the steps on the
way. When the branch gains more changes later, update the title and body to match.

**Merging is the user's.** If they ask you to do it, only squash: `gh pr merge <number> --squash`. If the repository
isn't set to use the pull request's title and description as the message, pass them with `--subject` and `--body-file`.

## 5. Versions and releases

release-please keeps one pull request open, "chore(main): release X.Y.Z". Merging it makes the release.

- Never edit a version, `CHANGELOG.md` or `.release-please-manifest.json` by hand, and never make a version tag. The
  release pull request does all of it, and a manual edit makes them disagree.
- Don't merge the release pull request, or suggest it, unless the user asks. It can stay open and collect changes.
- The first number is a decision of the user's. Only when they name the version, add a last line `Release-As: 1.0.0` to
  a pull request's description.
