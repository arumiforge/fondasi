# Data requests (briefs for browser sessions)

Each brief can be handed to a **Claude in Chrome** session on the developer's computer (or done by hand). The
browser session only **collects raw files**; a cloud session converts and checks them. Rules for every brief:

- Public pages only; no sign-in, no captcha solving, no scraping faster than one page every 2 seconds.
- Save raw files unchanged (PDF, XLSX, CSV, JSON, saved HTML) with the page URL and date in `SOURCE.txt`.
- No personal data. If a file contains names of people (e.g. officials' signatures), that is fine to keep raw,
  but nothing personal goes into a data set.
- Deliver: zip the folder `R-xx-<set>/` and give it to a cloud session (upload, or commit to `sources/<set>/`
  on a branch when it is small).

| ID | Set | What to collect | Where to look | Status |
| --- | --- | --- | --- | --- |
| R-01 | `sekolah` (all levels) | Every school per district with NPSN, name, level, status, address, village, coordinates if shown | `referensi.data.kemendikdasmen.go.id` and `dapo.kemendikdasmen.go.id` are reachable from cloud sessions: **done by a cloud session**, not the browser | **done 2026-11-26** by a cloud session (539,580 units: Dikdas, Dikmen, PAUD, PKBM/SKB) |
| R-02 | `sekolah` (MTs, MA; MI refresh) | Madrasah list per province: NSM, NPSN, name, level, status, address, village/district/regency | EMIS Kemenag public pages (`emis.kemenag.go.id` is blocked from the cloud), or the Kanwil/Kemenag open-data downloads | open — browser |
| R-03 | `kodepos` | Postal code list per village with region codes, and its licence | `github.com/cahyadsn` (wilayah postal-code repository) — reachable from the cloud; licence check first | **done 2026-11-25** by a cloud session (MIT; all 83,762 villages) |
| R-04 | `libur-nasional` | SKB 3 Menteri on national holidays and cuti bersama for 2026, 2027 and 2028 (when signed): the PDF and the announcement page | `kemenkopmk.go.id` (reachable from the cloud), `jdih` pages of the ministries | **done 2026-11-25** by a cloud session (2026, 2027; 2028 not yet signed) |
| R-05 | `kaldik-jateng` | Kalender Pendidikan Jawa Tengah 2025/2026, 2026/2027 (and 2027/2028 when out): PDF/image + the SK | `disdikbud.jatengprov.go.id` (blocked from the cloud) | **done 2026-11-25** (2025/2026, 2026/2027; the site moved to pdk.jatengprov.go.id) |
| R-12 | `kalender-nasional` | The national education calendar for 2026/2027 (and 2027/2028 when out) if Kemendikdasmen publishes one — regulation/circular + its attachment; the Kemenag madrasah calendar guideline for the same years(the SKB 2026 and 2027 are done in R-04) | `kemendikdasmen.go.id`, `jdih.kemendikdasmen.go.id`, `kemenag.go.id`, `kemenkopmk.go.id` | open — browser |
| R-13 | `kaldik-kabupaten` (on demand) | A kabupaten/kota calendar for SD/SMP when an app needs it, starting with the first client's district (Kabupaten Kudus) | the Dinas Pendidikan of that kabupaten/kota | optional |
| R-06 | `kaldik-madrasah-jateng` | Kalender Pendidikan RA dan Madrasah Jawa Tengah 2026/2027 (Keputusan Kakanwil Kemenag Jateng Nomor 1681 Tahun 2026) and 2025/2026, with the Ditjen Pendis national guideline they follow | `jateng.kemenag.go.id` (times out from the cloud since 2026-11-25), `kemenag.go.id` (refused) | **done 2026-11-26**: the user uploaded the Kanwil decree 1681/2026; `data/kaldik-madrasah-jateng`. The national Dirjen Pendis guideline 4860/2026 has no official online copy (browser search 2026-11-27, `sources/kaldik-madrasah-jateng/R-06-SEARCH-2026-11-27.txt`) |
| R-07 | `referensi-dapodik` | Official code tables: agama, pekerjaan, penghasilan, jenjang pendidikan, alat transportasi, jenis tinggal, kebutuhan khusus, bentuk pendidikan, tingkat pendidikan | Dapodik user manuals (PDF), `dapo`/`referensi` pages, the Dapodik import templates (XLSX) | open. 2026-11-28: the Panduan Aplikasi Dapodik versi 2027 (user manual, scanned) has no code tables; five exports from the application (lists and PTK form) have no option codes either: their structure became `ekspor-dapodik` (F-038). The same day the user sent the option labels observed in the Dapodik interface and the web service field names: `referensi-dapodik` 2026-10-13 holds the labels (F-039). **Still needed: the codes**, best read from the local web service (`*_id` with `*_id_str`) |
| R-08 | `mapel` | Regulation on the curriculum structure (Kurikulum Merdeka / its successor) with subject lists per level and phase | `kurikulum.kemendikdasmen.go.id` (blocked), `jdih.kemendikdasmen.go.id` | **done 2026-11-26** from the decrees found in sinaubareng (F-030): `data/mapel` 2025-09-22, sources in `sources/mapel/` |
| R-09 | `perguruan-tinggi` | List of higher-education institutions: code, name, type, status, province | `pddikti.kemdiktisaintek.go.id` (blocked from the cloud) — its download/search pages | open — browser. 2026-11-28: BIMA's public e-catalog (`bima.kemdiktisaintek.go.id/e-catalog/public/perguruan-tinggi`, reachable once Sectigo's intermediate is added to the CA file, since the site omits it) lists only the 2,158 institutions with research or community-service proposals (name, Negeri/Swasta, PDDikti UUID, research cluster), without PT code, province or form; the user chose to wait for PDDikti. `pddikti`, `api-pddikti` and `sinta` answer 403 from the cloud |
| R-10 | `atletik-nomor`, `atletik-kelompok-umur`, `atletik-hasil` | World Athletics Competition and Technical Rules (current edition, PDF), scoring tables for combined events; PASI rules for age groups; O2SN/POPNAS technical handbooks (juknis) for athletics | `worldathletics.org` (reachable), PASI site, Puspresnas/Kemenpora pages | **World Athletics part done 2026-11-26**; O2SN 2026 done 2026-11-26; **R-10b delivered 2026-11-27**: POPDA Jateng 2026 juknis converted, POPNAS age rule (secondary); PASI U14/U16 and the POPNAS handbook not found on any reachable official site; **2026-11-28**: PASI's own site `www.pbpasi.org` (reachable from the cloud) publishes no U14/U16 rule or Kejurnas handbook, only result books, whose Kejurnas 2024/2025 programmes are now in `atletik-nomor` (`sources/atletik/pasi-kejurnas/SOURCE.txt`) — the U14/U16 rules need the user or Pengprov PASI |
| R-11 | `atletik-rekor` | Current national records (senior, U-20, U-18) and the championships the user runs | PASI announcements; organisers' result books | **done 2026-11-28** by a cloud session: PASI tables at `www.pbpasi.org` (reachable from the cloud) and World Athletics lists (F-037). Championship records wait for the organisers or the user's list |
| R-18 | `batas-wilayah` | Village and district boundaries | `geoservices.big.go.id` REST service (reachable from the cloud; `drive.big.go.id` with the full geodatabases resets connections) | **Kudus done 2026-11-27** by a cloud session (`tools/converters/batas-wilayah.py`); other regencies on demand |
| R-19 | `komponen-bosp` | Permendikdasmen 8/2026 (Juknis BOSP) as the ministry publishes it, to compare with the copy in `sources/komponen-bosp/`; the official ARKAS account codes (kode rekening / kegiatan) for BOS, BOP PAUD and BOP Kesetaraan TA 2026 | `ditsd.kemendikdasmen.go.id`, `jdih.kemendikdasmen.go.id` (both reset from the cloud), `arkas.kemendikdasmen.go.id`, `pusatinformasi.rumahpendidikan.kemendikdasmen.go.id` | open — browser (brief R-19) |
| R-20 | `klasifikasi-arsip` | Any Keputusan/Peraturan Menteri Agama on archive classification newer than KMA 44/2010 (search "klasifikasi arsip" on JDIH Kemenag); PDF and page URL | `jdih.kemenag.go.id` (no answer from the cloud) | open — browser, optional (not blocking: KMA 44/2010 is in) |
| R-21 | `kebiasaan-anak-hebat` | SE Sekretaris Jenderal Kemendikdasmen Nomor 14 Tahun 2025 tentang Optimalisasi Pelaksanaan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat di Satuan Pendidikan: open `https://s.id/se_optimalisasi7kaih` (redirects to the JDIH salinan PDF) and save it unchanged. Only the JDIH copy; no news, BPMP/BGP reposts, blogs or school sites | `jdih.kemendikdasmen.go.id` (no answer from the cloud) | open — browser, optional |
| R-22 | `asesmen-rapor` | (1) Kemenag Ditjen Pendis "Panduan Pembelajaran dan Asesmen" for madrasah (implements KMA 1503/2025) with its cover letter B-572/Dt.I.I/PP.00/11/2025; (2) any Dirjen Pendis juknis on madrasah rapor or e-RKM; (3) BSKAP "Panduan Kokurikuler 2025"; (4) optional: the e-Rapor user manual showing the report structure. Unchanged files with `SOURCE.txt`; no blog or shop copies (bukuyunandra, kurikulummerdeka.com, bloggeografi, komunitasbelajar) | `pendis.kemenag.go.id`, `kemenag.go.id`, official Kanwil Kemenag Drive links; `kurikulum.kemendikdasmen.go.id`, `guru.kemendikdasmen.go.id` (all but the last unreachable from the cloud) | open — browser |
| R-23 | asset codes for library books (F-047) | (1) Permendagri 108/2016 (penggolongan dan kodefikasi BMD): its Lampiran rows under 1.3.5.01 Bahan Perpustakaan; (2) Permendagri 47/2021 and 19/2016 as amended by 7/2024: the KIB E form with its filling instructions, how often stock-taking is required, whether goods are registered per unit; (3) the INLISLite terms of use on inlislite.perpusnas.go.id and whether it links to the GitHub organisation INLISLite-Perpusnas. No blogs, Scribd, regulasip.id, paralegal.id or Google Docs of unknown owners | `peraturan.bpk.go.id`, `jdih.kemendagri.go.id`, `inlislite.perpusnas.go.id` (unreachable from the cloud) | open — browser |
| R-24 | `standar-perpustakaan` | (1) Permendiknas 25/2008 Standar Tenaga Perpustakaan Sekolah/Madrasah (SALINAN, body and Lampiran); (2) Permendikdasmen 11/2025 Pemenuhan Beban Kerja Guru (SALINAN) and Kepmendikdasmen 221/P/2025 (juknis), if published; (3) optional: Kepka Perpusnas 157/2025 from a Perpusnas host, plus the SMP/MTs and SMA/MA instruments. Unchanged files with `SOURCE.txt`; no blog copies (regulasip, sodiqi, ainamulyana, pasal.id, slideshare, scribd) | `jdih.kemendikdasmen.go.id`, `jdih.kemdikbud.go.id`, `peraturan.bpk.go.id`, `peraturan.go.id`, `jdih.perpusnas.go.id`, `akreditasi.perpusnas.go.id` (all unreachable from the cloud) | partial — (1) Permendiknas 25/2008 received from the user 2026-11-30 and built; (2) Permendikdasmen 11/2025 + Kepmendikdasmen 221/P/2025 and (3) K157 from a Perpusnas host + SMP/SMA instruments still open — browser |
| R-25 | `buku-teks` (fallback lookup) | Whether Perpusnas offers a public ISBN or catalogue lookup and on what terms: the search pages of isbn.perpusnas.go.id ("cari ISBN") and opac.perpusnas.go.id, any API or OAI-PMH documentation, terms of use or "ketentuan" pages; save the pages as HTML/PDF with URL and date. No sign-in, no bulk searches (one or two test ISBNs at most), no captcha | `isbn.perpusnas.go.id`, `opac.perpusnas.go.id`, `onesearch.id` (403 or no answer from the cloud) | open — browser (2026-11-30: the isbn_info page the user named answers 403 Cloudflare to Playwright and WebFetch too; attempts in `sources/buku-teks/PERPUSNAS-ISBN.txt`) |
| R-26 | `klasifikasi-ddc` (Indonesian captions) | The Indonesian captions of the DDC summaries (10 classes, 100 divisions, 1,000 sections) as Perpustakaan Nasional prints them, preferably "Terjemahan Klasifikasi Desimal Dewey: DDC ringkas edisi ke-15" (Perpusnas 2018), otherwise edisi ke-14 (2011/2013): title, edition, year, ISBN and the page of each summary; a Perpusnas PDF or e-book, or clear photos of the summary pages of a printed copy (with title and ISBN pages). Note the DDC edition the captions follow. No university modules, theses, blogs, Scribd or school sites. First confirm that Arumi Studios' OCLC permission covers this translation (F-050) | `perpusnas.go.id`, `opac.perpusnas.go.id`, `e-resources.perpusnas.go.id`, iPusnas (403 from the cloud); a printed copy | **done 2026-11-30**: the user confirmed the permission covers the translation and sent an Indonesian DDC list; captions built (F-050) |
| R-14 | `wilayah`, `kodepos` | Kepmendagri No 300.2.2-2430 Tahun 2025 on region codes and data (the decree and every attachment: regions per province, islands) | `jdih.kemendagri.go.id` (no answer from the cloud), `kemendagri.go.id`, Ditjen Bina Administrasi Kewilayahan | **done 2026-11-26**: the user uploaded the decree; it changes only island data of Aceh and Sumatera Utara, `data/wilayah` already matches (`sources/wilayah/SOURCE.txt`) |

