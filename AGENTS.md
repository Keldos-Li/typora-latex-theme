# AGENTS.md

This repository contains LaTeX Theme and its companion extension, LaTeX Toolkit, for Typora 2. The Typora 1 theme is maintained on the `typora-1` branch.

## Before You Start

Read the sections relevant to your task and inspect the existing implementation before changing code.

| Document | Scope |
|---|---|
| `docs/development.md` | Project structure, component design, packaging, and testing |
| `docs/releasing.md` | Versioning, GitHub Releases, and updates to the Typora theme and extension stores |
| `CONTRIBUTING.md` | Development environment, commits, and pull requests |

## Development

- Edit theme sources in `theme/src/` and extension sources in `toolkit/src/`. Keep the theme usable without the extension.
- When changing a shared setting, check that users can update either component independently.
- When adding, removing, or renaming packaged files, update the file lists in `scripts/build.py` as needed. Do not edit or commit generated files under `dist/`.

## Build and Verification

Follow the testing guidance in `docs/development.md`. Run commands from the repository root.

- After source or packaging changes, build both packages with `python3 scripts/build.py`. If package contents changed, verify the files in each affected archive and its corresponding directory under `dist/store/`.
- Run `node --check <file>` for each JavaScript file you change.
- Compare layout changes using `resources/essay-template.md`. For print styles, compare PDFs exported from Typora.
- When changing heading numbering, use `tests/fixtures/` to compare the numbers in the document, table of contents, and outline.

Report static checks, build results, and tests performed in Typora separately. State which relevant checks you could not run.

## Commits and Releases

- Write commit messages and pull request titles in English. Follow `CONTRIBUTING.md`.
- Check workflow triggers before testing release changes. Do not push tags or publish a release to test the workflow.
