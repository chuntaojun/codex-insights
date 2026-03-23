# codex-insights

`codex-insights` turns local Codex session artifacts into a structured report. It scans `history.jsonl`, `session_index.jsonl`, and `sessions/**/*.jsonl`, then summarizes repeated themes, retry hotspots, verification gaps, and successful plan-to-implementation loops.

The current implementation is heuristic-first. It is meant to help you spot patterns quickly, not serve as a perfect audit log.

## Features

- CLI-first workflow with Markdown and HTML output
- Chinese report output by default, with optional English output
- Detects repeated work themes across sessions
- Flags retry-heavy commands, missing verification, and over-exploration
- Highlights successful closed-loop sessions
- Works directly against local Codex data under `~/.codex` by default

## Installation

```bash
pip install .
```

Or run it directly from source:

```bash
PYTHONPATH=src python3 -m codex_insights --days 30 --max-sessions 50
```

## Usage

```bash
insights --days 30 --max-sessions 50
```

```bash
insights --lang en --days 7 --max-sessions 20
```

```bash
insights --format html --open
```

```bash
insights --output ./reports/team-audit --format both
```

### Options

- `--days`: analysis window in days. Default: `30`
- `--max-sessions`: maximum number of deduplicated sessions. Default: `50`
- `--lang`: `zh` or `en`. Default: `zh`
- `--history-path`: path to `history.jsonl`
- `--session-index-path`: path to `session_index.jsonl`
- `--sessions-root`: path to the Codex sessions directory
- `--format`: `markdown`, `html`, or `both`
- `--output`: output file path or base path
- `--open`: open the generated report in the system browser

## Data Sources

By default the tool reads from:

- `~/.codex/history.jsonl`
- `~/.codex/session_index.jsonl`
- `~/.codex/sessions/**/*.jsonl`

If your Codex data lives elsewhere, pass explicit paths with the CLI flags above.

## Output

Reports are written to `./reports/` by default and include:

1. Scope
2. Summary
3. Session Overview
4. Repeated Patterns
5. Frictions
6. Effective Behaviors
7. Recommendations
8. Evidence Appendix

## Development

Run tests:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Privacy

This tool works on local files. Review generated reports before sharing them externally, because session prompts and paths may contain sensitive information.

