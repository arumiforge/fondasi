---
name: fondasi-adopt
description: Bring any Arumi Studios repository (new or existing, any stack) onto the Fondasi base — read the repo, audit it against Fondasi's rules (conventions, Indonesian for users, web baseline, UI, feedback, settings/storage, server contract, shared data, visual assets), write docs/fondasi-audit.md, interview the user for app-specific decisions, and set up CLAUDE.md, AGENTS.md, hooks, CI, progress and decisions from the templates. Use when the user asks to audit or review a repo against Fondasi, to adopt Fondasi, or starts work in a repo that has no Fondasi pointer yet.
---

# Adopt Fondasi

Follow `docs/adopting.md` in Fondasi: read → audit → ask → set up the base → plan.

- Fondasi is a reference, not binding (F-052): nothing is taken into the app before an interview with the user
  (take as is, adapt how, or leave out), recorded as a `D-…` decision with the Fondasi source and version. Only the
  commit rule (Arumi Studios identity, no AI attribution) is fixed. Never copy another app's own choices.
- Later additions and update checks: interview every time something new is taken; check Fondasi for newer data or
  rules only when the user asks, report, take nothing without the interview.
- Audit first, change nothing until the user agrees; report in `docs/fondasi-audit.md` (table: area, rule, status
  ok/partial/missing/n/a + reason, evidence file:line, fix, effort S/M/L), with the Fondasi commit it was checked against.
- Ask what the repository cannot answer and what to take from Fondasi, a few questions at a time; record answers as
  the app's `D-…` decisions.
- Base setup in small PRs from `templates/repo/` (and `templates/ai/` when visuals are needed); keep what the repo
  already has; leave app-specific sections as placeholders for the user to decide.
- End with ordered next steps in the app's `docs/progress.md`; the user chooses the order of the fixes.
