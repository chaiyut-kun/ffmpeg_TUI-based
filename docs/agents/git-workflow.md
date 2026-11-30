# Git & PR Workflow

All changes to `main` go through a dedicated branch and Pull Request.

## Branching Strategy

- Cut a new branch from `main` for each issue or task:
  - Feature work: `feat/issue-<n>-<slug>`
  - Bug fixes: `fix/issue-<n>-<slug>`
  - Documentation / tooling: `docs/<slug>` or `chore/<slug>`
- Do **not** commit feature work directly to `main`.
- Delete the feature branch after the PR is merged.

## Pre-PR Checklist

Before pushing and opening a PR, verify:

1. `uv run pytest` passes with zero failures.
2. `uv run ruff check src tests` passes.
3. `uv run ruff format --check src tests` passes.
4. The `code-review` skill (Standards + Spec axes) has been run on the diff.

## Opening a PR

1. Push the branch:

   ```bash
   git push -u origin <branch>
   ```

2. Open a PR targeting `main` via `gh pr create --base main`.
3. Write the PR title and body in English, following `.agents/skills/pr/SKILL.md` (`Summary`, `Evidence`, `Merge Danger`) and using `GLOSSARY.md` vocabulary.
4. Include `Closes #<n>` in the PR body when the PR resolves a GitHub issue so GitHub closes it automatically upon merge.

## Review & Merge Gate (Learning Mode)

- Stop after opening the PR so the user can review the diff and merge on GitHub. Do **not** auto-merge unless the user explicitly asks.
- Preferred merge method: **Squash and merge** into `main` (keeps one clean commit per issue on `main` and closes the linked issue via `Closes #<n>`), then delete the merged branch.
