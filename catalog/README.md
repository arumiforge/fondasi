# Domain knowledge catalogue

This catalogue connects source evidence to school capabilities, data sets, and decisions recorded by applications.
Start in the [generated index](index.md) to browse by topic or follow a school capability back to its evidence.

Education capabilities and derived data target **SD, MI, SMP and MTs** (F-054). For a source that covers several
levels, cite the part applicable to the target. For an idea transferred from another level, record the original
level and context, target level and need, reusable pattern, changes and limitations, and how to validate the
adaptation. Use it as evidence for a proposal and label the basis of the claim. Verify policy applicability
against sources that govern the target levels.

## Records

Each `sources/<topic>.json` file is an array of source records. Topic filenames and source IDs use lowercase
letters, digits, and hyphens. Keep a source ID stable within an edition. Give a new edition its own ID.

| Source field | Value |
| --- | --- |
| `id`, `title`, `publisher` | Stable ID, official title, and issuing body or platform publisher |
| `kind` | `regulation`, `guidance`, `material`, `platform`, or `research` |
| `edition`, `issued` | Printed document number or edition, and `YYYY-MM-DD` when known. Use JSON `null` for unknown values |
| `url`, `source_notes` | Official page or direct file URL, and a repository path to the provenance notes under `sources/`. At least one is required. Use `null` for a value that is unavailable |
| `rights` | Licence, or the source and scope of permission for the copy. For link-only entries, record known terms or that reuse has not been established |
| `status` | `current` for the edition used as a reference, `superseded` for a replaced edition, `withdrawn`, or `unverified`. Confirm applicability and legal force in the source itself |
| `artifact` | `{ "path": "sources/…", "sha256": "…" }` for a copy in Git, or `null` for a link-only entry |
| `supersedes` | Array of source IDs replaced by this edition. Set those records to `superseded` |

`capabilities.json` is an array of records for ideas or capabilities in the
[school administration catalogue](../docs/school-admin.md).

| Capability field | Value |
| --- | --- |
| `id`, `feature`, `summary` | Stable lowercase ID, existing `ADM-…` ID, and a short description of the capability |
| `evidence` | Array of `{ "source": "source-id", "locator": "section, page or heading used" }` entries |
| `datasets` | Array of existing `data/` set names that support the capability |
| `decisions` | Array of `{ "app": "owner/repo", "id": "D-…", "url": "https://…" }` entries for recorded application decisions. An empty array means no decision has been linked |

## Update and review

1. Verify the document against its issuer and record identifiers and scope from the actual file. Use the public
   collection procedure in [data requests](../docs/data-requests.md) and the licence information in
   [Third-party notices](../THIRD_PARTY_NOTICES.md). Keep account records and personal data out of the catalogue.
2. Keep permitted originals in `sources/` and reference existing copies when available. Store derived data under
   `data/`, with the existing manifest and checksum procedure. Describe platform workflows as observations and cite
   the underlying rule separately when a capability depends on one.
3. For a full replacement, record the new edition and its `supersedes` relationship. Review the affected data sets
   and capabilities. The generated index flags capabilities that still cite an edition whose status has changed.
   Update their evidence after checking the new pages. Remove an old active-branch file when the review confirms
   it can be retired and set its `artifact` to `null`. Keep its provenance notes and edition record. Git keeps prior
   versions. Record partial amendments and
   documents for different jurisdictions or school years as separate references when both still apply.
4. With Python 3.11 or later, run `tools/catalog-check --write`, then `tools/catalog-check` and `tools/data-check`.
   Include the source, derived data, evidence updates and generated index needed for the change in the same review.

Application decisions stay in the adopting repositories. Use the interview and decision process in F-052 when
adapting a capability. Link an application decision here once it has been recorded.
