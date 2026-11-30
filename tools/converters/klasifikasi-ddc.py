#!/usr/bin/env python3
"""Build the data set `klasifikasi-ddc`: Dewey Decimal Classification captions for school libraries (catalog feature
ADM-27, docs/school-library.md): the 10 main classes, 100 divisions and 1,000 sections of the DDC 23 Summaries, each
with its English caption (OCLC) and a plain Indonesian caption (label_id), plus the Islam expansion 2X0-2X9 of the
Indonesian list the user supplied.

Sources (sources/klasifikasi-ddc/SOURCE.txt; untrusted input, parsed only, never executed):
  - OCLC, "DDC 23 Summaries" (ddc23-summaries.pdf, 17 pages). © OCLC. Not kept in the repository: the converter
    downloads it into CACHE_DIR when missing and stops unless its SHA-256 matches.
  - daftar-ddc.pdf (18 pages, an Excel 2007 export of 2011-02-02, origin not stated), received from the user on
    2026-11-30 and kept with its author metadata removed: about a thousand three-digit numbers with Indonesian captions of an older DDC edition, with local
    options (Bahasa Indonesia at 410, Indonesian literature at 810) and an Islam expansion 2X0-2X9.
  - daftar-errata.tsv: printing errors of that list (wrong numbers, misprints, non-KBBI spellings), F-031 style.
  - label-id.tsv: the reviewable mapping, one row per DDC 23 entry: level, number, label_id_source, label_id, note.
    Every Indonesian caption comes from this file; none is written in this script.

English captions (unchanged from the first build): `pdftotext -layout`, page 6 (Main Classes), page 7 (Hundred
Divisions) and pages 8-17 (Thousand Sections), two columns each. The script stops unless every summary line parses,
the counts are 10 / 100 / 1,000, every number of each level is present once and in order, every parent exists, each
section page carries its class number as heading, every number-caption pair equals an independent reading of the word
coordinates (pdfplumber), and every erratum applies once. Status comes from the printed caption: "[Unassigned]" ->
unassigned, "(Optional number)" -> optional.

The Indonesian list: `pdftotext -layout`; level by indentation (class lines at most 5 spaces in, division lines 6-11,
section lines 12 or more), checked against the number (a class is X00, a division XY0 of the current class, a section
XYZ of the current division) and against an independent pdfplumber reading of every number-caption pair. Captions stay
as printed in `label_id_list`. A class line's printed range ("200 - 299") is part of the printed caption and is ignored
when captions are compared. Lines printed under a wrong number and misprints are corrected only through
daftar-errata.tsv, each erratum applying exactly once.

label_id (label-id.tsv) rules, all checked here:
  - every DDC 23 entry has exactly one row; label_id is in title case (EYD: capital first letter of every word and of
    each part of a hyphenated word, function words such as 'dan', 'di', 'yang' lower case after the first word),
    except the markers '(Belum digunakan)' (unassigned) and '(Nomor opsional)' (optional), which follow the status;
  - `daftar`: the list prints this number at this level and label_id equals the list caption after the errata, with
    '&' read as 'dan', in title case (unassigned: the list prints '(Belum digunakan)'); the printed caption is found in
    the list's text;
  - `daftar_disesuaikan`: the list prints the number; label_id differs from the plain `daftar` reading; a note says why;
  - `terjemahan`: translated from the English caption by Arumi Studios (the list lacks the number or its caption
    follows an older edition and means something else).

Version: the newest dated source. The OCLC PDF (last modified 2024-08-01) is newer than the list (2011-02-02), so the
version stays 2024-08-01.

  python3 -I tools/converters/klasifikasi-ddc.py sources/klasifikasi-ddc data/klasifikasi-ddc CACHE_DIR
"""
import collections
import csv
import hashlib
import json
import os
import re
import subprocess
import sys

PDF_NAME = "ddc23-summaries.pdf"
PDF_URL = "https://www.oclc.org/content/dam/oclc/dewey/ddc23-summaries.pdf"
PDF_SHA256 = "87d9b5a163404878b05b675271a4b86ec3218e7646aa155657beac303c2bc455"
PDF_PAGES = 17
PAGE_CLASSES, PAGE_DIVISIONS, FIRST_SECTION_PAGE = 6, 7, 8

LIST_NAME = "daftar-ddc.pdf"
# The file as kept: the user's upload with its document metadata removed (no person's name; SOURCE.txt gives the
# SHA-256 as received, cd16ed00…c970). Page content streams are unchanged.
LIST_SHA256 = "d3ee0963e930e9c27537670575286e63d2cbc007f8220318387f36d8a64b1012"
LIST_PAGES = 18
LIST_HEADER = "Dewey Decimal Classification"
ERRATA_FILE = "daftar-errata.tsv"
MAPPING_FILE = "label-id.tsv"

PAGE_NOTE = "Consult schedules for complete and exact headings"
INTRO_NOTE = ("The headings associated with the numbers in the summaries have been edited for browsing purposes, and "
              "do not necessarily match the complete headings found in the schedules.")

