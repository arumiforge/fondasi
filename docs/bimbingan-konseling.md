# Guidance and counselling (BK) for SD/MI and SMP/MTs: research map (F-047)

A map of what governs, studies, sells and teaches guidance and counselling (*bimbingan dan konseling*, BK) in
Indonesian primary and lower-secondary schools, 2024–2026, collected so that school apps can adapt it. The user reviewed it
on 2026-11-30 (F-048): the structure of BK services, the safe-school workflow, the roles per level and the filtered
implications of the high- and medium-confidence items became rules in **`counselling.md`**, the reference apps adapt (F-052); ADM-21
split into ADM-21, ADM-40 and ADM-41. This page and the data set remain the evidence behind those rules.

Data: `data/bimbingan-konseling/` (rebuild: `python3 -I tools/converters/bimbingan-konseling.py
sources/bimbingan-konseling data CACHE_DIR`). Read on 2026-11-29/30; brief R-23 added Kemenag, Kemenkes and PSKP
sources on 2026-11-30 (version 2026-11-30, F-050).

## What the set holds

| File | Content | Items |
| --- | --- | --- |
| `struktur-layanan.json` | The official structure of BK services, transcribed and checked against the documents: definitions, aim, 10 functions, 11 asas, 11 principles, 4 components, 4 fields, strategies, management and problem-solving steps, programme systematics, time split per level, 22 activities with their evidence and hour equivalents, who delivers BK per level, rooms, the 2025 workload and guru wali rules, the 7 Jurus BK Hebat competences, the tiered support model (MTSS) with referral flow and a 6-step collaboration procedure | — |
| `regulasi.json` | Regulations, official guidelines, programmes and services (`RE-`, `PG-`) | 28 |
| `penelitian.json` | Studies and reports 2024–2026 (`PN-`), most read in full; PN-20 … PN-29 from PSKP | 29 |
| `praktik-baik.json` | Documented good practices (`PB-`) | 10 |
| `aplikasi.json` | School BK apps, online counselling, official complaint channels, interest and career tests (`PR-`); public pages only | 35 |
| `webinar.json` | Webinars and training events with summaries (`WB-`) | 16 |
| `instrumen.json` | Assessment instruments (`IN-`): items only when the owner publishes them openly (government modules); references only for copyrighted ones or ones the owner forbids copying (IN-060) | 37 |
| `fitur-sistem.json` | Candidate features of a counselling module (`FS-`), each with the ids that support it | 27 |
| `dokumen.json` | The pinned documents (title, date, URL, SHA-256) | — |

Every research item has `sources` (with how far each was read), `summary`, `key_points`, `system_implications` and
`confidence`; `not_found` lists the searches that gave nothing, so later sessions do not repeat them.

## The legal frame on 2026-11-30

