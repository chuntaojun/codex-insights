---
name: insights
description: Analyze local Codex session history and generate a structured insights report with repeated patterns, retry hotspots, verification gaps, and successful delivery loops. Use when the user asks to review recent Codex work, inspect local Codex history, extract workflow patterns, or produce a local `/insights`-style report.
---

# Insights

## When To Use

- The user wants a retrospective on recent Codex sessions.
- The task is to inspect local Codex history instead of changing one project.
- The user wants evidence-backed workflow patterns, friction signals, or improvement suggestions.

## Workflow

1. Decide the analysis window.
   - Default window: last 30 days
   - Default cap: 50 sessions
   - Narrow it when the user asks for a recent slice such as 7 days
2. Run the bundled launcher:

```bash
python3 scripts/run_insights.py --days 30 --max-sessions 50
```

3. Use explicit language or output options when needed:

```bash
python3 scripts/run_insights.py --lang en --days 7 --max-sessions 20
python3 scripts/run_insights.py --format html --open
python3 scripts/run_insights.py --output ./reports/codex-insights
```

4. Review the report critically.
   - Treat the output as heuristic analysis, not ground truth.
   - Separate factual observations from your interpretation.
   - Check whether retries or missing verification are real problems rather than expected loops.

## Bundled Resources

- `scripts/codex_insights.py`
  - Main report generator
- `scripts/run_insights.py`
  - Stable launcher that resolves the bundled script path

## Output

The generator writes Markdown and HTML by default. Reports go to `./reports/` unless `--output` is provided.

Sections include:

1. Scope
2. Summary
3. Session Overview
4. Repeated Patterns
5. Frictions
6. Effective Behaviors
7. Recommendations
8. Evidence Appendix