# OCLC's current notice for posting the DDC23 Summaries ("the first three levels of the DDC"): WebDewey Commercial
# License Agreement, version date 2026-07-10, section 4.2 ("display the following notice verbatim on the initial screen
# where the DDC23 Summaries are first presented"; "Company will update [YYYY] annually as appropriate"). The Summaries
# PDF itself prints no notice.
NOTICE_TEMPLATE = ("The Dewey Decimal Classification is © 2003–[YYYY] OCLC, Inc. Used with Permission. DDC, Dewey, "
                   "Dewey Decimal Classification and WebDewey are registered trademarks/service marks of OCLC, Inc.")
NOTICE_YEAR = "2026"
LICENCE = ("DDC captions © OCLC, used under a permission held by Arumi Studios for education and community service "
           "(document kept outside the repository; it covers Perpusnas's Indonesian translation, user 2026-11-30); not "
           "for redistribution outside Arumi Studios apps.")

# Printing errors of the OCLC Summaries (F-031): (level, number, printed caption) -> caption as meant, reason.
ERRATA = [
    ("division", "350", "Public administration & military science Social",
     "Public administration & military science",
     "the first word of the 360 caption is printed at the end of the 350 line (p. 7); section 350 prints "
     "'Public administration and military science' (p. 11)"),
    ("division", "360", "problems & social services",
     "Social problems & social services",
     "'Social' is printed at the end of the 350 line above (p. 7); section 361 prints 'Social problems and "
     "services' (p. 11)"),
    ("section", "710", "Area planning and landscape architecture Area",
     "Area planning and landscape architecture",
     "the first word of the 711 caption is printed at the end of the 710 line (p. 15); division 710 prints "
     "'Area planning & landscape architecture' (p. 7)"),
    ("section", "711", "planning (Civic art)",
     "Area planning (Civic art)",
     "'Area' is printed at the end of the 710 line above (p. 15)"),
]

STATUS_BY_CAPTION = {"[Unassigned]": "unassigned", "(Optional number)": "optional"}
MARKER_BY_STATUS = {"unassigned": "(Belum digunakan)", "optional": "(Nomor opsional)"}
LIST_UNUSED = "(belum digunakan)"  # compared case-insensitively: the list prints both 'digunakan' and 'Digunakan'
SOURCES = ("daftar", "daftar_disesuaikan", "terjemahan")
LEVELS = ("class", "division", "section")

# Words written in lower case inside a title (EYD: kata depan, kata hubung, kata sandang) unless first.
FUNCTION_WORDS = {"dan", "di", "ke", "dari", "yang", "untuk", "dengan", "atau", "serta", "pada", "dalam", "oleh",
                  "bagi", "tentang", "sebagai", "terhadap", "antara", "sampai", "sejak", "sekitar", "sebelum",
                  "sesudah", "menurut", "tanpa", "karena"}

INDONESIAN = {
    "status": "filled: every entry has label_id",
    "rule": "label_id is a plain Indonesian caption with the meaning of the DDC 23 English caption, in title case "
            "(EYD) and KBBI spelling. label_id_source says where it comes from: 'daftar' (the caption of the "
            "Indonesian list the user supplied, unchanged in meaning; only misprints, spelling and capitals "
            "corrected, see errata_daftar), 'daftar_disesuaikan' (the list's caption adjusted to DDC 23; why in "
            "label_id_note) or 'terjemahan' (translated from the English caption by Arumi Studios, because the list "
            "lacks the number or its caption follows an older edition and means something else). Translating is "
            "covered by Arumi Studios' OCLC permission, which includes Perpusnas's Indonesian translation (user, "
            "2026-11-30). label_id_list keeps the list's caption exactly as printed.",
    "list_origin": "The list does not name its publisher; it is not known to be a Perpustakaan Nasional publication. "
                   "Its captions follow editions before DDC 22 (Christianity at 201-209, comparative religion at "
                   "291, life sciences at 574) with local options (Bahasa Indonesia at 410, Indonesian literature at "
                   "810, Indonesia at 031, 051, 061, 071, 081) that DDC 23 does not have; Perpusnas classes Indonesian "
                   "at 499.221 and Indonesian literature at 899.221.",
    "checked": [
        {"title": "Pedoman Pengolahan Bahan Perpustakaan (edisi revisi)", "publisher": "Perpustakaan Nasional RI",
         "year": 2013, "isbn": "978-979-008-458-2",
         "copy": "repository.unsri.ac.id/37116 (mirror of the Perpusnas publication)",
         "sha256": "690d3426a8dc73013f11f16043e37b6cc0f9c1de17d7292e57a8660f53ec7bdd",
         "finding": "Names DDC edition 23 as the scheme (3.12.2) and prints a few full notations for Indonesian "
                    "subjects (3.12.3, e.g. 499.221, 899.221, 959.8); prints no main classes, divisions or sections."},
        {"title": "Perluasan dan penyesuaian notasi DDC untuk wilayah Indonesia, Ed. 4", "publisher":
         "Perpustakaan Nasional RI", "year": 2015, "isbn": "978-979-008-680-7",
         "copy": "lib.unair.ac.id/wplib/wp-content/uploads/2023/07/PERPUSNAS_DDC_2015.pdf",
         "sha256": "44f0b6d367a62b66c043689969ce5e219e40f68f7ce1d593350ed49486d39a4a",
         "finding": "Only the area table -598 (Indonesia to kabupaten/kota); no three-digit captions."},
        {"title": "Peraturan Perpustakaan Nasional 4/2024 (Standar Nasional Perpustakaan Sekolah/Madrasah)",
         "publisher": "Perpustakaan Nasional RI", "year": 2024,
         "copy": "sources/standar-perpustakaan/",
         "finding": "Names the 'bagan klasifikasi Dewey (Dewey Decimal Classification)'; no captions."},
    ],
    "not_reached": [
        "Terjemahan Klasifikasi Desimal Dewey: DDC ringkas edisi ke-14 (Perpustakaan Nasional RI, 2011/2013; "
        "library catalogue records only, no digital copy found)",
        "Terjemahan Klasifikasi Desimal Dewey: DDC ringkas edisi ke-15 (Perpustakaan Nasional RI, 2018 per one "
        "library catalogue record; OCLC's translations page lists an Indonesian Abridged Edition 15 by the National "
        "Library of Indonesia)",
        "perpusnas.go.id, jdih.perpusnas.go.id, ejournal.perpusnas.go.id, opac.perpusnas.go.id (Cloudflare 403 from "
        "this cloud, also in a headless browser)",
    ],
    "copyright": "OCLC's translations page states that all copyright rights in the DDC are owned by OCLC, Inc.; the "
                 "Perpusnas translations are OCLC-licensed translations.",
}


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(cache):
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, PDF_NAME)
    if not os.path.exists(path):
        subprocess.run(["curl", "-sSfL", "--retry", "3", "-m", "300", "-o", path + ".part", PDF_URL], check=True)
        os.replace(path + ".part", path)
    got = sha256(path)
    if got != PDF_SHA256:
        raise SystemExit(f"{path}: SHA-256 {got}, expected {PDF_SHA256} (OCLC changed the file: review, then update)")
    return path