When a brief is delivered, the converting session updates its status here and the set in `data/README.md`.

## Brief R-06

Starter prompt for a Claude in Chrome session (the user runs it and uploads the zip to a cloud session):

> Collect the official education calendar of RA and madrasah in Jawa Tengah. Public pages only, no sign-in, at most
> one page every 2 seconds. Save every file unchanged in a folder `R-06-kaldik-madrasah-jateng/`.
>
> 1. On `jateng.kemenag.go.id` (search "kalender pendidikan" or "kaldik"), find the Keputusan Kepala Kantor Wilayah
>    Kementerian Agama Provinsi Jawa Tengah **Nomor 1681 Tahun 2026** tentang Pedoman Kalender Pendidikan Madrasah
>    Tahun Ajaran 2026/2027, with its lampiran (calendar per month, list of activities). Download the PDF (and the
>    Excel attachment if the Kanwil publishes one).
> 2. Do the same for 2025/2026 if it is still published.
> 3. On `kemenag.go.id` or `pendis.kemenag.go.id`, find the national guideline these follow: Keputusan Direktur
>    Jenderal Pendidikan Islam on the Kalender Pendidikan Madrasah Tahun Ajaran 2026/2027 (news sites cite Nomor 4860
>    Tahun 2026; check the number on the document). Download the PDF.
> 4. Only if the Kanwil site has no copy: a copy published by a Kemenag kabupaten/kota office (`*.kemenag.go.id`) is
>    fine. Do **not** use blogs or teacher sites (ayomadrasah, websiteedukasi, …) as the source; note their URLs only
>    if they point to the official file.
> 5. Write `SOURCE.txt`: for each file the page URL, file URL, decree number and signing date as printed, download
>    time (UTC), size and SHA-256. Note anything missing or inconsistent.
> 6. Zip the folder and give it to the user.

