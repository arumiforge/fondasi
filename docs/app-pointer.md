# Pointer block for app repositories

New or existing repository: follow [adopting.md](adopting.md) (skill `fondasi-adopt`); it adds this block as part of
the base. `templates/repo/CLAUDE.md` already contains it.

Paste this block into every app's `CLAUDE.md` (adapt the first line). It is how a Claude session in that app
finds the shared references without the user explaining them again. Fondasi is a reference, not binding (F-052): the
block says so, asks for an interview before anything is adopted, and keeps the commit rule as the only fixed one.

```markdown
## Fondasi (shared rules, data and skills)

This app uses `arumiforge/fondasi` (Arumi Studios' shared foundation) as a **reference, not as binding rules**
(Fondasi F-052). When the work touches the server or deploys, file storage (S3/R2), integration settings (env vs
panel, Turnstile), shared reference data (regions, schools, calendars, Dapodik lists, athletics), Indonesian
user-facing text, security, personal data, UI design or visual assets for Codex: attach the repository
(`add_repo arumiforge/fondasi`), read its `CLAUDE.md` and use its skills as references (`fondasi-server`,
`fondasi-data`, `fondasi-web`, `fondasi-ui`, `fondasi-feedback`, `fondasi-visual`, `fondasi-ai`, `fondasi-guides`,
`bahasa-indonesia-plain`), adapted to this app's conditions.
- **Interview first, every time:** before turning anything from Fondasi (a rule, feature, data set, template or skill)
  into new content here, tell the user what you would take (Fondasi page or set and version), what you would change
  for this app and what you would leave out, and wait for the answer; record it as a `D-…` decision citing the source.
- **Updates on request:** Fondasi keeps changing. When the user asks ("cek Fondasi"), compare `fondasi.lock` and the
  `D-…` decisions that cite Fondasi with its current versions and decisions, report what is new, take nothing
  without the interview.
- **Fixed everywhere:** commits as `Arumi Studios <arumiforge@gmail.com>` with no AI attribution.
Shared data and skills, once adopted, are copied with `tools/fondasi-sync` (`fondasi-sync <set>`, `fondasi-sync skill
bahasa-indonesia-plain`; versions in `fondasi.lock`), never edited by hand.
```

Also copy `templates/repo/` (`AGENTS.md`, `.githooks/commit-msg`, `.github/workflows/commit-policy.yml`) into every new
repository, and `templates/ai/` when the app needs visual assets (Codex).
