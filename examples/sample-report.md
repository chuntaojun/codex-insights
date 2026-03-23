# Sample Insights Report

This is a synthetic example that shows the shape of a generated report.

中文说明：这是一个示例报告，用来展示输出结构，不对应真实用户会话。

## Scope

- Generated at: 2026-03-23 15:40 UTC
- Window: last 30 days
- Sessions analysed: 18
- Session cap: 50

## Summary

- Analysed 18 sessions from the last 30 days.
- 6 sessions contained explicit user correction signals.
- 5 sessions performed implementation work without clear verification.
- 7 sessions formed a full plan -> implementation -> verification loop.
- Average tool calls per session: 11.3.

## Repeated Patterns

- Repeated theme: `oauth / callback / login` | sessions=4 | mentions=9
- Repeated theme: `github / release / workflow` | sessions=3 | mentions=6
- Retry command: `curl -I http://localhost:<num>` | calls=7 | failures=2

## Frictions

- Rework-heavy session: `Fix oauth callback timeout` | corrections=2 | continues=1
- Missing verification session: `Polish README and repo metadata` | implementation=3 | verification=0
- Over-exploration session: `Investigate CI failure pattern` | exploration=14 | landing=3

## Effective Behaviors

- Successful session: `Package insights as codex skill` | plans=2 | implementation=5 | verification=2
- Successful session: `Prepare v0.1.0 release` | plans=1 | implementation=3 | verification=1

## Recommendations

- Turn recurring themes like `oauth / callback / login` into a reusable workflow or checklist.
- Make verification a default closeout step and keep at least one concrete artifact.
- Wrap retry-heavy local health checks in helper commands to reduce manual reruns.