def pages(pdf, mode, count):
    text = run(["pdftotext", mode, "-enc", "UTF-8", pdf, "-"])
    parts = text.split("\f")
    if len(parts) < count:
        raise SystemExit(f"{pdf}: {len(parts)} pages in pdftotext {mode}, expected {count}")
    return parts


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------------------------------- OCLC Summaries

ONE = re.compile(r"^\s*(\d{3})\s+(\S.*?)\s*$")
TWO = re.compile(r"^\s*(\d{3})\s+(\S.*?)\s{2,}(\d{3})\s+(\S.*?)\s*$")


def parse_layout(pdf):
    """Return {level: [(number, caption, page)]} from the layout text, columns read left then right."""
    text = pages(pdf, "-layout", PDF_PAGES)
    out = {"class": [], "division": [], "section": []}
    headings = {}
    for pno in range(PAGE_CLASSES, PDF_PAGES + 1):
        level = "class" if pno == PAGE_CLASSES else "division" if pno == PAGE_DIVISIONS else "section"
        left, right = [], []
        for line in text[pno - 1].splitlines():
            s = line.strip()
            if not s or s == PAGE_NOTE:
                continue
            if s in ("DDC 23 Summaries", "Main Classes", "Second Summary", "Hundred Divisions", "Third Summary",
                     "Thousand Sections"):
                continue
            if level == "section" and re.fullmatch(r"\d00", s):
                headings[pno] = s
                continue
            m = TWO.match(line) if level != "class" else None
            if m:
                left.append((m[1], m[2], pno))
                right.append((m[3], m[4], pno))
                continue
            m = ONE.match(line)
            if m and level == "class":
                left.append((m[1], m[2], pno))
                continue
            raise SystemExit(f"p. {pno}: line not parsed: {line!r}")
        out[level].extend(left + right)
    for pno in range(FIRST_SECTION_PAGE, PDF_PAGES + 1):
        want = f"{pno - FIRST_SECTION_PAGE}00"
        if headings.get(pno) != want:
            raise SystemExit(f"p. {pno}: heading {headings.get(pno)!r}, expected {want}")
    return out


def coordinate_pairs(pdf):
    """Independent reading with pdfplumber: every number word at a column's left edge, paired with the words whose
    vertical centre lies within 3.5 pt of the number's, right of it and inside the same column."""
    import pdfplumber  # noqa: E402 (only needed here)

    pairs = {}
    with pdfplumber.open(pdf) as doc:
        for pno in range(PAGE_CLASSES, PDF_PAGES + 1):
            words = doc.pages[pno - 1].extract_words(x_tolerance=1.5, y_tolerance=1)
            nums = [w for w in words if re.fullmatch(r"\d{3}", w["text"]) and (w["x0"] < 60 or 315 < w["x0"] < 335)]
            for n in nums:
                cy = (n["top"] + n["bottom"]) / 2
                hi = 315 if n["x0"] < 60 else 10_000
                cap = sorted((w for w in words if w is not n and n["x1"] < w["x0"] < hi
                              and abs((w["top"] + w["bottom"]) / 2 - cy) < 3.5), key=lambda w: w["x0"])
                pairs[(pno, n["text"])] = " ".join(w["text"] for w in cap)
    return pairs


