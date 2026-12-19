# Education research round 01

Start five independent sessions from `arumiforge/fondasi` on `main` in the **fondasi** Codex Cloud environment.
Give each session the common prompt and exactly one of the track prompts below.

**Education target for all five tracks: SD, MI, SMP and MTs** (F-054). Evidence from other levels may
support a documented adaptation to one of these levels.

## Common prompt for every session

```text
You are running one research track for the Fondasi education domain knowledge base in Codex Cloud.
Use the fondasi Cloud environment and work in its arumiforge/fondasi checkout. Start from current
origin/main containing F-053 (PR #56). Read AGENTS.md, docs/agent-workflow.md, catalog/README.md,
and the relevant sections of docs/school-admin.md before starting. Use the branch and single
output file specified in your track. Keep the shared catalogue and generated index available
for the integration session by limiting this PR to the assigned report.

Target SD, MI, SMP and MTs in all findings and proposals (F-054). For multi-level sources,
cite the portions applicable to a target level. For an idea from another level, document
the original context, a specific target level and need, the reusable pattern, what must
change, limitations, and a testable validation plan. Label the proposed transfer separately
from evidence observed at the original level. Verify that any policy or mandatory requirement
applies to the target schools before treating it as a rule.

Give every delegated session and sub-agent a detailed English prompt with explicit ownership,
evidence requirements, acceptance checks, and handoff. If you delegate, use disjoint work and
review each result. Use a planning ceiling of 300,000 tokens for this session and its delegated
work when usage is available. Review scope around 200,000 and prepare a handoff by 240,000.
When there is no usage meter, follow the sample bounds in your track. Record the search cutoff
and what remains to check if the track needs a continuation.

Write the report in English. Retain official Indonesian titles and labels. Use public material
and record the stable URL, publisher, publication or update date when known, retrieval date,
and exact location supporting a claim. Label direct observations, publisher claims, study
findings, policy interpretations and proposed ideas according to their evidence. Record
unknowns explicitly. Keep account records, identifiable personal data and credentials out
of the output. Use links and short original summaries for material with unresolved reuse rights.

For each finding, record the problem or opportunity, evidence and locator, relevant Indonesian
school roles or levels, possible product adaptation, and verification still needed. Link an
existing ADM ID when it fits. End with a short shortlist for integration, including proposed
source entries and prioritized capabilities. Write no adoption decision for another repo.

Run tools/catalog-check, tools/data-check and git diff --check. Verify your source links and
check that the diff contains only the assigned report. Commit with the repository identity and
conventions, then open a PR into main. The owner authorizes merge for your own PR in this
research round only when GitHub checks are all green and the PR is mergeable. Recheck the
exact PR head before merging. Report the PR URL, verified outcomes, limitations, and next step.
```

## 1. Indonesian school ecosystem products

```text
Track: Map publicly documented products that offer multi-module school ecosystems in Indonesia.
Branch: research/education-competitors-round-01
Own only: docs/research/education/competitors-round-01.md

Select six to eight active products with administration, learning or parent workflows
relevant to SD, MI, SMP or MTs. Include transferable workflows from products serving other
levels when you can substantiate the proposed adaptation. Start with the product's official
site, documentation, public demo or app-store listing. State when a claim is only documented
by a vendor. Compare which roles and levels are served and which public workflows are visible
for student and staff data, academic administration, communication and learning. Record
pricing or deployment claims only when the source states them.

Produce a comparable matrix with evidence for each product and three to five product
opportunities tied to actual school needs. For each opportunity, describe the workflow and
the outcome a school could verify. Record feature areas where public evidence is insufficient.
```

## 2. Education research from the latest 24 months

```text
Track: Review education studies published in the 24 months ending on your search date.
Branch: research/education-studies-round-01
Own only: docs/research/education/studies-round-01.md

Record the search date, inclusive date range, source collections or search terms, and inclusion
criteria. Select six to eight verifiable studies relevant to teaching, assessment or school
administration in SD, MI, SMP or MTs. Prioritize Indonesian school settings and state when a
result comes from a different context. Prefer journal publisher pages, DOIs, government research or institutional
repositories. Record study design, participants and setting, supported result, limitations,
and whether you reviewed the full public paper or its abstract.

Identify three to five product hypotheses. For each, explain who would benefit, what feature
or process could be tested, what success could look like, and what the study leaves uncertain.
Keep research findings and proposed adaptations distinguishable.
```

