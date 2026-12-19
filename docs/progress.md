# Progress

Shared working memory across sessions and Claude accounts. Read first, update last (`fondasi-session`).
No secrets, emails or personal data.

## Current phase

**Domain knowledge catalogue (F-053).** The first round connects existing curriculum, assessment and TKA documents
to the school feature catalogue (PR #56 merged). Work in parallel by source topic or capability under the
[catalogue contribution workflow](agent-workflow.md#catalogue-rounds-in-fondasi). Use the
[catalogue guide](../catalog/README.md) to collect the next batch, starting with official Ruang GTK references for
Pembelajaran Mendalam.

[Education research round 01](education-research-round.md) defines five independent Codex Cloud sessions,
including a Ruang GTK inventory. Review their reports before incorporating findings into shared records.

**Foundation, data round.** Rules and standards are in place (F-001…F-025, merged through PR #4): server flow and
app contract, settings/storage/Turnstile, conventions (Indonesian for everything users see), web baseline, UI and
feedback, Codex visual assets, agent workflow, assets, AI assistant, printing/QR/visitors, guides, decoration without
limits, detailed student data, calendar layers, adoption procedure for any repo. Data sets ready: `wilayah`,
`sekolah` (SD/MI only), `tahun-ajaran`, `skema-siswa`, `kaldik-jateng` (2026/2027). The round now fills the planned
data sets.

Environment: Claude cloud environment **Fondasi** (only `arumiforge/fondasi`, setup `.claude/cloud/setup.sh`, no
PHP/MySQL). The user prefers unrestricted network for it (may switch it to Full in Settings); until then the hosts in
`docs/cloud-environment.md` are allowed. Sources blocked from the cloud go through Claude in Chrome briefs
(`docs/data-requests.md`); the user runs those and uploads the zip.

**Fondasi is a reference, not binding (user, 2026-11-30, F-052):** other repositories adapt what fits after an
interview every time something is taken, check Fondasi for updates only when the user asks; only the commit rule
(Arumi Studios identity, no AI attribution) is fixed everywhere. Write new pages as recommendations, not obligations.

**Standing permission (user, 2026-11-25):** sessions in this repository may merge their own PRs into `main` once CI is
green and there is no conflict, then report (F-026). The GitHub merge API sometimes answers 500/502 for this repository:
retry once later; if it still fails, ask the user to merge in the GitHub UI.

## Active work

| Branch | Session label | Task | Status |
| --- | --- | --- | --- |
| `feat/fondasi-domain-catalog` | session domain catalogue | F-053 catalogue, initial evidence, parallel skills and CI | PR #56 merged |
| `nty/eloquent-davinci-myz72i` | session data-round 6 | R-18 `batas-wilayah`: PR #26 merged (Kudus); PR #28 `presisi` + cross-regency topology | PR #28 merged |
| `nty/sekolah-koordinat` | session data-round 6 | R-17 latitude/longitude for every unit of `sekolah` (F-036) | PR #27 merged |
| `nty/magical-ramanujan-54d9nu` | session data-round 7 (account A) | R-18 `batas-wilayah` for all of Jawa Tengah (Next steps 7); only `tools/converters/batas-wilayah.py`, `data/batas-wilayah/`, `sources/batas-wilayah/` | PR #30 merged; scope stays at Jawa Tengah |
| `nty/magical-ramanujan-54d9nu` | session data-round 7 (account A) | R-10b delivery (POPDA Jateng 2026 juknis, POPNAS age rule) into `atletik-*`; R-06/R-14 search records | PRs #34, #35 merged |
| `pw/practical-thompson-r2to0p` | session data-round 8 | R-11 `atletik-rekor` (PR #36); PASI Kejurnas programmes (PR #37); `ekspor-dapodik` (PR #38); `referensi-dapodik` labels (PR #39) | all merged; session ended 2026-11-28 |
| `pw/dazzling-curie-jk6us8` | session admin-catalog | F-040 `docs/school-admin.md`: school administration feature catalog (38 features, basis per source) | PR #41; filling deferred |
| `pw/amazing-maxwell-r8cl0x` | session typing-module | F-046 `docs/typing-practice.md`: typing practice module spec (ADM-39) | PR open |
| `pw/dazzling-curie-jk6us8` | session admin-data (2026-11-29) | Catalog follow-ups in parallel sub-agents: `skema-ptk`, `kebiasaan-anak-hebat`, `komponen-bosp`, `klasifikasi-arsip`, `asesmen-rapor` (each only its own `data/`, `sources/`, converter) | all five built; PR #42 |
| `nty/intelligent-newton-xmgfuk` | session bk-research (2026-11-29) | Research map of guidance and counselling (BK) at SD/MI and SMP/MTs, 2024–2026, as draft data set `bimbingan-konseling` (regulations, research, practices, apps, webinars, public instruments); review later whether it becomes Fondasi (ADM-21); five parallel sub-agents | PRs #45, #47, #48 merged (F-047, F-048, F-049); session ended 2026-11-30, R-23 handed to a new session |
| `nty/zen-fermat-ekkwtx` | session bk-r23 (2026-11-30) | R-23: Kemenag BK and safety rules for madrasah, Juknis CKG Sekolah and its mental-health instrument, PSKP report on 7 Jurus BK Hebat, official 111/2014 copy; three parallel sub-agents; only `sources/bimbingan-konseling/`, `data/bimbingan-konseling/`, its converter and BK docs | PRs #50, #51 merged (F-050, brief R-23b); session ended 2026-11-30, R-23b intake handed to a new session |
| `nty/intelligent-euler-dpek9m` | session bk-r23b (2026-11-30) | R-23b intake: browser delivery checked against `SOURCE.txt`, KMA 736/943 official vs scans, Kemenag violence rules, official 111/2014, MMYS letter; only `sources/bimbingan-konseling/`, `data/bimbingan-konseling/`, its converter and BK docs | done in PR #53 (F-051); session ended 2026-11-30 |
| `pw/exciting-goldberg-mqpkx5` | akun-2 | R-18 support: `tools/checks/batas-wilayah.py` (coverage, areas, cross-regency arcs, `--big`, `--render`), docs/data.md "Using boundaries in apps", `fondasi-data` line. Does not touch the converter or `data/batas-wilayah/` | PR #29 merged |

## Next steps (in this order, one PR per data set; interview the user when something is ambiguous)

1. **R-01 is done** (`sekolah` 2026-11-26, all levels). To refresh it later: `fetch --groups=dikdas,dikmen,paud,dikmas
   <raw> <regency codes>` in up to twenty workers (F-029; split the 514 regencies by size, ≈ 500 pages/min, ≈ 1 h for
   all 31,000 pages), then `build --groups=dikdas,dikmen,paud,dikmas`. Cloud containers are suspended a few minutes
   after the session goes idle: keep a Monitor on the worker logs and relaunch after a restart.
2. **R-06 done** (`kaldik-madrasah-jateng` 2026-06-29, PR #15 merged). Still missing: the national guideline Keputusan Dirjen Pendis 4860/2026 (optional; the Kanwil decree
   follows it). The 4 SKB 2027 cuti bersama days not in the decree are listed in `skb_days_not_in_this_calendar`.
3. **R-10b done as far as sources allow** (atletik sets 2026-11-27): O2SN 2026 (all 17,595 table rows checked) and
   POPDA Jawa Tengah 2026 (Dispora juknis, page images; SMA putri shot printed "24 kg" kept as printed by the user's
   decision, with an unresolved erratum); POPNAS age rule as secondary. Still missing, no official copy reachable on
   2026-11-27: PASI U14/U16 rules (pasi.or.id does not resolve) and the POPNAS XVII athletics handbook; O2SN 2027 when
   Puspresnas publishes it (now at pusatprestasinasional.kemendikdasmen.go.id). PASI's site **www.pbpasi.org** was searched on 2026-11-28 (WordPress search and media
   API): no U14/U16 rule and no Kejurnas handbook; the Kejurnas 2024/2025 programmes from its result books are in
   `atletik-nomor` (`PASI_KEJURNAS_2024/2025`). U14/U16 rules now need the user or a Pengprov PASI document. **R-11 done** (`atletik-rekor`
   2026-11-27, F-037): PASI national records senior/U20/U18 and World Athletics world, world U20, world U18 best and
   Asian records. Refresh: `node tools/converters/atletik-rekor-fetch.mjs sources/atletik-rekor/wa` (needs
   Playwright: `NODE_PATH=/opt/node-tools/node_modules` in the cloud), curl the seven PASI pages listed in
   `sources/atletik-rekor/pasi/SOURCE.txt` into the same folder, bump `VERSION` in `tools/converters/atletik-rekor.py`,
   run it with `sources/atletik-rekor data`, then `tools/data-check --write`. Championship records (O2SN, POPDA,
   POPNAS, the user's championships) wait for a published list (user: "gunakan seadanya dulu").
4. **R-08 done** (`mapel` 2025-09-22, all levels incl. madrasah; F-031 errata). Open in it: KMA Tabel 18 (MILB V)
   totals count 36 kokurikuler JP more than its rows (`unresolved`); check again when Kemenag publishes a corrected KMA.
   **R-15 `capaian-pembelajaran`** (2026-06-11; F-030, F-032): 046 + 9941 (PR #20) and the religion CP of 020
   Lampiran I (`agama.json.gz`, 192 outcomes) are in. Rebuild: `python3 -I tools/converters/capaian-pembelajaran.py
   sources/capaian-pembelajaran data` (≈ 2 min) then `python3 -I tools/converters/capaian-pembelajaran-agama.py
   sources/capaian-pembelajaran data` (seconds; rewrites index.json). **R-15 is complete**: 020 Lampiran II (special-education religion CP, `pendidikan-khusus-agama.json.gz`, 192
   outcomes) is in too; transcription `transkripsi-020/2.1-*.txt` … `2.6-*.txt`. New printing errors go to `ERRATA` in
   `capaian-pembelajaran-agama.py`.
   **R-16 done** (`kerangka-tka` 2026-03-06): framework SD/MI and SMP/MTs from 047, administration from 56/2026;
   rebuild `python3 -I tools/converters/kerangka-tka.py sources/kerangka-tka data`. Add the SMA/SMK framework when
   BSKAP publishes one (F-033). Sample questions and the 2026 category limits (secondary) are in; replace the limits
   when an official document states them. **R-17 done** (`sekolah` 2026-11-27, F-036): coordinates of every unit from `/satpen/detail/<npsn>`. To refresh:
   `python3 -I tools/converters/sekolah.py coords data/sekolah <raw outside the repo> sources/sekolah/koordinat
   --threads=160` (≈ 7 h for 540,000 pages; resumable; delete the TSVs first for a new crawl), then `coords-merge
   data/sekolah sources/sekolah/koordinat sources/sekolah/batas-wilayah <date>` and `tools/data-check --write`.
   A list refresh (`build`) drops the coordinate fields: run `coords-merge` after it.
5. **R-09** waits for PDDikti (user, 2026-11-28: BIMA's e-catalog is partial, see data-requests). **R-07**: the
   Panduan Aplikasi Dapodik versi 2027 and five exports from the application (2026-11-28) have no code tables; the
   exports' structure is `ekspor-dapodik` (F-038, files not kept). `referensi-dapodik` 2026-10-13 holds the option
   labels (F-039, no codes). Still needed: the codes, from the Dapodik local web service (`*_id` with `*_id_str`) run
   by the user's tool. Never commit a school's export.
   When the user uploads R-12 or R-02/R-07/R-09 zips: verify SHA-256, keep raw files in `sources/<set>/`,
   build the set.
6. `wilayah` / `kodepos`: **current** (R-14 done 2026-11-26). Kepmendagri 300.2.2-2430/2025 changes only island
   data (four islands move to Aceh Singkil); `data/wilayah` 2026-02-13 matches its region totals exactly, and
   `kodepos` is unaffected. Check again when Kemendagri publishes a new decree on region codes (cahyadsn usually
   follows within months; compare the header of `db/wilayah.sql`).
7. **R-18 `batas-wilayah`** (F-035): **all of Jawa Tengah done** (35 regencies, 8,563 villages, 576 districts; Kudus
   first in PR #26). **Scope stops at Jawa Tengah for now (user, 2026-11-27: "cukup jawa tengah dulu")**: no other
   province until the user asks. To rebuild or extend:
   - Fetch into a folder **outside** the repository (raw stays out; `sources/batas-wilayah/SOURCE.txt` keeps
     `content_sha256` per regency, only Kudus's raw file stays as a sample): `fetch <raw_dir> <regency>` with
     `xargs -P 4` (≈ 5 min for Jateng); copy `sources/batas-wilayah/33.19.json.gz` in or refetch Kudus.
   - `build <raw_dir> data/wilayah/wilayah.json.gz data/batas-wilayah` (≈ 30 s for Jateng on 4 CPUs, one regency per
     worker, `--workers=N`). Always build every regency of the set together. Pass 2 ended after 2 rounds with 0
     differing border arcs. Then `tools/data-check --write`.
   - Checks done for Jateng (2026-11-27): every village of `wilayah` 33.* has a polygon; 0 proper crossings among
     820,501 village segments of the whole province (also across regencies); no edge used twice in one direction;
     district areas equal BIG's BATAS_KECAMATAN_AR to 4 decimals in 574/576 (33.01.24 and 33.17.09 differ by exactly
     BIG's undefined areas); Kudus's area and status numbers unchanged and its files byte-identical when built alone;
     a full-precision build (`--tolerance=0`, what `presisi` does) of Jateng passes the same checks (6.5 min; 285 arcs
     and 42 junctions in 265 villages keep more than 6 decimals; pass 2 ended after 2 rounds). `tools/checks/batas-wilayah.py` (session 2, PR #29) on
     the 11 m build with `--big`: everything passes except 7 known cases, none a defect of the data: 3 "holes" that
     are enclaves of another regency of the folder (Kota Magelang in 33.08, Kota Salatiga in 33.22, one of the 5 parts
     of Badran 33.22.03.2001 in 33.09; the checker looks at one regency at a time), 2 districts whose BIG area
     includes an undefined area (33.01.24, 33.17.09), and 2 borders (33.24–33.74, 33.28–33.76) where BIG's own lines
     of the two regencies do not coincide (under 1 m apart in BIG, not shared arcs, so simplified separately, up to
     11.4 m apart). On the full-precision copy the checker fails only on the same 3 enclaves and notes 7 places where
     BIG's lines differ (≤ 0.94 m). Possible follow-ups for the checker's owner: count holes filled by another
     regency of the folder as covered; subtract undefined areas before `--big`.
8. **School administration catalog** (F-040, `docs/school-admin.md`): the framework is in place (catalog, basis per
   source, registers, observation guide). Filling it is **deferred** (see Blockers). When the user resumes: read the
   public pages of more online services (register `Pr`), record the user's field observations (register `La`, no
   personal data), find the official documents (register `Re`), and update each feature's Basis. The five data
   follow-ups are built (2026-11-29, PR #42): `skema-ptk` (F-041), `komponen-bosp` (F-042), `klasifikasi-arsip`
   (F-043), `kebiasaan-anak-hebat` (F-044), `asesmen-rapor` (F-045, partial). The 2026-12-01 follow-up verified
   the ministry's BOSP PDF against the existing copy, added the official ARKAS activity tables and limited
   Reguler account rules (R-19), verified the use of Kemenag archive codes under PMA 12/2026 (R-20), added
   parent tips from the Orang Tua/Wali guide (R-21), and added the 2025 Kokurikuler guidance (R-22). Pending:
   the complete 2026 ARKAS spending-account catalog, a signed final SE Sesjen 14/2025, official madrasah report
   guidance, and the R-07 codes for `skema-ptk`'s 30 pending lists and pangkat/golongan from BKN.
9. **BK** (F-047 research map, F-048 review): rules in `docs/counselling.md` (ADM-21, ADM-40 replacing TPPK, ADM-41).
   `angket-kebutuhan-bk` 2026-11-30 is written (F-049, status `uji-coba`): next, the read-through with pupils and the
   pilot in `calibration` when a school app runs it;
   **R-23 done from the cloud (2026-11-30, F-050)**: three sub-agents found Kemenag's PMA 73/2022 and KMA 736/943/2026
   (secondary scans; Kemenag keeps a school violence team), the CKG Sekolah juknis (Kepmenkes 770/2025) and the MMYS
   V.1 book (IN-060, no items), and ten PSKP reports (PN-20 … PN-29, incl. the 7 Jurus BK Hebat OJL evaluation);
   `counselling.md` §7 is the Kemenag profile now. Host check 2026-11-30: reachable `kemenag.go.id`, `jdih.kemkes.go.id`,
   `ayosehat.kemkes.go.id`, `kemkes.go.id`, `pskp.kemendikdasmen.go.id`; unreachable `jdih.kemenag.go.id`,
   `pendis.kemenag.go.id`, `sehatnegeriku.kemkes.go.id`, `jdih.kemendikdasmen.go.id`, `peraturan.go.id`. Left: browser
   brief R-23b (official KMA 736/943, KMA 83/2023, Satgas decree, Madrasah Ramah Anak guideline, SE Sekjen 19/2026,
   official 111/2014, the MMYS letter; written out in full 2026-11-30, ready for Claude in Chrome), optional.
   **R-23b intake handoff (user, 2026-11-30):** when the user uploads `R-23b-bimbingan-konseling.zip`, a new session
   verifies every SHA-256 against `SOURCE.txt`, unpacks into one folder per document (untrusted, `python3 -I` only), and
   splits the work over parallel sub-agents writing to the scratchpad in the `regulasi.json` schema: (1) KMA 736/943
   official vs the pinned scans (bytes, then text; BK workload BAB II angka 9/17/20, team table row j, guru wali row s);
   (2) KMA 83/2023, the Satgas Anti Kekerasan decree, the Madrasah Ramah Anak guideline, SE Sekjen 19/2026 and any BK
   guideline (new `RE-KEMENAG-*` items, revised `RE-KEMENAG-PERLINDUNGAN-MADRASAH`); (3) Permendikbud 111/2014 official
   vs the mirror and its JDIH status, plus the MMYS letter (developer, licence; IN-060). Then merge, rebuild, interview
   the user before changing `counselling.md` §7 (M-09), record F-051 if rules change, keep official copies under 1 MB
   in `sources/bimbingan-konseling/` (add them to `DOCS` in the converter when quotes are checked against them). When
   Permendikbud 111/2014 is replaced, rebuild `struktur-layanan.json` and review the rules. Rebuild the set: `python3
   -I tools/converters/bimbingan-konseling.py sources/bimbingan-konseling data CACHE_DIR` (≈ 76 MB of module PDFs into
   CACHE_DIR), then `tools/data-check --write`.
   **R-23b done (2026-11-30, F-051, PR #53):** official KMA 736/943 match the scans; KMA 83/2023 (receiver, Berita Acara
   Klarifikasi, own complaint channel, Satgas PPKS line) and SE Sekjen 19/2026 changed M-02, M-03, M-05 and S-12; SRA
   guideline as good practice; official 111/2014 (BN copy, 43 MB, not kept) differs from the mirror only in wording
   details listed in `DOCS`. Nothing left that needs a brief; optional unsearched hosts are in data-requests R-23b.
10. Later (in app repositories, not here): SPMB `check-app` adapter, SPMB income list migration (F-024), SPMB data
   via `fondasi-sync`.

## Blockers / waiting on

- **Deferred by the user (2026-11-28: "ditunda dulu", continue in a new session)** — do not start these until the
  user brings them up again:
  - `referensi-dapodik` codes: the code–label pairs (`*_id` with `*_id_str`) from the Dapodik local web service,
    read by the user's own tool (R-07, F-039).
  - `perguruan-tinggi`: the full PDDikti list (R-09; BIMA's e-catalog is partial; pddikti/sinta answer 403).
  - PASI U14/U16 rules (age limits, implements, hurdle heights): a document from the user or a Pengprov PASI
    (pbpasi.org has none; R-10b).
  - New shared rules proposed on 2026-11-28 (user, 2026-11-29: "tunda"): several schools in one app (tenancy),
    incident and data breach response, legal page texts and the school–parent agreement template. Also not now:
    building `batas-wilayah` in GitHub CI ("tidak perlu dulu").
  - School administration catalog (F-040): more online services and field observations ("bisa ditunda dulu",
    2026-11-28). The framework in `docs/school-admin.md` stays; continue from its registers.
- Hosts blocked from cloud sessions: `jateng.kemenag.go.id` (times out since 2026-11-25; R-06 brief), `jdih.kemenag.go.id` and `pendis.kemenag.go.id` (no answer; `kemenag.go.id` answers since 2026-11-30), `jdih.kemendagri.go.id` (no answer, 2026-11-26), `emis.kemenag.go.id`, `pddikti.kemdiktisaintek.go.id`, `kurikulum.kemendikdasmen.go.id`
  (and `disdikbud.jatengprov.go.id`, replaced by `pdk.jatengprov.go.id`) → browser briefs.
- R-10b leftovers (PASI U14/U16, POPNAS handbook): the 2026-11-27 browser run found no official copy; see
  `sources/atletik/R-10b-SOURCE-2026-11-27.txt` for every place searched. PASI's real domain is www.pbpasi.org
  (the brief tried pasi.or.id); a cloud session can search it directly.
- The Claude GitHub App may need access to the renamed repository for PR notifications (GitHub → Apps → Claude).

## Session log (newest first, keep the last 10)

- 2026-12-19 · session domain catalogue · `feat/fondasi-domain-catalog` — F-053 pilot, generated index, CI, and parallel contribution guidance ready for review.
- 2026-11-30 · session bk-r23b · `nty/intelligent-euler-dpek9m` — F-052 after a short interview: Fondasi is a reference, not binding (only the commit rule is fixed); interview every time content is taken; update checks on request; CLAUDE.md, AGENTS.md, README, app pointer, adopting, templates, skills and "binding" pages rewritten.
- 2026-11-30 · session bk-r23b · `nty/intelligent-euler-dpek9m` — R-23b intake: first zip without PDFs, re-upload; files checked against the browser's SOURCE.txt; three sub-agents (KMA 736/943 official = scans; KMA 83/2023, SE 19/2026, SRA; 111/2014 BN vs mirror); quotes spot-checked; interview → F-051 (§7 M-02/M-03/M-05, S-12).
- 2026-11-30 · session bk-r23 · `nty/zen-fermat-ekkwtx` — Session ended at the user's request; R-23b intake handoff (zip check, three-way sub-agent split) in Next steps 9.
- 2026-11-30 · session bk-r23 · `nty/zen-fermat-ekkwtx` — Brief R-23b written out in full for Claude in Chrome (four parts, exact titles, hosts, excluded copies, hashes to compare).
- 2026-11-30 · session bk-r23 · `nty/zen-fermat-ekkwtx` — R-23 with three parallel sub-agents (one usage-limit stop, resumed): Kemenag (PMA 73/2022, KMA 736/943/2026, Matamuda, AMAN), Kemenkes (CKG Sekolah juknis 770/2025, MMYS V.1 as reference only), PSKP (PN-20 … PN-29); quotes and the KMA scans checked; interview → F-050 Kemenag profile in `counselling.md` §7, guru wali on in MTs; brief R-23b.
- 2026-11-30 · session bk-research · `nty/intelligent-newton-xmgfuk` — Session ended at the user's request; R-23 handoff with a host check and a sub-agent split in Next steps 9.
- 2026-11-30 · session bk-research · `nty/intelligent-newton-xmgfuk` — F-049: `angket-kebutuhan-bk` written by Arumi (interview: need statements on a 4-point scale, safety block separate and only in named mode, versions SD awal/SD atas/SMP); 76 items plus 9 safety items, converter checks writing rules and SKKPD names; status uji-coba.
- 2026-11-30 · session bk-research · `nty/intelligent-newton-xmgfuk` — F-048 review with the user: structure, safe-school workflow (replacing TPPK) and roles per level become rules; research implications filtered (high/medium confidence) into `docs/counselling.md` (105 evidence ids checked); ADM-21 split into ADM-21, ADM-40, ADM-41; madrasah as practice with a note; instruments: open government ones plus Arumi's own questionnaire (planned `angket-kebutuhan-bk`).
- 2026-11-30 · session bk-research · `nty/intelligent-newton-xmgfuk` — F-047: interview (all as data, four kinds of online services, copy instrument items only when published openly, depth over breadth); official BK documents read in full (111/2014, 11/2025, Kepdirjen 17/2025, 7 Jurus BK Hebat modules; Permendikdasmen 6/2026 ends TPPK); five sub-agents (regulations, studies, apps, webinars and practices, instruments; two usage-limit stops, resumed); `data/bimbingan-konseling` draft with quotes checked and 27 candidate features; brief R-23.