def expected_numbers(level):
    if level == "class":
        return [f"{i}00" for i in range(10)]
    if level == "division":
        return [f"{i:02d}0" for i in range(100)]
    return [f"{i:03d}" for i in range(1000)]


def parent_of(level, number):
    if level == "class":
        return None
    if level == "division":
        return number[0] + "00"
    return number[:2] + "0"


def build_english(pdf):
    parsed = parse_layout(pdf)
    pairs = coordinate_pairs(pdf)
    n_layout = sum(len(v) for v in parsed.values())
    if len(pairs) != n_layout:
        raise SystemExit(f"{n_layout} entries from the layout text, {len(pairs)} numbers found by coordinates")
    for level, rows in parsed.items():
        for number, caption, page in rows:
            if norm(pairs.get((page, number), "")) != norm(caption):
                raise SystemExit(f"p. {page} {number}: layout {caption!r}, coordinates {pairs.get((page, number))!r}")

    errata_index = {(lv, n): (printed, meant, reason) for lv, n, printed, meant, reason in ERRATA}
    used = set()
    entries, errata = [], []
    for level in LEVELS:
        rows = parsed[level]
        numbers = [n for n, _, _ in rows]
        if numbers != expected_numbers(level):
            dup = [n for n, c in collections.Counter(numbers).items() if c > 1]
            raise SystemExit(f"{level}: {len(numbers)} numbers, duplicates {dup}, expected the full ordered list")
        for number, caption, page in rows:
            caption = norm(caption)
            entry = {"number": number, "level": level, "parent": parent_of(level, number)}
            key = (level, number)
            if key in errata_index:
                printed, meant, reason = errata_index[key]
                if caption != printed:
                    raise SystemExit(f"erratum {key}: printed {caption!r}, listed {printed!r}")
                used.add(key)
                entry["label_en"] = meant
                entry["label_en_printed"] = printed
                errata.append({"level": level, "number": number, "page": page, "printed": printed, "meant": meant,
                               "reason": reason, "status": "resolved"})
            else:
                entry["label_en"] = caption
            entry["status"] = STATUS_BY_CAPTION.get(caption, "assigned")
            entry["page"] = page
            entries.append(entry)
    if used != set(errata_index):
        raise SystemExit(f"errata not used: {sorted(set(errata_index) - used)}")

    index = {(e["level"], e["number"]) for e in entries}
    up = {"division": "class", "section": "division"}
    for e in entries:
        if e["parent"] is not None and (up[e["level"]], e["parent"]) not in index:
            raise SystemExit(f"no parent for {e['level']} {e['number']}")
        if e["status"] == "assigned" and (e["label_en"].startswith("[") or e["label_en"].startswith("(Optional")):
            raise SystemExit(f"unexpected marker in {e['level']} {e['number']}: {e['label_en']!r}")
    return entries, errata


# ------------------------------------------------------------------------------------------- Indonesian list (daftar)

MAIN_LINE = re.compile(r"^( *)(\d{3})(\.?)(?:\s+(\S.*?))?\s*$")
ISLAM_LINE = re.compile(r"^( *)(2[xX]\d)(?:\.(\d))?(\.?)(?:\s+(\S.*?))?\s*$")
CLASS_RANGE = re.compile(r"\s+(\d)00 - (\d)99$")
ISLAM_TITLE = "KLASIFIKASI AGAMA ISLAM"


def parse_list(pdf):
    """Return (main lines, islam dict) from the layout text of the user's list. Main lines: dicts with page, level,
    number (as printed), caption (as printed), dot (number printed with a full stop)."""
    text = pages(pdf, "-layout", LIST_PAGES)
    main, crossrefs, title, islam = [], [], None, []
    for pno in range(1, LIST_PAGES + 1):
        for line in text[pno - 1].splitlines():
            s = line.strip()
            if not s or s == LIST_HEADER:
                continue
            m = ISLAM_LINE.match(line)
            if m:
                notation, sub, caption = m[2], m[3], norm(m[5] or "")
                if title is None and sub is None and caption != ISLAM_TITLE:
                    crossrefs.append({"printed": s, "page": pno})
                elif title is None:
                    title = {"printed": caption, "notation_printed": notation, "page": pno}
                else:
                    islam.append({"notation_printed": notation + (f".{sub}" if sub else "") + m[4],
                                  "notation": (notation.upper() + (f".{sub}" if sub else "")),
                                  "level": "sub" if sub else "main", "caption": caption or None, "page": pno})
                continue
            if title is not None:
                raise SystemExit(f"list p. {pno}: line after the Islam expansion not parsed: {line!r}")
            m = MAIN_LINE.match(line)
            if not m or not m[4]:
                raise SystemExit(f"list p. {pno}: line not parsed: {line!r}")
            indent = len(m[1])
            level = "class" if indent <= 5 else "division" if indent <= 11 else "section"
            main.append({"page": pno, "level": level, "number": m[2], "caption": norm(m[4]), "dot": bool(m[3])})
    if len(crossrefs) != 1 or title is None:
        raise SystemExit(f"list: {len(crossrefs)} Islam cross-references, title {title!r}; expected 1 and a title")
    # Islam expansion: 2X0 ... 2X9, each followed by .1 ... .9 in order.
    want = []
    for i in range(10):
        want.append(f"2X{i}")
        want.extend(f"2X{i}.{j}" for j in range(1, 10))
    if [e["notation"] for e in islam] != want:
        raise SystemExit(f"list: Islam expansion notations {[e['notation'] for e in islam]} not 2X0 ... 2X9.9")
    for e in islam:
        e["parent"] = e["notation"].split(".")[0] if e["level"] == "sub" else None
    return main, {"cross_reference": crossrefs[0], "title": title, "entries": islam}