The cloud session then transcribes the lampiran into `data/kaldik-madrasah-jateng/` in the same shape as
`kaldik-jateng` (events per level RA/MI/MTs/MA/MAK, `estimate`, `ref`, `skb` check against `libur-nasional`).

## Brief R-10b

Why: `atletik-kelompok-umur` and `atletik-nomor` cover World Athletics and O2SN 2026; the PASI youth groups (U14,
U16) and the student games POPDA Jawa Tengah and POPNAS are missing. Checked from the cloud on 2026-11-27:
`pasi.or.id` and `popnas2025.id` do not answer (proxy 502), `dispora.jatengprov.go.id` loads but lists no juknis
(its pages are filled by scripts), and the POPNAS XVII 2025 general guideline and a Kabupaten Semarang POPDA 2026
draft exist only as Scribd copies, which are not official sources.

Starter prompt for a Claude in Chrome session (the user runs it and uploads the zip to a cloud session):

> Collect official athletics rules for youth age groups and student games in Indonesia. Public pages only, no
> sign-in, no captcha, at most one page every 2 seconds. Save every file unchanged in a folder `R-10b-atletik/`,
> with one subfolder per item (`1-pasi/`, `2-popda-jateng/`, `3-popnas/`, `4-o2sn-2027/`).
>
> What matters in every document: age limits (birth date or age on a reference date), age groups, events per group
> and gender, implement weights (shot, discus, javelin, hammer), hurdle heights and spacing, how many events an
> athlete may enter, relay rules, and how results or team standings are scored.
>
> 1. **PASI (PB Persatuan Atletik Seluruh Indonesia).** On `pasi.or.id` (or the links in its official Instagram
>    or Facebook profile), find the current rules or circular on age groups for national and regional
>    championships: U14, U16, U18, U20 (Kejurnas, Kejurda, "Kejurnas Atletik Remaja/Junior", "Indonesia U18/U20
>    Open"). Take the latest technical handbook or regulations (often "Technical Handbook", "Ketentuan Teknis",
>    "Peraturan Lomba", "Surat Edaran"). Also look on the site of Pengprov PASI Jawa Tengah if it has one. If PASI
>    publishes only an announcement image or post, save the page as HTML and the image.
> 2. **POPDA Jawa Tengah.** On `dispora.jatengprov.go.id` (menus PPID, informasi publik, events, berita) and
>    `jdih.jatengprov.go.id`, find the latest Petunjuk Teknis (juknis) of Pekan Olahraga Pelajar Daerah (POPDA)
>    Provinsi Jawa Tengah with the athletics section (2026, else 2025). If the province does not publish it, a copy
>    on an official kabupaten/kota site (`*.go.id`, e.g. Dinporapar or Dindikpora pages) of the **provincial** juknis
>    is fine; save a kabupaten's own POPDA juknis only for Kabupaten Kudus, marked as such.
> 3. **POPNAS.** On `kemenpora.go.id`, `deputi3.kemenpora.go.id`, `dispora.jakarta.go.id` and `popnas2025.id`, find
>    the POPNAS XVII 2025 (Jakarta) general guideline (Pedoman Umum) and the athletics technical handbook (Technical
>    Handbook / juknis cabor atletik), and the age limits it sets. If a newer POPNAS (2027) guideline is already
>    published, take it too.
>    Also, only if Puspresnas (`pusatprestasinasional.kemdikbud.go.id`) has published the O2SN **2027** guides
>    (SD, SMP, SMA) with their athletics scoring tables, save them in `4-o2sn-2027/` (the 2026 guides are done).
> 4. Do **not** use Scribd, blogs or news sites as the source. If such a copy is the only one found, write its URL
>    in `SOURCE.txt` with a note, and do not download anything that needs a login.
> 5. Write `SOURCE.txt`: for each file the page URL, file URL, title, number and date as printed on the document,
>    issuer, download time (UTC), size and SHA-256. List what you could not find and where you looked.
> 6. Zip the folder and give it to the user.