| Document | What it settles for an app | Ids |
| --- | --- | --- |
| Permendikbud 111/2014 (still in force; the ministry said in September 2026 it is being reconceptualised) | BK structure: 4 components, 4 fields, strategies, programme systematics, time split per level; SD/MI by a konselor or guru BK for one SD or a gugus, working with the guru kelas; SMP/MTs ratio 1:150 (Lampiran 1:150–160) and a BK coordinator | `struktur:*` |
| Permendikdasmen 11/2025 (from 2025/2026) and Kepmendikdasmen 221/P/2025 | Guru BK: at least 5 rombongan belajar per year (fewer than 5 in the school: exempt). Guru wali: every subject teacher accompanies a group of pupils from enrolment to completion, 2 JP per week, collaborates with guru BK and wali kelas; **SMP and up only, not SD** | `struktur:beban_kerja_2025`, `struktur:guru_wali`, `RE-BEBANKERJA-KM221-2025` |
| Kepdirjen GTKPG 17/B/HK.03.01/2025 and the 7 modules | 7 Jurus BK Hebat for guru BK (SMP and up) and for guru kelas and subject teachers (SD and up): Kenali Potensi, Kelola Emosi, Tumbuhkan Resiliensi, Jaga Konsistensi, Jalin Koneksi, Bangun Kolaborasi, Menata Situasi; MTSS tiers and referral | `struktur:kompetensi_2025`, `struktur:dukungan_bertingkat` |
| Permendikdasmen 6/2026 Budaya Sekolah Aman dan Nyaman, Kepmendikdasmen 17/2026, SE Sesjen 3/2026 | **TPPK and Satgas ended on 9 January 2026.** The kepala sekolah owns safety; roles differ by level (SD: guru kelas; SMP: wakasek kesiswaan coordinates, guru BK is *koordinator layanan psikososial*); two tracks: *Penanganan Pelanggaran Kolaboratif* in the school, referral to the regional Pokja for breaches of law (six key questions, report without pupils' names); first response within 24 hours recommended | `RE-BSAN-*`, `PG-BSAN-SOSIALISASI-2026` |
| Permendikdasmen 25/2025 Manajemen Talenta Murid | Talent and interest identification uses the Ministry's own instrument and system (SIMT); school career tests stay counselling tools | `RE-MTM-P25-2025`, `PR-simt-talenta` |
| SE Mendikdasmen 18/2026 | Limiting personal devices: a rules matter, with per-pupil exceptions | `RE-GAWAI-SE18-2026` |
| PP 17/2025 (PP Tunas) | Child protection in electronic systems: age bands, parental consent; pupil-to-pupil messaging raises a service's risk; providers comply by 27 March 2027 | `RE-PPTUNAS-PP17-2025` |
| Deteksi Dini MPLS Ramah 2026 | Official start-of-year pupil data and character surveys (parents fill SD, pupils fill SMP); access limited to wali kelas, guru BK, wakasek kesiswaan | `PG-MPLS-DETEKSIDINI-2026` |

Madrasah (MI/MTs) are under Kemenag, which did **not** adopt Permendikdasmen 6/2026 (R-23, F-050). KMA 736/2026 and
its amendment KMA 943/2026 (teacher workload) still credit a violence prevention and handling team in every madrasah,
sized by pupil numbers, count guru BK work in rombel (at least 3 per year) and give guru wali to MTs/MA/MAK; PMA 73/2022
sets the sexual-violence procedure (kepala madrasah, clarification within 1×24 hours, police report when confirmed)
and KMA 83/2023 its handling guideline (an optional receiving officer or unit, the madrasah's own complaint channel, a
signed Berita Acara Klarifikasi, reports up to the ministry's Satgas PPKS); complaints escalate to Kemenag's Satgas
Anti Kekerasan through AMAN; SE Sekjen 19/2026 limits phones in Kemenag schools; Matamuda replaced MATSAMA in 2026
(`RE-KEMENAG-*`, `PG-KEMENAG-*`). Since R-23b all these are read from the official JDIH Kemenag copies (KMA 736/943
match the scans read before); no Kemenag BK guideline for 2024–2026, no Satgas decree and no Madrasah Ramah Anak
juknis exist on JDIH; the file found there is KemenPPPA's 2021 SRA guideline (`PG-KEMENPPPA-SRA-2021`, good practice).
Rules: `counselling.md` §7 (F-050, F-051).

| Health (Kemenkes) | What it settles for an app | Ids |
| --- | --- | --- |
| Kepmenkes HK.01.07/MENKES/770/2025 Juknis CKG Sekolah | CKG for pupils is run at school by the puskesmas; mental health is a self-filled questionnaire (SD helped by a parent or teacher) in SATUSEHAT Mobile or WhatsApp; the school does lists, parent notice and completion checks; results go to the pupil or parent, not the school; "Berisiko" → referral to the puskesmas | `PG-CKG-SEKOLAH-JUKNIS-2025`, `PG-CKG-SEKOLAH-2025-2026` |
| Buku Saku Skrining Kesehatan Jiwa pada Anak dan Remaja (Kemenkes, October 2026) | The MMYS V.1: 6 yes/no items (anxiety 1–3, depression 4–6), parents fill it for ages 7–9, self-report 10–18; three result categories; education packages 1 and 2; referral to the puskesmas; reproduction forbidden, so no items in the data | `RE-KEMKES-BUKU-SAKU-KESWA-ANAK-2026`, `IN-060` |

## Main findings

- **SD/MI have, in practice, no guru BK.** The class teacher does BK, mostly reactively and without a plan or tools;
  time and training are the first barriers (`PN-01`, `PN-02`). Apps need a light SD mode run by the guru kelas,
  with a way to ask for help, not a copy of the SMP module.
- **National scale.** 71,756 guru BK; 18,166 trained in the 2025 programme by October 2025; target 270,000 teachers
  (guru BK and others). ABKIN puts the need at 157,802 for SMP, SMA and SMK alone and the gap at about 90,700, with SD
  and madrasah not counted (`PG-GURU-BK-JUMLAH-2025`). The training was often treated as box-ticking, and heavy platforms on weak networks were a
  barrier (`PN-14`): tools must be light.
- **Mental health rises sharply in SMP.** The free school health check (CKG) found anxiety/depression symptoms in
  about 1% of SD grades 4–6 and 7–11% per SMP grade (`PN-08`, `PB-08`); 20.3% of Jakarta secondary students reported
  self-harm, and only a third had told anyone (`PN-09`). A risk protocol and a private way to ask for help are core.
- **Violence and bullying are frequent, and adults are often the perpetrators.** About 24% of 15-year-olds bullied
  several times a month (PISA 2025, secondary); JPPI counted 614–641 cases in 2025 with teachers and staff as 57% of
  perpetrators (`PN-05`, `PN-06`). Case workflows must handle a staff member or the head as the reported person.
- **Every school BK product sells points.** All 9 school BK apps read are built around violation and achievement
  points with escalating sanctions; few have need assessment, home visits or confidentiality levels (`aplikasi.json`).
  Privacy is weak in several (ads next to counselling notes, NISN as password). This is the gap a Fondasi-based module
  fills (`FS-26`).
- **No commercial online counselling is designed for children alone**: age limits 15+, 17+ or 18+, or parental
  consent. Pupils should be pointed to the free government services: SAPA 129 (call 129, WhatsApp 08111-129-129),
  Healing119 (119 ext 8), and 112/110 in emergencies (`PR-sapa129`, `PR-healing119`).
- **The 2025 BK training reached schools unevenly.** PSKP's early evaluation of the on-the-job phase of 7 Jurus BK
  Hebat (15 schools in 5 regions): the short ARKA flow was welcomed, but many schools have no scheduled classical BK
  hours, monitoring by the dinas and BGTK was fragmented, and guru wali often exists only as an SK without schedule or
  records (`PN-20`, `PN-21`). Schools rated "Baik" on safety in the Rapor Pendidikan fell from 90.0 % (2023) to 69.7 %
  (2025) (`PN-28`).
- **Evidence of what works is thin.** Only Roots (UNICEF evaluation: perpetration −29%, victimisation −20% in Sulawesi
  Selatan) and the Surabaya peer counsellors show outcome data (`PB-01`, `PB-02`).

## Level differences an app must respect

| Topic | SD/MI | SMP/MTs |
| --- | --- | --- |
| Who does BK | guru kelas; a guru BK for one SD or a gugus is allowed but rare | guru BK, ratio about 1:150, coordinator if several |
| Guru wali | none (guru kelas accompanies) | every subject teacher, persistent per pupil |
| Safety cases (BSAN) | guru kelas is the main responder; head owns the case | wakasek kesiswaan coordinates; guru BK psychosocial services |
| Time split (layanan dasar / peminatan / responsif / dukungan sistem) | 45–55 / 5–10 / 20–30 / 10–15 % | 35–45 / 15–25 / 25–35 / 10–15 % |
| Typical needs | learning difficulties, emotions, social skills, transition to SMP | learning strategies, career and further school, peers, anxiety, self-harm, online risks |
| Instruments | short observation checklists, emotion check-ins | need assessment (AKPD/DCM-style), interest profiles (RIASEC), class climate surveys |

## Candidate features (for the review)

The 27 candidates are in `fitur-sistem.json` with their basis. **Inti** (core) candidates: FS-01 roles per level,
FS-02 need assessment, FS-03 annual and semester programme, FS-04 session plans and records, FS-05 counselling notes,
FS-06 internal referral ("ajukan pendampingan"), FS-10 parent and teacher consultation log, FS-12 collaborative
handling and referral to Pokja (replacing TPPK), FS-13 complaint and help channel, FS-14 high-risk protocol, FS-15
guru wali mentoring (SMP/MTs). The others are Lanjutan or Tambahan. All handle specific personal data
(`school-data.md` in full) except the programme, rules and roles.

## Review (F-048, 2026-11-30)

1. Fondasi: `struktur-layanan` and SKKPD as reference data; the safe-school workflow and roles per level as rules; the
   research notes through their filtered implications (high and medium confidence only). All in `counselling.md`.
2. ADM-21 split in three: ADM-21 Bimbingan konseling, ADM-40 Budaya sekolah aman, ADM-41 Pendampingan guru wali.
3. Madrasah: Kemendikdasmen workflows as practice with a visible note; AMAN added; guru wali in MTs off by default.
   Revised by F-050 after R-23: a Kemenag profile (school team, PMA 73/2022 steps, AMAN), guru wali in MTs on by default.
   Revised by F-051 after R-23b: KMA 83/2023 intake (optional receiver, Berita Acara Klarifikasi, outside partners),
   the report form as the madrasah's own channel with AMAN as escalation, SE Sekjen 19/2026 for phone rules.
4. Instruments: open government instruments only, plus Arumi's own need-assessment questionnaire (content set
   `angket-kebutuhan-bk`, planned); copyrighted instruments not built; no clinical screening.

## Gaps and blocked sources

Not reachable from the cloud on 2026-11-29/30: `peraturan.go.id` (resets), `peraturan.bpk.go.id` (403),
`jdih.kemenag.go.id`, `pendis.kemenag.go.id`, `jdih.kemendikdasmen.go.id`, `sehatnegeriku.kemkes.go.id`,
`keswa.kemkes.go.id` (502), `laporsapa129.kemenpppa.go.id` and `kemenpppa.go.id` (403), `aduankonten.id`,
`pusmendik.kemdikbud.go.id`, `healing119.id` (browser only), `bbgtkjabar.kemendikdasmen.go.id` (503 on the second
day), InfoPublik (503). `kemenag.go.id`, `jdih.kemkes.go.id` and `pskp.kemendikdasmen.go.id` answer since 2026-11-30.
Found by R-23: the PSKP report on 7 Jurus BK Hebat (PN-20), the CKG Sekolah juknis, the MMYS V.1 book, Kemenag's
KMA 736/943 and PMA 73/2022. Found by R-23b (user's browser, 2026-11-30): official KMA 736/943 (same text as the
scans), KMA 83/2023, SE Sekjen 19/2026, the SRA guideline and the official Berita Negara copy of Permendikbud 111/2014
(the SALINAN mirror differs only in wording details, e.g. Pasal 1 angka 5 without the LB schools; listed in the
converter's `DOCS`). Not on any `*.go.id` host: a Madrasah Ramah Anak juknis, a Kemenag BK guideline, the decree on
Kemenag's Satgas Anti Kekerasan, the Kemenkes letter of 10 July 2025 on the MMYS (cited as KJ.02.02/B.III/1107/2025)
and the instrument's developer and licence. Still open: ABKIN position papers, SD career-awareness studies, evaluated
anti-bullying programmes for SD, studies of referral to puskesmas (no brief yet). Each file's `not_found` has the exact
searches.
