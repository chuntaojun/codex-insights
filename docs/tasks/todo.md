# Todo

## Plan

- [x] Inspect the existing `insights` implementation and identify what must change for open source release.
- [x] Scaffold an independent Python CLI project in the current directory.
- [x] Migrate the core `insights` analysis logic and remove machine-specific hardcoded paths.
- [x] Add repository metadata for open source release: `README.md`, `LICENSE`, `.gitignore`, GitHub Actions.
- [x] Add basic tests and run local verification.
- [x] Record the final review and verification results in this file.

## Review

- Built an open-source-ready Python CLI project around the `insights` feature in the current directory.
- Replaced user-specific hardcoded paths with portable defaults based on `~/.codex` and local `./reports/`.
- Added Markdown and HTML report generation, packaging metadata, and a GitHub Actions workflow.
- Verified with `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
- Verified the CLI entrypoint with `PYTHONPATH=src python3 -m codex_insights --help`.
- Verified the empty-data behavior with a no-session run, which exits cleanly with a readable message.

## Follow-up Plan

- [x] Restructure the repository into a Codex skill repository centered on `insights/`.
- [x] Move the report generator into `insights/scripts/` and expose it through `insights/SKILL.md`.
- [x] Replace generic package-oriented docs with skill-oriented installation and usage docs.
- [x] Re-run tests against the skill scripts and update CI if needed.
- [x] Commit, push, and then refresh GitHub metadata/release once the structure matches the intended skill format.

## Follow-up Review

- Corrected the repository shape from a generic Python CLI package to a Codex skill repository.
- Added `insights/SKILL.md`, `insights/agents/openai.yaml`, and bundled scripts under `insights/scripts/`.
- Removed the package-centric `pyproject.toml` and `src/` entrypoints so the repository now matches skill distribution expectations.
- Updated the root README to explain skill installation, Codex trigger prompts, and direct script usage.
- Updated tests and CI to validate the bundled skill script directly.
- Verified with `python3 -m unittest discover -s tests -v`.
- Added an English-first bilingual README and a synthetic sample report under `examples/`.
- Corrected the README layout to split English and Chinese into `README.md` and `README_zh.md`.