The cloud session then verifies the SHA-256 values, keeps the raw files in `sources/atletik/` (F-027), and adds the
PASI groups and the POPDA/POPNAS eligibility, events and implements to `atletik-kelompok-umur` and `atletik-nomor`
through `tools/converters/atletik.py`, each championship with its own reference date.

## Brief R-14

Why: `data/wilayah` and `data/kodepos` follow Kepmendagri 300.2.2-2138/2025 (via cahyadsn). The newer decree
300.2.2-2430/2025 exists, but on 2026-11-26 the upstream data file had not been updated yet (see `docs/progress.md`).
With the official attachment, a cloud session can build `wilayah` straight from the decree.

Starter prompt for a Claude in Chrome session (the user runs it and uploads the zip to a cloud session):

> Collect the official decree on Indonesian region codes. Public pages only, no sign-in, no captcha, at most one page
> every 2 seconds. Save every file unchanged in a folder `R-14-kepmendagri-2430-2025/`.
>
> 1. On `jdih.kemendagri.go.id` (search "300.2.2-2430" or "kode dan data wilayah administrasi pemerintahan"), open
>    **Keputusan Menteri Dalam Negeri Nomor 300.2.2-2430 Tahun 2025** on the codes and data of government
>    administrative regions and islands. Check the number, title and signing date on the document itself; do not
>    rely on the page title alone.
> 2. Download the decree (PDF) and **every attachment** (lampiran). The attachment is large and may be split into
>    several files (for example one per province, or separate parts for regions and islands); download all parts
>    and keep their file names. If an Excel or CSV version is offered next to the PDF, download it too.
> 3. If JDIH has no copy or the attachment is missing, look on `kemendagri.go.id` (Produk Hukum) or the site of the
>    Direktorat Jenderal Bina Administrasi Kewilayahan. Do **not** use blogs, news sites or GitHub copies as the
>    source; write their URLs in `SOURCE.txt` only if they link to the official file.
> 4. If the decree page lists what changed against the previous decree (300.2.2-2138 Tahun 2025), save that page as
>    HTML too.
> 5. Write `SOURCE.txt`: for each file the page URL, file URL, decree number, title and signing date as printed,
>    download time (UTC), size and SHA-256. Note anything missing (e.g. a province whose attachment would not
>    download) or inconsistent.
> 6. Zip the folder and give it to the user.