def list_coordinates(pdf):
    """Independent reading with pdfplumber: every word at the start of a line that is a number (NNN, NNN., 2XN,
    2XN.N), paired with the words right of it whose vertical centre lies within 3.5 pt."""
    import pdfplumber  # noqa: E402

    pairs = collections.Counter()
    with pdfplumber.open(pdf) as doc:
        for pno in range(1, LIST_PAGES + 1):
            words = doc.pages[pno - 1].extract_words(x_tolerance=1.5, y_tolerance=1)
            for n in words:
                if not re.fullmatch(r"(\d{3}\.?|2[xX]\d(\.\d?)?)", n["text"]) or n["x0"] > 140:
                    continue
                cy = (n["top"] + n["bottom"]) / 2
                same = [w for w in words if abs((w["top"] + w["bottom"]) / 2 - cy) < 3.5]
                if min(w["x0"] for w in same) < n["x0"]:
                    continue  # not the first word of its line (a number inside a caption)
                cap = sorted((w for w in same if w is not n and w["x0"] > n["x1"]), key=lambda w: w["x0"])
                pairs[(pno, n["text"].rstrip("."), " ".join(w["text"] for w in cap))] += 1
    return pairs


def check_list_coordinates(pdf, main, islam):
    pairs = list_coordinates(pdf)
    layout = collections.Counter()
    for e in main:
        layout[(e["page"], e["number"], e["caption"])] += 1
    c = islam["cross_reference"]
    layout[(c["page"], c["printed"].split()[0], norm(c["printed"].split(None, 1)[1]))] += 1
    t = islam["title"]
    layout[(t["page"], t["notation_printed"], t["printed"])] += 1
    for e in islam["entries"]:
        layout[(e["page"], e["notation_printed"].rstrip("."), e["caption"] or "")] += 1
    got = collections.Counter({(p, n, norm(cap)): k for (p, n, cap), k in pairs.items()})
    if got != layout:
        diff = sorted((set(got) ^ set(layout)) | {k for k in got if got[k] != layout.get(k)})
        raise SystemExit(f"list: layout and coordinates differ: {diff[:10]}")
    return sum(layout.values())


def load_tsv(path, columns):
    with open(path, encoding="utf-8", newline="") as f:
        rows = [line for line in f if not line.startswith("#")]
    reader = csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE)
    if reader.fieldnames != columns:
        raise SystemExit(f"{path}: columns {reader.fieldnames}, expected {columns}")
    out = []
    for i, row in enumerate(reader, 2):
        if None in row or any(v is None for v in row.values()):
            raise SystemExit(f"{path}: row {i} has a wrong number of fields")
        out.append(row)
    return out


def apply_list_errata(main, islam, errata_rows):
    """Resolve wrong numbers, build each line's corrected caption, and return (index, errata list). index maps
    (level, number) -> list line with 'caption_corrected'."""
    by_number = {(r["level"], r["printed"]): r for r in errata_rows if r["kind"] == "number"}
    used = set()
    for e in main:
        key = (e["level"], f"{e['number']} {e['caption']}")
        if key in by_number:
            r = by_number[key]
            used.add(id(r))
            e["number_printed"], e["number"] = e["number"], r["meant"]
            if r["number"] != r["meant"]:
                raise SystemExit(f"erratum {key}: number column {r['number']} differs from meant {r['meant']}")
    index = {}
    for e in main:
        key = (e["level"], e["number"])
        if key in index:
            raise SystemExit(f"list: {key} printed twice (p. {index[key]['page']} and p. {e['page']})")
        e["caption_corrected"] = e["caption"]
        index[key] = e
    islam_index = {e["notation_printed"].rstrip(".").lower(): e for e in islam["entries"]}
    out = []
    for r in errata_rows:
        if r["kind"] not in ("number", "typo", "spelling") or r["status"] not in ("resolved", "unresolved"):
            raise SystemExit(f"erratum {r}: unknown kind or status")
        if r["kind"] == "number":
            if id(r) not in used:
                raise SystemExit(f"number erratum not used: {r}")
            line = index[(r["level"], r["meant"])]
            out.append({"level": r["level"], "number": r["meant"], "page": line["page"], "kind": "number",
                        "printed": r["printed"], "meant": f"{r['meant']} {line['caption']}", "status": r["status"],
                        "note": r["note"], "applied": "number"})
            continue
        if r["level"] == "islam":
            line = islam_index.get(r["number"].lower())
            target = "caption"
        else:
            line = index.get((r["level"], r["number"]))
            target = "caption_corrected"
        if line is None:
            raise SystemExit(f"erratum for a line the list does not have: {r}")
        if line[target].count(r["printed"]) != 1:
            raise SystemExit(f"erratum {r['level']} {r['number']}: {r['printed']!r} not found once in "
                             f"{line[target]!r}")
        if r["level"] != "islam":
            line["caption_corrected"] = line["caption_corrected"].replace(r["printed"], r["meant"])
        out.append({"level": r["level"], "number": r["number"], "page": line["page"], "kind": r["kind"],
                    "printed": r["printed"], "meant": r["meant"], "status": r["status"], "note": r["note"],
                    "applied": "none (caption kept as printed)" if r["level"] == "islam" else None})
    return index, out