## 3. Indonesian education policy watch

```text
Track: Establish the first policy watch for changes affecting Indonesian school applications.
Branch: research/education-policy-round-01
Own only: docs/research/education/policy-round-01.md

Select five to eight high-impact official items covering curriculum, assessment or GTK work
applicable to SD, MI, SMP or MTs.
Look for adopted rules with upcoming effect or transition dates and official drafts with
material consequences. Verify identifiers, signed text and dates against JDIH, the issuer or
an official government publication. Record status as of the search date: draft, published
with future effect, effective, amended, replaced, or withdrawn as supported by the source.
Keep publication and effective dates distinct. Record transition details, affected levels
or jurisdictions, replaced provisions, and exact articles or attachments.

For each item, map affected roles, forms, workflow steps, validation rules or data sets to
existing ADM entries where possible. Record the event that should trigger another review.
End with a prioritized list of changes that would need application work and the evidence
required before implementation.
```

## 4. School workflow problems and edge cases

```text
Track: Map cases faced by Indonesian educators and education personnel.
Branch: research/education-edge-cases-round-01
Own only: docs/research/education/edge-cases-round-01.md

Select eight to ten cases across administration, teaching and assessment in SD, MI, SMP or MTs. Cover several
roles, such as teachers, school operators, principals and administrative staff. Start
from public official help articles, government guidance, published studies, and documented
product workflows. For each case, write a generic scenario with role, school level when
relevant, starting state, trigger, broken assumption, impact, legitimate resolution,
and one testable acceptance scenario.

Distinguish a documented case from a hypothesis for future interviews. Do not reproduce real
people's details or request account records. Map each case to an ADM entry where possible
and identify three cases with the clearest evidence and highest product impact. Describe
what additional field evidence would change your priority.
```

## 5. Ruang GTK source inventory and capability map

```text
Track: Map every Ruang GTK service area and establish the first intake queue for official documents.
Branch: research/ruang-gtk-round-01
Own only: docs/research/education/ruang-gtk-round-01.md

Start from https://guru.kemendikdasmen.go.id/ and the official Ruang GTK help centre:
https://pusatinformasi.rumahpendidikan.kemendikdasmen.go.id/hc/id/categories/44586577246105-Ruang-GTK
Read sources/asesmen-rapor/SOURCE.txt and catalog/sources/asesmen.json to identify material
already present in Fondasi. Verify the official menu labels and map each documented area,
including Dokumen Rujukan, CP & ATP, Perangkat Ajar, Asesmen Murid, Ide Praktik, Bukti Karya,
Video Inspirasi, Pelatihan Mandiri, Komunitas, Pengelolaan Kinerja, Refleksi Kompetensi,
Sertifikasi Pendidik, Diklat, Seleksi Kepala Sekolah and Kelas. Record the actors, workflows,
document types, support URL and verification status for each area. Label login-only areas
described by documentation separately from workflows you can directly observe.

Prioritize the official Dokumen Rujukan categories and material on Pembelajaran Mendalam,
current curriculum, teaching and assessment, Pengelolaan Kinerja, and Refleksi Kompetensi.
Build a first register of 12 to 20 verified public entries relevant to SD, MI, SMP or MTs.
Label any candidate from another level as a proposed adaptation and explain its use in the
target level. For each entry, record the menu or
category, issuer, edition or number, landing URL, file URL when available, reuse terms,
existing Fondasi match, and proposed destination. Verify the edition against the document
itself. Use the 10/2025 and 12/2025 mismatch already described in sources/asesmen-rapor/SOURCE.txt
as a check against relying on the listing title alone. Identify official documents published
outside Ruang GTK when they are the canonical copy of an item listed there.

Classify intake entries as already present, candidate for a source copy, potential edition
replacement, link only, or needs verification. Mark creator-uploaded work separately from
official ministry material. Keep account, class, learner and performance records out of
the report. Record which categories were fully enumerated, which were sampled, and where a
follow-up is needed. End with the next collection batch and three to five capabilities tied
to existing ADM entries where they fit. The integration session reviews candidates and adds
eligible source files and catalogue entries.
```
