# Fondasi

Shared foundation for every Arumi Studios application (education, athletics, school admission and related
services), whatever its stack. Private; proprietary (`LICENSE`).

The education target is **SD, MI, SMP and MTs**. Ideas from other levels can enter the catalogue through a
documented adaptation to those schools or madrasahs (F-054).

Browse the [domain knowledge index](catalog/index.md) to trace school capabilities to official sources and data
sets, find a document edition, or follow an application decision. Use the [catalogue guide](catalog/README.md) to
add or update an entry. The [roadmap](docs/domain-knowledge-roadmap.md) records the cross-domain scope, research
and adoption workflow, and proposed web phase.

| Folder | What |
| --- | --- |
| `catalog/` | Sources by topic, school capabilities, application decision links, and a generated index |
| `sources/` | Original documents and provenance used by the catalogue and data sets |
| `server/` | `setup.sh` (prepare a VPS, fresh or already in use), `check.sh` (read-only state + next command), `templates/` |
| `data/` | Public reference data with versions and checksums: regions, schools, academic-year rules… ([catalogue](data/README.md)) |
| `tools/` | `fondasi-sync` (copy a data set or a skill into an app at a pinned version), `data-check`, `catalog-check`, converters |
| `docs/` | Reference rules (F-052): [server playbook](docs/server-playbook.md), [app contract](docs/app-contract.md), [servers](docs/servers.md), [settings](docs/settings.md), [storage](docs/storage.md), [data](docs/data.md), [conventions](docs/conventions.md), [web baseline](docs/web-baseline.md), [UI](docs/ui.md), [feedback](docs/feedback.md), [agent workflow](docs/agent-workflow.md), [assets](docs/assets.md), [AI assistant](docs/ai-assistant.md), [guides](docs/guides.md), [visual assets](docs/visual-assets.md) — index in [docs/README.md](docs/README.md) |
| `templates/` | `repo/` (AGENTS.md, commit hook, commit-policy CI) and `ai/` (Codex brief kit) for every new repository |
| `.claude/skills/` | Agent skills shared by every repo: `fondasi-adopt`, `fondasi-session`, `-server`, `-data`, `-web`, `-ui`, `-feedback`, `-visual`, `-ai`, `-guides`, `bahasa-indonesia-plain` |

**Start in another repository**: [docs/adopting.md](docs/adopting.md) (paste its starter prompt in a Claude session of that repo).
Apps point to Fondasi from their `CLAUDE.md` ([docs/app-pointer.md](docs/app-pointer.md)) and copy data and skills
with `tools/fondasi-sync`; nothing here is a runtime dependency. Everything here is a **reference, not binding**
(F-052): each repository adapts what fits after an interview with the user; only the commit rule (Arumi Studios
identity, no AI attribution) is fixed everywhere.