def title_case(text):
    """EYD title capitals: every word and every part of a hyphenated word starts with a capital, the rest of the word
    is lower case; function words stay lower case unless first (also right after an opening bracket). Markers are
    returned unchanged."""
    if text in MARKER_BY_STATUS.values():
        return text
    words = text.split(" ")
    out = []
    for i, word in enumerate(words):
        parts = []
        for part in word.split("-"):
            m = re.match(r"^([^A-Za-zÀ-ÿ]*)(.*)$", part)
            lead, body = m[1], m[2].lower()
            bare = re.sub(r"[^a-zà-ÿ]", "", body)
            if i > 0 and lead in ("", "(") and bare in FUNCTION_WORDS and body == bare:
                parts.append(lead + body)
            else:
                parts.append(lead + body[:1].upper() + body[1:])
        out.append("-".join(parts))
    return " ".join(out)


def daftar_reading(level, line):
    """The list caption as a `daftar` label_id: corrected caption, class range dropped, '&' read as 'dan', title case;
    '(Belum digunakan)' for an unused number."""
    cap = line["caption_corrected"]
    if cap.lower() == LIST_UNUSED:
        return MARKER_BY_STATUS["unassigned"]
    if level == "class":
        m = CLASS_RANGE.search(cap)
        if m:
            cap = cap[:m.start()]
    return title_case(cap.replace(" & ", " dan "))


