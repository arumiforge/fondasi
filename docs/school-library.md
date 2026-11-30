# School library (ADM-27)

Rules for the library feature of any Arumi Studios school app, first for public primary schools (SD negeri), where
a teacher often runs the library besides teaching (observation O-01 in `school-admin.md`). The aim is a library that
a busy teacher can keep in order in minutes a day: fast cataloguing, clear labels, quick loans, reports that fill
themselves, and an assistant that explains each step.

Data sets: `standar-perpustakaan` (national school library standard), `buku-teks` (books on the ministry's book
portal, by ISBN), `jenjang-buku` (official reading levels), `komponen-bosp` (book purchases). Decisions: F-046
(the standard), F-047 (this page).

## What the standard asks (summary)

The standard in force is Peraturan Perpustakaan Nasional 4/2024 (it revokes the 2017 standards); the full text and
41 checked facts per level are in `standar-perpustakaan`. For SD/MI the app shows these on its dashboard, each with
the printed rule and its Lampiran reference, and the school's gap:

- Collection: at least 1,000 titles; main textbooks 2 copies per subject; enrichment books 40 % fiction and 60 %
  non-fiction, with a minimum of titles per number of class groups (rombel); yearly growth of 10, 8 or 6 % by
  collection size.
- Processing: Indonesian cataloguing rules (PPI), Dewey classification and subject headings; call numbers,
  due-date slips and barcodes (the standard also names RFID; barcodes are enough to start).
- Stock-taking and weeding at least once every three years.
- Services: open at least 30 hours a week; at least 4 promotion activities a year.
- Room at least the size of one classroom; staff (3 when the school has more than 6 class groups, 1 may do for
  6 or fewer); budget at least 5 % of the school's budget excluding staff and maintenance (UU 43/2007, PP
  24/2014).
- A yearly report to the head of school.
- Accreditation (Kepka Perpusnas 157/2025, from 2026-01-02): 6 components, 41 indicators. The app offers a
  self-assessment with the instrument's options; it shows any total only as an estimate, because the instrument
  prints no formula from scores to the final grade. It scores barcode use, automation and regular reports
  (semester and monthly reports score higher than yearly).
- Loan period, loan limits, fines, opening hours above the minimum, weeding criteria and programmes are the
  school's choice (`school_decides`); the app ships editable defaults.

## Cataloguing in minutes

