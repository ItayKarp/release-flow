# Changelog

## [0.2.1](https://github.com/ItayKarp/release-flow/compare/v0.2.0...v0.2.1) (2026-12-24)

### Fixed

- **A new release pull request has its full descriptions at once** ([#3](https://github.com/ItayKarp/release-flow/issues/3)) ([73754c9](https://github.com/ItayKarp/release-flow/commit/73754c9166f2b9f312982176cd5410a165d232fe))<br>The notes of a release could show only the titles of the changes, when the release was merged soon after its pull request was opened. It happened to 0.2.0. Now the descriptions are there from the start.

  - If the workflow can't find a release pull request that was just made, it fails and says so. Before, it passed without a word.
  - A repository that was set up before this needs the new `.github/workflows/release.yml`.

## [0.2.0](https://github.com/ItayKarp/release-flow/compare/v0.1.0...v0.2.0) (2026-12-24)


### New

* Claude follows one git workflow in every repository ([#1](https://github.com/ItayKarp/release-flow/issues/1)) ([72343a4](https://github.com/ItayKarp/release-flow/commit/72343a40b324996ad7dcef7b1c605c32027bb2df))