def build_indonesian(entries, src, list_pdf):
    main, islam = parse_list(list_pdf)
    n_coord = check_list_coordinates(list_pdf, main, islam)
    # Hierarchy of the list: class X00 in order, divisions inside their class, sections inside their division.
    cls = div = None
    for e in main:
        n = e["number"]
        if e["level"] == "class":
            if not n.endswith("00"):
                raise SystemExit(f"list p. {e['page']}: class line {n}")
            cls, div = n, None
        elif e["level"] == "division":
            if not n.endswith("0") or cls is None or n[0] != cls[0]:
                raise SystemExit(f"list p. {e['page']}: division {n} outside class {cls}")
            div = n
        elif div is None or (n[:2] != div[:2] and n != "351"):
            raise SystemExit(f"list p. {e['page']}: section {n} outside division {div}")
    errata_rows = load_tsv(os.path.join(src, ERRATA_FILE), ["level", "number", "kind", "printed", "meant", "status",
                                                            "note"])
    index, errata = apply_list_errata(main, islam, errata_rows)
    for e in main:
        if e["level"] == "section" and e["number"][:2] != parent_of("section", e["number"])[:2]:
            raise SystemExit(f"section {e['number']} after errata")
    flat_text = norm(" ".join(pages(list_pdf, "-layout", LIST_PAGES)))

    rows = load_tsv(os.path.join(src, MAPPING_FILE), ["level", "number", "label_id_source", "label_id", "note"])
    mapping = {}
    for r in rows:
        key = (r["level"], r["number"])
        if key in mapping:
            raise SystemExit(f"{MAPPING_FILE}: {key} twice")
        mapping[key] = r
    keys = [(e["level"], e["number"]) for e in entries]
    if set(mapping) != set(keys) or [(r["level"], r["number"]) for r in rows] != keys:
        missing, extra = set(keys) - set(mapping), set(mapping) - set(keys)
        raise SystemExit(f"{MAPPING_FILE}: rows must follow the entries' order; missing {sorted(missing)[:5]}, "
                         f"extra {sorted(extra)[:5]}")

    used_in_label = set()
    for e in entries:
        key = (e["level"], e["number"])
        r, line = mapping[key], index.get(key)
        source, label, note = r["label_id_source"], r["label_id"], r["note"].strip() or None
        where = f"{MAPPING_FILE} {e['level']} {e['number']}"
        if source not in SOURCES:
            raise SystemExit(f"{where}: source {source!r}")
        if not label or label != label.strip() or "  " in label:
            raise SystemExit(f"{where}: empty or badly spaced label_id {label!r}")
        if e["status"] in MARKER_BY_STATUS:
            if label != MARKER_BY_STATUS[e["status"]]:
                raise SystemExit(f"{where}: status {e['status']} needs {MARKER_BY_STATUS[e['status']]!r}")
        elif label in MARKER_BY_STATUS.values():
            raise SystemExit(f"{where}: assigned number with marker {label!r}")
        if label != title_case(label):
            raise SystemExit(f"{where}: {label!r} not in title case ({title_case(label)!r})")
        if source in ("daftar", "daftar_disesuaikan") and line is None:
            raise SystemExit(f"{where}: {source} but the list has no {key}")
        if line is not None and norm(line["caption"]) not in flat_text:
            raise SystemExit(f"{where}: printed caption {line['caption']!r} not found in the list text")
        if source == "daftar":
            want = daftar_reading(e["level"], line)
            if label != want:
                raise SystemExit(f"{where}: daftar label {label!r}, the list reads {want!r}")
            if line["caption_corrected"] != line["caption"]:
                used_in_label.add(key)
        if source == "daftar_disesuaikan":
            if not note:
                raise SystemExit(f"{where}: daftar_disesuaikan needs a note")
            if label == daftar_reading(e["level"], line):
                raise SystemExit(f"{where}: label equals the list's caption: use 'daftar'")
        e["label_id"] = label
        e["label_id_source"] = source
        e["label_id_note"] = note
        e["label_id_list"] = line["caption"] if line else None
        e["label_id_list_page"] = line["page"] if line else None
    for x in errata:
        if x["applied"] is None:
            x["applied"] = "label_id" if (x["level"], x["number"]) in used_in_label and \
                mapping[(x["level"], x["number"])]["label_id_source"] == "daftar" else \
                "none (label_id adjusted or translated)"

    # Report: list lines without a DDC 23 counterpart, and numbers whose use differs between the list and DDC 23.
    status = {(e["level"], e["number"]): e["status"] for e in entries}
    differences = []
    for e in main:
        key = (e["level"], e["number"])
        st = status.get(key)
        unused = e["caption"].lower() == LIST_UNUSED
        if st is None:
            differences.append({"level": e["level"], "number": e["number"], "page": e["page"],
                                "list": e["caption"], "ddc23": None, "issue": "no DDC 23 entry"})
        elif st == "assigned" and unused:
            differences.append({"level": e["level"], "number": e["number"], "page": e["page"], "list": e["caption"],
                                "ddc23": "assigned", "issue": "unused in the list, used in DDC 23"})
        elif st != "assigned" and (st == "optional" or not unused):
            differences.append({"level": e["level"], "number": e["number"], "page": e["page"], "list": e["caption"],
                                "ddc23": st, "issue": f"{'unused' if unused else 'used'} in the list, {st} in DDC 23"})
    printed_wrong = [{"page": e["page"], "printed": f"{e['number_printed']} {e['caption']}", "number": e["number"]}
                     for e in main if "number_printed" in e]
    counts = collections.Counter(e["level"] for e in main)
    daftar = {
        "file": f"sources/klasifikasi-ddc/{LIST_NAME}",
        "sha256": LIST_SHA256,
        "pages": LIST_PAGES,
        "page_header": LIST_HEADER,
        "pdf_created": "2011-02-02",
        "pdf_producer": "Microsoft Office Excel 2007",
        "received": "2026-11-30, from the user (an upload in the work session)",
        "origin": "not stated",
        "lines": {"class": counts["class"], "division": counts["division"], "section": counts["section"],
                  "three_digit_total": len(main), "unused": sum(e["caption"].lower() == LIST_UNUSED for e in main),
                  "numbers_with_full_stop": sum(e["dot"] for e in main),
                  "islam_expansion": len(islam["entries"]), "read_by_coordinates": n_coord},
        "printed_under_wrong_number": printed_wrong,
        "not_in_list": [{"level": lv, "number": n} for lv, n in keys if (lv, n) not in index],
        "differences": differences,
    }
    perluasan = {
        "title": islam["title"]["printed"],
        "page": islam["title"]["page"],
        "cross_reference": islam["cross_reference"],
        "source": "the Indonesian list supplied by the user (daftar-ddc.pdf), pages 17-18",
        "note": "An Indonesian adaptation for Islam, not part of DDC 23: 2X stands for the list's Islam notation "
                "(DDC 23 classes Islam at 297). Notation and caption exactly as printed; captions the list leaves "
                "blank are null. Apps that use it treat it as a local option of the school library.",
        "entries": [{"notation": e["notation"], "notation_printed": e["notation_printed"], "level": e["level"],
                     "parent": e["parent"], "caption": e["caption"], "page": e["page"]} for e in islam["entries"]],
    }
    return daftar, perluasan, errata


