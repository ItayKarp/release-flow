# Setting up a repository

Do this on a branch of its own (`ci/release-please`), as a pull request separate from other work. Push and open it
only when the user has asked for that; otherwise stop at the commit and offer it.

1. [Add the files](#1-add-the-files)
2. [Fit them to the repository](#2-fit-them-to-the-repository)
3. [Set up GitHub](#3-set-up-github)
4. [Check the first run](#4-check-the-first-run)

## 1. Add the files

A brand-new repository needs one commit on its default branch first (a README is enough).

```bash
python3 "<folder of SKILL.md>/scripts/setup.py" --repo <path>
```

It needs Python 3.11. It never overwrites a file, commits nothing, and prints what it chose and what is left for you.
Correct a wrong guess with `--version`, `--release-type` or `--name` (delete the files it made and run it again).

| File | What it does |
|---|---|
| `release-please-config.json` | How versions and notes are made |
| `.release-please-manifest.json` | The last released version |
| `.github/workflows/release.yml` | Keeps the release pull request open, and releases when it is merged |
| `.github/workflows/pull-request.yml` | Fails when a title, a description or a commit isn't in the right form |
| `.github/notes.py` | The checker; also puts the full descriptions into the release notes |
| `.github/notes.json` | Sorts scopes into areas of the notes |
| `.github/milestone.sh` | Fails when a change would raise the first number unasked |
| `.github/main-ruleset.json` | The rule that protects the default branch |
| `AGENTS.md`, `CLAUDE.md` | The rules, for people and agents |

If the repository already has release-please, don't run the script over it. Compare, and propose only what is missing.

## 2. Fit them to the repository

**Areas.** Fill `.github/notes.json` with the project's real parts, and list the scopes in `AGENTS.md`. Keep the entry
with the empty scope last; it takes everything that fits nowhere else. A small project needs only that one.

```json
{ "areas": [
  { "name": "Lists", "scopes": ["lists"] },
  { "name": "Everything else", "scopes": [""] }
] }
```

**Where the version is written.** `release-type` covers the usual files:

| Project | `release-type` | It updates |
|---|---|---|
| Node | `node` | `package.json`, `package-lock.json` |
| One Rust crate | `rust` | `Cargo.toml`, `Cargo.lock` |
| Python | `python` | `pyproject.toml`, `setup.py`, `__init__.py` |
| Go | `go` | Only the changelog; the tag is the version |
| Anything else | `simple` | `version.txt`, if there is one |

Every other place that holds the version goes under `extra-files` in the package, or it falls behind:

```json
"extra-files": [
  { "type": "json", "path": ".claude-plugin/plugin.json", "jsonpath": "$.version" },
  { "type": "toml", "path": "Cargo.toml", "jsonpath": "$.workspace.package.version" },
  { "type": "toml", "path": "Cargo.lock", "jsonpath": "$.package[?(@.name.value=='my-crate')].version" }
]
```

A Rust workspace whose crates share `workspace.package.version` uses `simple` with `extra-files`, one `Cargo.lock` line
for each crate. The script writes them; a crate added later needs its own line, or `--locked` builds fail after a
release.

These files make one version for the whole repository. Packages with versions of their own need an entry each under
`packages`, and `release.yml`, `notes.py` and `milestone.sh` would have to be adapted. Ask the user before going there.

**Starting point.** The script takes the version from the newest `v*` tag, or else from the project's files, or else
0.1.0. That version counts as released already: from 0.4.0, the first `feat` makes 0.5.0. `bootstrap-sha` keeps older history out of the first release notes.

## 3. Set up GitHub

These change the repository's settings for everybody who uses it, so tell the user what you will change and wait for
their yes. `R` is `owner/name`. The first two come before the setup pull request is merged, the third after it.

**Squash only, with the pull request's words.** Without this, GitHub may join the branch's commit messages instead, and
release-please reads the wrong text.

```bash
gh api -X PATCH "repos/$R" -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
  -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY
```

**A token for the release pull request.** There are two ways:

- *A GitHub App* (better). A pull request opened with the workflow's own token starts no other workflows, so its checks
  never run. One opened by an app does start them. The app needs read and write on contents, pull requests and issues,
  and must be installed on this repository. The user creates it and enters the key themselves: the variable
  `RELEASE_APP_CLIENT_ID` and the secret `RELEASE_APP_PRIVATE_KEY`. One app serves all their repositories, so ask
  whether they have one already.
- *The workflow's own token.* Nothing to create, but Actions must be allowed to open pull requests:

  ```bash
  gh api -X PUT "repos/$R/actions/permissions/workflow" -f default_workflow_permissions=read \
    -F can_approve_pull_request_reviews=true
  ```

**Protection of the default branch.** Put it on after the setup pull request is merged, since the check it asks for has
to exist first:

```bash
gh api -X POST "repos/$R/rulesets" --input .github/main-ruleset.json
```

- Without the app, leave out the `required_status_checks` rule. The check would never run on the release pull request,
  and it could never be merged:

  ```bash
  jq 'del(.rules[] | select(.type == "required_status_checks"))' .github/main-ruleset.json |
    gh api -X POST "repos/$R/rulesets" --input -
  ```

- For a private repository on the Free plan GitHub answers 403. Tell the user that nothing will then stop a direct push,
  and that the rule is ready for when the plan changes or the repository becomes public.

## 4. Check the first run

After the merge, look at the "Release" workflow (`gh run list --workflow release.yml`). No release pull request is
expected until a `feat`, `fix` or `perf` lands. Say so, or it looks as if nothing works.

Bots need the same titles. For Dependabot, set `commit-message: { prefix: "build", include: "scope" }` in
`.github/dependabot.yml`.
