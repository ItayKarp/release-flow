# release-flow: rules for changes

## Changes and releases

**Never push to `main`.** Work on a branch, `type/what-it-is`, and open a pull request. It is squashed into one commit:
its title and description become the commit on `main`, and release-please makes the next version and the release notes
from them. Every commit on the branch follows the same form. The check "Title and description" fails otherwise.

```
type(scope): What changed, as a sentence

What it means for the person who uses this: what they can do now, or what was
wrong and how it is now.

- Details as points.

Internal: what only a developer needs. It stays out of the release notes.
```

1. **Type:** what a user would notice. Something new is `feat` (raises the middle number); a fault put right is `fix`
   and the same thing faster is `perf` (both raise the last number); nothing they'd notice is `docs`, `test`,
   `refactor`, `build`, `ci` or `chore`.
2. **Scope:** the part of the project. The scopes in `.github/notes.json` sort the change into an area of the notes.
   Leave it out if none fits.
3. **Every change has a description,** whatever its type. No `#` headings in it.
4. **If people have to do something, or lose something,** put `!` before the colon and add a line
   `BREAKING CHANGE: ` that says what to do.
5. **Several changes in one pull request:** put the others under the first, each after an empty line, with a title and a
   description of its own.
6. **No attribution lines:** no `Co-authored-by`, no "Generated with".
7. **Never edit a version by hand,** nor `CHANGELOG.md` or `.release-please-manifest.json`, and never make a version tag.
8. **Merging the release pull request** ("chore(main): release X.Y.Z") is the release, and the owner's decision. So is
   the first number: a line `Release-As: X.Y.Z` in a description only when the owner names the version.

Check a message with `python3 .github/notes.py message <file>`.