1. **Scan the ISBN** with the phone camera or a USB scanner. If the ISBN is in `buku-teks` (every book on the
   ministry's SIBI portal: 11,113 entries, 7,685 ISBNs), title, credits, publisher, year, kind, level, grade,
   reading level and subject fill in; the teacher checks and saves. One ISBN can match several entries: the app
   shows them and the teacher picks. Otherwise the teacher types the few required fields (title, author,
   publisher, year) and the app keeps the record locally. No third-party lookup is used until F-048 allows one.
2. **Copies**: one catalogue record per title, one copy record per physical book. Each copy gets an inventory
   number (nomor induk) and a barcode.
3. **Inventory number**: there is no national format. Default pattern, editable per school:
   `<running number>/<code of the school or library>/<YYYY>` with a five-digit running number per year (the model
   INLISLite uses). Numbers are never reused, also after weeding.
4. **Call number** (nomor panggil), as the Perpusnas cataloguing guide teaches: an `R` line for reference books,
   the class number, the first three letters of the main entry (author, or title when there is no author) in
   capitals, and the first letter of the title in lower case when the main entry is a person; volume number last.
   Example: `R / 920 / SOE / s`.
5. **Class number**: the teacher picks the Dewey class from a list with numbers and Indonesian names
   (`klasifikasi-ddc`: 10 classes, 100 divisions, 1,000 sections; English names beside them) or types a longer
   number. Schools that keep the Indonesian local options (Bahasa Indonesia at 410, Indonesian literature at 810,
   the Islam expansion 2X0–2X9) can switch them on as local captions. Arumi Studios uses the captions under a
   permission from OCLC for education and community service, kept outside the repository (F-050); every screen,
   label sheet and export that shows captions carries OCLC's notice from the set's manifest. Captions never leave
   Arumi Studios apps as a list of their own.
6. **Reading level**: the level printed on the cover is a field of the catalogue record, stored with its scheme:
   `jenjang-buku` holds the current levels of Kepmendikdasmen 225/2026 (A1, A2, B1–B3, C, D, E) and the previous
   ones of 030/P/2022 (A, B1–B3, C, D, E), because older books carry the 2022 symbols. The app draws its own
   symbols from shape, colour and the printed CMYK, never infers a grade from a level and never blocks a loan by
   level (children may borrow above or below it; it offers the Teknik Lima Jari check instead). A child's reading
   level is personal data.
7. **Labels**: print spine labels (call number) and barcode labels on A4 sticker sheets (`web-baseline.md` §11),
   plus due-date slips and book cards for schools that still use them.

## Loans

- Members are students and staff from the school's own records (no separate registration). A loan is: member,
  copy, loan date, due date, return date, staff who processed it, condition notes.
- Scan the member card, then the book. Returns: scan the book only.
- Overdue notices go to the homeroom teacher or, if the school wants, to parents without the book title in the
  message (`school-data.md`, notifications).
- **Children's data** (UU 27/2022: children's data is specific personal data). Keep full detail only while a loan
  is open or a fine unpaid. After return, or at the end of the school year at the latest, keep only counts per
  title and per class. A personal reading history is kept only for a reading programme the parents agreed to, and
  is deleted when it ends.

## Stock-taking and weeding

- Stock-taking: scan every copy on the shelves; the app lists missing, misplaced and damaged copies.
- Weeding by the criteria of the standard (number of copies, how current, how used). At a public school the books
  are regional assets: weeding produces a **proposal list** for the regional government's removal process
  (penghapusan), never a deletion. Records stay, marked with the proposal and later the decision.

## Purchases and BOSP

- Books bought with BOSP must have been assessed and listed on `buku.kemendikdasmen.go.id` (Permendikdasmen
  8/2026, Lampiran I): the app checks the ISBN against `buku-teks` and warns before a purchase is recorded.
- A purchase recorded in the school's finance feature (ADM-29) appears as copies to catalogue.

## Reports and exports

- Monthly, semester and yearly reports: collection by type and level, growth, loans and visits per class, the
  standard's gaps.
- **Regional asset list** (KIB E, books are "Aset Tetap Lainnya — Bahan Perpustakaan"): the official record stays
  the regional government's asset application. The app exports what that application needs, in two layouts
  because regions differ: one row per copy, or one row per title + acquisition date + source + unit price with
  count and total. Columns: asset code (set per school), title, author, publisher, year printed, acquisition date,
  source (pembelian, hibah, sumbangan…), unit price, count, condition. The capitalisation threshold and the asset
  code are settings per school until the national tables are in Fondasi.
- **INLISLite**: import and export catalogue records as MARC (`.mrc`, MARCXML) and its Excel template, so schools
  can move between systems.

## The assistant

Help follows `ai-assistant.md` (quick choices first, then answers from Fondasi's sets and this page): how to number
and label, how to do stock-taking, which books BOSP may buy, what the standard asks for the school's size. It never
sees loan histories and never guesses asset codes or prices.

## Open (user decisions and missing sources)

- National asset code tables (Permendagri 108/2016) and the KIB E form: not reachable from the cloud (R-23).
- The teaching-hours credit for a teacher who heads the library (Permendikdasmen 11/2025): not reachable from the
  cloud (R-24). The staff standard Permendiknas 25/2008 is in `standar-perpustakaan` (a teacher may head the
  library with D4/S1, a library certificate and 3 years of service; shown next to Perpusnas 4/2024's rule).
