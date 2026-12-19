# Fondasi domain knowledge roadmap

Fondasi is the shared starting point for designing Arumi Studios applications in Indonesia. Its education
target is **SD, MI, SMP and MTs** (F-054). A team can discover
what is already in the repository, trace a capability to its evidence and edition, check what changed, and
decide what to adapt for a particular application.

## What is in place

[F-053](decisions.md) establishes provenance, domain modelling, capability mapping, and traceability. The
[catalogue](../catalog/README.md) has a [generated index](../catalog/index.md), edition replacement records,
school capability links and GitHub Actions validation. It builds on the existing [data catalogue](../data/README.md),
source archive and versioned data sync. The [Cloud research briefs](education-research-round.md) cover Ruang GTK,
school ecosystem competitors, recent education research, policy changes, and school workflow cases.

## Scope beyond the first catalogue

Organise discovery by both domain and record type. The record types include originals, research findings, data
sets, design guidance, capabilities and application decisions. Use a single source record for an edition and
link it wherever it applies.

| Area | What Fondasi should make discoverable |
| --- | --- |
| Education (SD, MI, SMP and MTs) | Official guidance, curriculum, Pembelajaran Mendalam, teaching materials, assessments, AKM within AN, TKA, staff performance and competency reflection. Cover Ruang GTK, Ruang Murid, other public sources, and school ecosystem products. Document transferable innovations from other levels with their target need, changes and validation. |
| Territory and shared reference data | Village, district and other administrative codes, boundaries, schools and other reference data, with source, stable codes, coverage and the version used by each application. |
| Sport in Indonesia | Rules, age or eligibility categories, events or disciplines, competition formats, scoring and results across sports. Keep the issuing authority, jurisdiction and season visible. Athletics provides the existing example for extending coverage. |
| Indonesian application design | Reusable UI and UX guidance, Indonesian language conventions, form patterns, accessibility, and feedback. Link the applicable Fondasi decision or source and leave application-specific choices with the adopting team. |

The current capability validator uses the school ADM register. When another domain has a feature register,
extend a capability reference to identify its register and feature ID. Check the cross-domain structure first
against [`wilayah`](../data/wilayah/manifest.json), [`atletik-hasil`](../data/atletik-hasil/manifest.json)
and [the UI guidance](ui.md), which exercise three different ways an application uses Fondasi.

## Education research and evidence

Start with the [five Cloud research tracks](education-research-round.md). Add Ruang Murid and other publicly
accessible education services in later source rounds. For Ruang GTK, map documented service areas and collect
official public records by category. Record coverage and access gaps, verify the actual edition and publisher,
and record creator work and third-party content with its own provenance and reuse terms.

For a product comparison, distinguish observed workflows from a publisher's claims. For studies, record the
rolling 24-month search period, participants, context, research design and limitations. For policy, distinguish
draft, publication, effective date, transition and applicability. For school workflow cases, record the role,
trigger, impact, resolution and a testable acceptance scenario. Label field reports and hypotheses separately.

From those records, connect **source → finding → need or idea → capability → application decision**. Prioritise
ideas by the school need, source strength and a testable outcome. A research report can propose a capability
before an application decides to implement it.

For cross-level ideas, distinguish the original evidence from the proposed design in SD, MI, SMP or MTs.
For example, a portfolio workflow used at SMA can inform an SMP proposal after adapting how evidence is
collected and reviewed. Verify the SMP workflow and any applicable rules separately before adoption.

## Source and adoption lifecycle

Keep the catalogue and eligible original documents directly available from Git. Record the canonical issuer,
edition, provenance, reuse conditions and checksum. A later edition that fully replaces an older one can become
the current copy. Keep the old edition's metadata and replacement link, review affected evidence and data, and
retire its active-branch file once the review confirms it can be removed. The earlier revision retains the
file in Git history. Partial amendments and rules for different years or jurisdictions may remain applicable
alongside the original.

An adopting application starts from the matching source, capability, data set or design guide. Follow the
[F-052 adoption procedure](adopting.md) and record the scoped decision as `D-…` in the application repository.
Pin data set copies with [`fondasi-sync` and `fondasi.lock`](data.md#using-a-set-in-an-app-any-stack).
Compare pinned versions when the user requests an update and report the affected decisions and behaviour.

## Cloud work and web roadmap

Use [separate Cloud sessions](agent-workflow.md#cloud-session-briefs-and-working-budget) with detailed English
prompts, disjoint file ownership and bounded research batches. The session budget is a 300,000-token planning
ceiling with a handoff target around 240,000. Keep research output and open questions in the branch for the next
session. Integrate curated evidence through PRs with reproducible catalogue and data checks.

After the indexed catalogue has been exercised across domains and through document updates, consider a
read-only internal web catalogue. The proposed stack is **Cloudflare Workers with Hono** for the web and API.
Start from an index generated from a Git revision. **R2** can serve copies of preserved documents when useful.
**D1** can provide a query index rebuilt from Git when search or filtering needs SQL. This is a proposal for
the web phase. Confirm the audience and deployment requirements before creating Cloudflare resources.

For that phase, extend GitHub Actions to validate and build the web on PRs and publish an approved build from
`main` to its configured Cloudflare environment. The current GitHub workflows validate the catalogue, data and
commit policy.