The cloud session then:

1. Verifies the SHA-256 values and keeps the raw files in `sources/wilayah/` (public government documents).
2. Extracts the region table from the attachment (Excel/CSV if present, else text from the PDF), treating it as
   untrusted input. It checks every row: code shape, parent present, no duplicates, totals per province against
   the attachment's own summary table.
3. Compares the result with `data/wilayah` 2026-02-13 and lists codes added, removed and renamed. Region names keep
   the decree's spelling.
4. Builds `wilayah` with the signing date as its version, then rebuilds `kodepos` on the new codes. Villages whose
   code is new get no postal code (null) rather than a guessed one. It also re-runs the `sekolah` build so its
   region codes follow, and records every changed count in the manifests and the changelog.

## Brief R-19

> 1. Download `https://ditsd.kemendikdasmen.go.id/upload/pages/permendikdasmen-8-2026_1770859958.pdf` and, if it
>    opens, the copy of Permendikdasmen Nomor 8 Tahun 2026 on `jdih.kemendikdasmen.go.id`. Do not rename them.
> 2. On `arkas.kemendikdasmen.go.id` or `pusatinformasi.rumahpendidikan.kemendikdasmen.go.id`, look for the official
>    list of account codes (kode rekening belanja, kode kegiatan/komponen) for Dana BOS, BOP PAUD and BOP Kesetaraan,
>    tahun anggaran 2026: a PDF or spreadsheet the ministry publishes, with its date. Download it unchanged.
> 3. Do **not** use blogs, school sites, or lists copied from the ARKAS application screens; write their URLs in
>    `SOURCE.txt` only if they link to an official file.
> 4. Write `SOURCE.txt`: page URL, file URL, title and date as printed, download time (UTC), size, SHA-256 and page
>    count for each file. Zip the folder `R-19-komponen-bosp/` and give it to the user.

The cloud session then compares the regulation with the kept copy (SHA-256
`f0dd259ed0090223ae489016de9c55c7fa4991de63ad8b4c9c8e1fb22146bc5c`, 46 pages; if the bytes differ, compares the
text) and builds the account codes as a separate field or set (F-042).