def build(pdf, src):
    entries, errata = build_english(pdf)
    list_pdf = os.path.join(src, LIST_NAME)
    got = sha256(list_pdf)
    if got != LIST_SHA256:
        raise SystemExit(f"{list_pdf}: SHA-256 {got}, expected {LIST_SHA256}")
    daftar, perluasan, errata_daftar = build_indonesian(entries, src, list_pdf)
    order = ["number", "level", "parent", "label_en", "label_en_printed", "label_id", "label_id_source",
             "label_id_note", "label_id_list", "label_id_list_page", "status", "page"]
    entries = [{k: e[k] for k in order if k in e} for e in entries]

    notice = NOTICE_TEMPLATE.replace("[YYYY]", NOTICE_YEAR)
    return {
        "name": "Dewey Decimal Classification: DDC 23 Summaries",
        "edition": "DDC 23 (Dewey Decimal Classification and Relative Index, Edition 23)",
        "publisher": "OCLC, Inc.",
        "notice": notice,
        "notice_template": NOTICE_TEMPLATE,
        "licence": LICENCE + " " + notice,
        "notice_rules": [
            "Show `notice` verbatim on the first screen (and in every file or print-out) where DDC captions appear; "
            "update the year to the current year each January (`notice_template`, [YYYY]).",
            "DDC numbers alone (a class number on a catalogue record, spine label or call number) need no captions; "
            "captions (label_en, label_id) are shown only inside Arumi Studios apps, never exported or published "
            "for others to reuse.",
            "OCLC's wording comes from its WebDewey Commercial License Agreement (version date 2026-07-10, section "
            "4.2). If the permission held by Arumi Studios prescribes other wording, that wording wins.",
        ],
        "caption_note": PAGE_NOTE,
        "caption_note_intro": INTRO_NOTE,
        "levels": {
            "class": {"summary": "DDC 23 Summaries: Main Classes", "count": 10, "number": "X00", "page": PAGE_CLASSES},
            "division": {"summary": "Second Summary: Hundred Divisions", "count": 100, "number": "XY0",
                         "page": PAGE_DIVISIONS},
            "section": {"summary": "Third Summary: Thousand Sections", "count": 1000, "number": "XYZ",
                        "pages": [FIRST_SECTION_PAGE, PDF_PAGES]},
        },
        "numbering": "Numbers are three-digit strings as printed. 000, 100 … 900 appear at all three levels (main "
                     "class, its first division, its first section), each with its own caption; an entry is "
                     "identified by level + number. parent: division -> its class (X00), section -> its division "
                     "(XY0).",
        "status_values": {
            "assigned": "a caption is printed",
            "unassigned": "printed '[Unassigned]': the number is not used (label_id '(Belum digunakan)')",
            "optional": "printed '(Optional number)': an option to standard practice; the caption is not printed "
                        "in the Summaries (label_id '(Nomor opsional)')",
        },
        "label_id_sources": {
            "daftar": "the caption of the Indonesian list the user supplied, unchanged in meaning (misprints, KBBI "
                      "spelling and capitals corrected; see errata_daftar)",
            "daftar_disesuaikan": "the list's caption adjusted to the DDC 23 meaning; label_id_note says why",
            "terjemahan": "translated from the English caption by Arumi Studios; the list lacks the number or its "
                          "caption follows an older edition with another meaning (label_id_list shows it)",
        },
        "entries": entries,
        "indonesian": INDONESIAN,
        "daftar": daftar,
        "perluasan_islam": perluasan,
        "errata": errata,
        "errata_daftar": errata_daftar,
        "source": {
            "title": "DDC 23 Summaries",
            "publisher": "OCLC, Inc.",
            "url": PDF_URL,
            "page": "https://www.oclc.org/en/dewey/resources.html (\"Dewey Summaries\")",
            "sha256": PDF_SHA256,
            "pages": PDF_PAGES,
            "pdf_created": "2015-02-18",
            "pdf_modified": "2024-08-01",
            "printed_date": None,
            "kept_in_sources": False,
        },
    }


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    src, out, cache = sys.argv[1], sys.argv[2], sys.argv[3]
    if not os.path.isfile(os.path.join(src, "SOURCE.txt")):
        raise SystemExit(f"{src}/SOURCE.txt missing")
    pdf = fetch(cache)
    data = build(pdf, src)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "klasifikasi-ddc.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    by = collections.Counter((e["level"], e["status"]) for e in data["entries"])
    for level in LEVELS:
        print(level, {s: by[(level, s)] for s in ("assigned", "unassigned", "optional")})
    src_count = collections.Counter(e["label_id_source"] for e in data["entries"])
    lvl_src = collections.Counter((e["level"], e["label_id_source"]) for e in data["entries"])
    print(f"entries {len(data['entries'])}, errata {len(data['errata'])}, errata_daftar {len(data['errata_daftar'])}")
    print("label_id_source", dict(src_count), {lv: {s: lvl_src[(lv, s)] for s in SOURCES} for lv in LEVELS})
    d = data["daftar"]
    print("list lines", d["lines"], "wrong numbers", len(d["printed_under_wrong_number"]),
          "not in list", len(d["not_in_list"]), "differences", len(d["differences"]))
    print("islam", len(data["perluasan_islam"]["entries"]),
          "blank", sum(e["caption"] is None for e in data["perluasan_islam"]["entries"]))


if __name__ == "__main__":
    main()
