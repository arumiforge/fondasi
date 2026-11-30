# Third-party notices

Fondasi is proprietary (`LICENSE`). Data sets and tools below come from or are derived from third parties.

| Item | Source | Licence / terms |
| --- | --- | --- |
| `data/wilayah/` | [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) `db/wilayah.sql`, codes and names per Kepmendagri No 300.2.2-2138 Tahun 2025; converted by `tools/converters/wilayah.mjs` | MIT, Copyright (c) 2025 cahya dsn (text below) |
| `data/sekolah/` | Public district lists of referensi.data.kemendikdasmen.go.id (Kemendikdasmen Dapodik reference data), crawled and converted by `tools/converters/sekolah.py` | Public government data, no personal data |
| `data/kaldik-jateng/`, `sources/kaldik-jateng/` | Peraturan Kepala Dinas Pendidikan Provinsi Jawa Tengah on the education calendar 2025/2026 and 2026/2027, pdk.jatengprov.go.id | Public government documents |
| `data/libur-nasional/`, `sources/libur-nasional/` | SKB 3 Menteri on national holidays and cuti bersama 2026 and 2027, published by Kemenko PMK (www.kemenkopmk.go.id) | Public government documents |
| `data/kaldik-madrasah-jateng/`, `sources/kaldik-madrasah-jateng/` | Keputusan Kepala Kantor Wilayah Kementerian Agama Provinsi Jawa Tengah Nomor 1681 Tahun 2026 (copy received from the user) | Public government document |
| `data/mapel/`, `sources/mapel/` | Permendikdasmen 13/2025, Permendikbudristek 12/2024, KMA 1503/2025 (copies from arumiforge/sinaubareng) | Public government documents |
| `data/capaian-pembelajaran/`, `sources/capaian-pembelajaran/` | Kepka BSKAP 046/H/KR/2025, Kepka BKPDM 020/2026, SK Dirjen Pendis 9941/2025 (copies from arumiforge/sinaubareng; provenance in `SOURCE.txt`) | Public government documents |
| `data/kerangka-tka/`, `sources/kerangka-tka/` | Perka BSKAP 047/H/AN/2025, Kepmendikdasmen 56/2026 (copies from arumiforge/sinaubareng). The sample questions of 047 part IV reproduce, as printed in the regulation, a poem by Hartojo Andangdjaja, a text adapted from bobo.grid.id and two website screenshots; they are used for education with credit to their owners (F-034; each stimulus has an `attribution`: Hartojo Andangdjaja; Majalah Bobo, bobo.grid.id; Noordin Ahya, WartaKU; an unnamed site, credited to the regulation). Category limits are taken from press reports (ANTARA, detikEdu, Medcom.id; facts with references) | Public government documents (UU 28/2014 Pasal 42); third-party works inside them stay with their owners and are shown with their credit |
| `data/skema-ptk/`, `sources/skema-ptk/` | Field structure of the PTK form and exports of Aplikasi Dapodik versi 2027 (Kemendikdasmen), via `ekspor-dapodik` and `referensi-dapodik`; schema written by Arumi Studios | Structure of a public government application; no content copied |
| `data/komponen-bosp/`, `sources/komponen-bosp/` | Permendikdasmen 8/2026, Petunjuk Teknis Pengelolaan Dana BOSP (Kemendikdasmen; SALINAN of the Biro Hukum, copy published by Dinas Pendidikan Kabupaten Lebak) | Public government document |
| `data/klasifikasi-arsip/`, `sources/klasifikasi-arsip/` | Permendagri 83/2022 Kode Klasifikasi Arsip di Lingkungan Kementerian Dalam Negeri dan Pemerintah Daerah (SALINAN of the Biro Hukum Kemendagri, copy published by JDIH Kota Bandung); KMA 44/2010 Pedoman Penataan Kearsipan di Lingkungan Kementerian Agama (Ditjen Bimas Islam printing, copy published by Kanwil Kemenag Sulawesi Tengah) | Public government documents |
| `data/kebiasaan-anak-hebat/`, `sources/kebiasaan-anak-hebat/` | SEB Mendikdasmen 1/2025, Mendagri 800.2.1/225/SJ, Menag 1/2025; Kemendikdasmen "Panduan Penerapan Gerakan Tujuh Kebiasaan Anak Indonesia Hebat" (PAUD, SD, SMP, SMA/SMK, SLB, Orang Tua/Wali, Maret 2025) and the official templates folder (cerdasberkarakter.kemendikdasmen.go.id) | Public government documents |
| `data/asesmen-rapor/`, `sources/asesmen-rapor/` | Panduan Pembelajaran dan Asesmen Edisi Revisi 2025 (BSKAP Kemendikdasmen, via Ruang GTK / uploads.belajar.id); Permendikbudristek 21/2022 (SALINAN, via Ruang GTK); Permendikdasmen 10/2025 (copy published by JDIH Kota Surabaya); reuses Permendikdasmen 13/2025 and KMA 1503/2025 from `sources/mapel/` | Public government documents |
| `data/standar-perpustakaan/`, `sources/standar-perpustakaan/` | Peraturan Perpustakaan Nasional 4/2024 (e-signed original, copy published by Dinas Kearsipan dan Perpustakaan Kabupaten Kendal); Keputusan Kepala Perpustakaan Nasional 157/2025 (e-signed original, copy published by FPPTI Jawa Tengah); UU 43/2007 (Setneg SALINAN via JDIH BKN); PP 24/2014 and Penjelasan (JDIH Kemenkeu); Permendiknas 25/2008 (Depdiknas SALINAN, copy received from the user) | Public government documents |
| `data/buku-teks/`, `sources/buku-teks/` | SIBI, Pusat Perbukuan Kemendikdasmen: public catalogue APIs of buku.kemendikdasmen.go.id (api.buku.cloudapp.web.id, api.buku.kemendikdasmen.go.id), crawled by `tools/converters/buku-teks.py`; PDFs linked, not copied | Public government data; credits printed in published books kept as printed (F-048) |
| `data/jenjang-buku/`, `sources/jenjang-buku/` | Kepmendikdasmen 225/2026 and Perkabadan BSKAP 030/P/2022 tentang Pedoman Perjenjangan Buku; passages of Permendikbudristek 22/2022 (Kemendikdasmen / Pusat Perbukuan, via SIBI buku.kemendikdasmen.go.id) | Public government documents |
| `data/klasifikasi-ddc/`, `sources/klasifikasi-ddc/` | OCLC, "DDC 23 Summaries" (oclc.org/content/dam/oclc/dewey/ddc23-summaries.pdf; not kept, SHA-256 in `SOURCE.txt`); notice wording from OCLC's WebDewey Commercial License Agreement (2026-07-10) §4.2; Indonesian DDC list `daftar-ddc.pdf` received from the user 2026-11-30 (origin not stated; kept with its author metadata removed); Indonesian captions translated by Arumi Studios | DDC captions and their Indonesian translations © OCLC, used under a permission held by Arumi Studios for education and community service, which covers Perpusnas's Indonesian translation (document kept outside the repository); not for redistribution outside Arumi Studios apps. "The Dewey Decimal Classification is © 2003–2026 OCLC, Inc. Used with Permission. DDC, Dewey, Dewey Decimal Classification and WebDewey are registered trademarks/service marks of OCLC, Inc." |
| `sources/atletik/o2sn/` | Panduan O2SN 2026 SD, SMP, SMA and their scoring tables (copies received from the user; converted 2026-11-26) | Public government documents |
| `sources/atletik/popda-jateng/`, `sources/atletik/popnas/` | Juknis POPDA Tingkat Provinsi Jawa Tengah 2026 (Dispora Jateng); Laporan Kinerja 2025 Sesdep 3 (Kemenpora), quoting the POPNAS age rule | Public government documents |
| `sources/wilayah/` | Keputusan Menteri Dalam Negeri Nomor 300.2.2-2430 Tahun 2025 (copy received from the user), used to check `data/wilayah` | Public government document |
| `data/kodepos/` | [cahyadsn/wilayah_kodepos](https://github.com/cahyadsn/wilayah_kodepos) `db/wilayah_kodepos.sql`; converted by `tools/converters/kodepos.py` | MIT, Copyright (c) 2024 Cahya DSN (`data/kodepos/LICENSE.txt`) |
| `sources/sekolah/batas-wilayah/` | [cahyadsn/wilayah_boundaries](https://github.com/cahyadsn/wilayah_boundaries) `db/kab/*.sql` (commit 2c0d8c7, simplified regency boundaries), used only to check `sekolah` coordinates (R-17); not published as data | MIT, Copyright (c) 2024 Cahya DSN (`sources/sekolah/batas-wilayah/LICENSE`) |
| `data/atletik-*/`, `sources/atletik/` | World Athletics Book C C1.1/C2.1 Competition & Technical Rules (2026), IAAF Scoring Tables for Combined Events (2016), worldathletics.org | Copyright World Athletics; facts with references and private raw copies by decision F-027 |
| `data/atletik-rekor/`, `sources/atletik-rekor/` | PASI national record tables (www.pbpasi.org); World Athletics record lists (worldathletics.org/records); English Wikipedia "List of Indonesian records in athletics" (wikitext kept in `sources/` for the cross-check only, nothing copied into data) | Records published by PASI and World Athletics, used as facts with references (F-027, F-037); Wikipedia text CC BY-SA 4.0, Wikipedia contributors |
| `data/ekspor-dapodik/` | Column headers and form labels of Excel exports of Aplikasi Dapodik versi 2027 (Kemendikdasmen), received from the user; the exports themselves are not kept (F-038) | Structure of a public government application; no content copied |
| `data/referensi-dapodik/`, `sources/referensi-dapodik/` | Option labels, GTK detail categories and local web service field names of Aplikasi Dapodik 2027 (Kemendikdasmen), observed by the user's read-only tool; status hidup from the Panduan Aplikasi Dapodik versi 2027 | Labels and field names of a public government application; facts |
| `server/setup.sh` installs | Docker (Docker Inc. apt repository), cloudflared (Cloudflare apt repository), Cockpit (Ubuntu) | Installed on the server from their vendors; not redistributed here |
| `data/batas-wilayah/`, `sources/batas-wilayah/` | Badan Informasi Geospasial, Basis Data Batas Wilayah Administrasi Edisi Juni 2026 (`geoservices.big.go.id`, layer BATAS_DESAKEL_AR); simplified by `tools/converters/batas-wilayah.py` | Informasi Geospasial Dasar, open by law (UU 4/2011 Pasal 12 huruf e, Pasal 42); credit "Sumber: Badan Informasi Geospasial" |

### cahyadsn/wilayah (MIT)

```
Copyright (c) 2025 by cahya dsn; cahyadsn@gmail.com

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

